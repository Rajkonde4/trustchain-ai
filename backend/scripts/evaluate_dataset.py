import csv
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.utils.file_signatures import detect_file_signature
from app.services.ocr_service import extract_text_from_pdf, extract_text_from_image
from app.services.field_extraction_service import (
    extract_name,
    extract_pan_number,
    extract_aadhaar_number,
    extract_dob,
    extract_invoice_number,
    extract_total_amount,
)
from app.services.document_classifier_service import classify_document
from app.services.fraud_detection_service import analyze_document
from app.services.image_analysis_service import analyze_image_quality
from app.services.vision_analysis_service import (
    detect_blur,
    detect_document_contour,
    detect_screenshot,
    analyze_brightness,
    analyze_edge_density,
    detect_text_regions,
    detect_suspicious_crop,
    analyze_compression_artifacts,
)
from app.services.tampering_detection_service import (
    analyze_ela,
    analyze_metadata_forensics,
)

PASSING_STATUSES = {"Checks Passed"}
FLAGGED_LABELS = {"tampered", "low_quality", "screenshot"}


def evaluate_sample(sample_path: Path) -> dict:
    contents = sample_path.read_bytes()
    mime = detect_file_signature(contents)
    if not mime:
        return {"error": "unsupported_signature"}

    if mime == "application/pdf":
        extracted_text, metadata, vision_bytes = extract_text_from_pdf(contents)
    else:
        extracted_text, metadata = extract_text_from_image(contents)
        vision_bytes = contents

    if vision_bytes:
        vision_analysis = {
            "blur_analysis": detect_blur(vision_bytes),
            "contour_analysis": detect_document_contour(vision_bytes),
            "screenshot_analysis": detect_screenshot(vision_bytes),
            "brightness_analysis": analyze_brightness(vision_bytes),
            "edge_analysis": analyze_edge_density(vision_bytes),
            "text_region_analysis": detect_text_regions(vision_bytes),
            "crop_analysis": detect_suspicious_crop(vision_bytes),
            "compression_analysis": analyze_compression_artifacts(vision_bytes),
        }
        ela_analysis = analyze_ela(vision_bytes)
        image_quality = analyze_image_quality(vision_bytes)
        blur_score = image_quality.get("blur_score", 0)
        quality_status = image_quality.get("quality_status", "Unknown")
    else:
        vision_analysis = {}
        ela_analysis = {"ela_applicable": False, "suspicious_ela": False}
        blur_score = 0
        quality_status = "Unknown"

    tampering_analysis = {
        "ela_analysis": ela_analysis,
        "metadata_forensics": analyze_metadata_forensics(metadata),
    }

    doc_category = classify_document(extracted_text)
    analysis = analyze_document(
        extracted_text=extracted_text,
        metadata=metadata,
        document_category=doc_category,
        pan_number=extract_pan_number(extracted_text),
        aadhaar_number=extract_aadhaar_number(extracted_text),
        name=extract_name(extracted_text),
        dob=extract_dob(extracted_text),
        invoice_number=extract_invoice_number(extracted_text),
        total_amount=extract_total_amount(extracted_text),
        blur_score=blur_score,
        quality_status=quality_status,
        vision_analysis=vision_analysis,
        tampering_analysis=tampering_analysis,
    )
    return {
        "category": doc_category,
        "verification_status": analysis.get("verification_status") or analysis.get("result_status", "Unknown"),
        "fraud_risk": analysis.get("fraud_risk", "Unknown"),
        "risk_score": analysis.get("risk_score", 0),
        "confidence_score": analysis.get("confidence_score", "N/A"),
        "quality_issues": analysis.get("quality_issues", []),
        "reasons": analysis.get("reasons", []),
    }


def main() -> None:
    dataset_dir = BACKEND_DIR / "dataset"
    manifest_path = dataset_dir / "manifest.csv"
    samples_dir = dataset_dir / "samples"

    if not manifest_path.exists():
        print("Missing manifest.csv")
        return

    with manifest_path.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    if not rows:
        print("manifest.csv has no rows")
        return

    tp = fp = tn = fn = 0
    by_type: dict[str, dict[str, int]] = {}

    for row in rows:
        filename = (row.get("filename") or "").strip()
        expected = (row.get("expected_label") or row.get("expected_status") or "").strip().lower()
        path = samples_dir / filename
        if not path.exists():
            print(f"[SKIP] {filename} (file not found in dataset/samples)")
            continue

        result = evaluate_sample(path)
        if "error" in result:
            print(f"[ERR ] {filename}: {result['error']}")
            continue

        flagged = (
            result["fraud_risk"] in {"High", "Medium"}
            or result["verification_status"] not in PASSING_STATUSES
        )
        if "expected_label" in row and (row.get("expected_label") or "").strip():
            expected_flagged = expected in FLAGGED_LABELS
        else:
            expected_flagged = expected != "no issues found by the implemented checks"

        if flagged and expected_flagged:
            tp += 1
        elif flagged and not expected_flagged:
            fp += 1
        elif not flagged and not expected_flagged:
            tn += 1
        else:
            fn += 1

        doc_type = (row.get("document_type") or result.get("category") or "Unknown").strip()
        stats = by_type.setdefault(
            doc_type,
            {"total": 0, "matched_flag": 0, "tp": 0, "fp": 0, "tn": 0, "fn": 0},
        )
        stats["total"] += 1
        if flagged == expected_flagged:
            stats["matched_flag"] += 1
        if flagged and expected_flagged:
            stats["tp"] += 1
        elif flagged and not expected_flagged:
            stats["fp"] += 1
        elif not flagged and not expected_flagged:
            stats["tn"] += 1
        else:
            stats["fn"] += 1

        print(
            f"{filename:26} expected={expected:38} "
            f"risk={result['fraud_risk']:6} status={result['verification_status']:20} "
            f"conf={result['confidence_score']} flagged={flagged}"
        )

    print("\nPer-document-type summary (synthetic fixture measurement only):")
    for doc_type, s in sorted(by_type.items()):
        print(
            f"  {doc_type:16} n={s['total']:2} flag_match={s['matched_flag']:2} "
            f"TP={s['tp']} FP={s['fp']} TN={s['tn']} FN={s['fn']}"
        )

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    print(f"\nTP={tp} FP={fp} TN={tn} FN={fn} | P={precision:.2f} R={recall:.2f} F1={f1:.2f}")


if __name__ == "__main__":
    main()