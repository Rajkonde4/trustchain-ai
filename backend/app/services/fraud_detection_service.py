import re
from typing import Any

from app.validators.india_ids import is_valid_aadhaar, is_valid_pan

ELA_HEURISTIC_REASON = "Error-level analysis shows localized difference (heuristic)"


def _dedupe_preserve_order(items: list[Any]) -> list[Any]:
    seen = set()
    result = []
    for item in items:
        key = str(item).strip()
        if not key or key in seen:
            continue
        seen.add(key)
        result.append(item)
    return result


def _is_missing(value: Any) -> bool:
    if value is None:
        return True
    text = str(value).strip()
    return text == "" or text.lower() in {"n/a", "na", "none", "null", "not found"}


def _parse_numeric_amount(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    if not text or text.lower() in {"n/a", "na", "none", "null", "not found"}:
        return None
    cleaned = re.sub(r"(?:INR|Rs\.?|₹|USD|\$|,|\s)", "", text, flags=re.IGNORECASE)
    try:
        return float(cleaned)
    except ValueError:
        return None


def _normalize_pan(pan: str | None) -> str:
    if not pan:
        return ""
    return re.sub(r"[\s-]", "", str(pan)).upper()


def _normalize_aadhaar(aadhaar: str | None) -> str:
    if not aadhaar:
        return ""
    digits = re.sub(r"\D", "", str(aadhaar))
    if len(digits) == 12:
        return f"{digits[0:4]} {digits[4:8]} {digits[8:12]}"
    return str(aadhaar).strip()


def _has_placeholder_name(name: str | None) -> bool:
    if _is_missing(name):
        return False
    return bool(re.search(r"\b(?:TEST|SAMPLE|DUMMY|DEMO|EXAMPLE)\b", str(name), re.IGNORECASE))


def analyze_document(
    extracted_text: str | None,
    metadata: dict[str, Any] | None,
    document_category: str | None,
    pan_number: str | None = None,
    aadhaar_number: str | None = None,
    name: str | None = None,
    dob: str | None = None,
    invoice_number: str | None = None,
    total_amount: Any = None,
    subtotal: float | None = None,
    tax_amount: float | None = None,
    blur_score: float | None = None,
    vision_analysis: dict[str, Any] | None = None,
    tampering_analysis: dict[str, Any] | None = None,
    quality_status: str | None = None,
    source_type: str | None = None,
) -> dict[str, Any]:
    risk_score = 0
    quality_issues: list[str] = []
    reasons: list[str] = []

    text = (extracted_text or "").strip()
    text_length = len(text)
    words = text.split()
    word_count = len(words)

    metadata = metadata or {}
    vision_analysis = vision_analysis or {}
    tampering_analysis = tampering_analysis or {}

    is_text_pdf = source_type == "text_pdf"

    blur_info = vision_analysis.get("blur_analysis", {}) or {}
    contour_info = vision_analysis.get("contour_analysis", {}) or {}
    screenshot_info = vision_analysis.get("screenshot_analysis", {}) or {}
    brightness_info = vision_analysis.get("brightness_analysis", {}) or {}
    edge_info = vision_analysis.get("edge_analysis", {}) or {}
    text_region_info = vision_analysis.get("text_region_analysis", {}) or {}
    crop_info = vision_analysis.get("crop_analysis", {}) or {}
    compression_info = vision_analysis.get("compression_analysis", {}) or {}

    ela_info = tampering_analysis.get("ela_analysis", {}) or {}
    meta_forensics = tampering_analysis.get("metadata_forensics", {}) or {}

    # 1. CAPTURE QUALITY & GEOMETRY NOTES (never add fraud risk points)
    if not is_text_pdf:
        blur_flagged = bool(
            blur_info.get("is_blurry")
            or quality_status in ("Very Blurry", "Blurry")
            or (blur_score is not None and blur_score < 80)
        )
        if blur_flagged:
            quality_issues.append(blur_info.get("reason", "Image appears blurry"))

        if brightness_info.get("is_dark"):
            quality_issues.append(brightness_info.get("reason", "Image brightness too low"))

        if compression_info.get("heavy_compression_detected"):
            quality_issues.append(
                compression_info.get("reason", "Heavy JPEG compression artifacts detected")
            )

        if text_length < 50:
            quality_issues.append("Very low OCR text extracted")
        elif word_count < 10:
            quality_issues.append("Low readable content detected")
        elif word_count > 0 and (text_length / word_count) < 3:
            quality_issues.append("Poor OCR readability detected")

        if edge_info.get("low_edges"):
            quality_issues.append(edge_info.get("reason", "Very low document edge density"))

        if not text_region_info.get("text_regions_detected", True):
            quality_issues.append(
                text_region_info.get("reason", "Very few text regions detected")
            )

        if not contour_info.get("document_detected", True):
            quality_issues.append(
                contour_info.get("reason", "Capture note: no document boundary detected")
            )

        if screenshot_info.get("is_screenshot"):
            quality_issues.append(
                screenshot_info.get("reason", "Capture note: screenshot aspect ratio detected")
            )

        if crop_info.get("suspicious_crop"):
            quality_issues.append(
                crop_info.get("reason", "Capture note: cropped frame dimensions detected")
            )

    quality_issues = _dedupe_preserve_order(quality_issues)

    # 2. DOCUMENT CLASSIFICATION
    category = (document_category or "").strip()
    is_unknown = category in ("", "Unknown Document", "Unknown")
    if is_unknown:
        risk_score += 30
        reasons.append("Document type could not be identified")

    # 3. CATEGORY-SPECIFIC FIELD & DETERMINISTIC CHECKS
    normalized_pan = _normalize_pan(pan_number)
    normalized_aadhaar = _normalize_aadhaar(aadhaar_number)

    if category == "PAN Card":
        if _is_missing(normalized_pan):
            risk_score += 25
            reasons.append("PAN number missing")
        elif not is_valid_pan(normalized_pan):
            risk_score += 25
            reasons.append("PAN structure invalid")

        if _is_missing(name):
            risk_score += 10
            reasons.append("Name could not be extracted")

        if _is_missing(dob):
            risk_score += 10
            reasons.append("Date of birth could not be extracted")

    elif category == "Aadhaar Card":
        if _is_missing(normalized_aadhaar):
            risk_score += 25
            reasons.append("Aadhaar number missing")
        elif not is_valid_aadhaar(normalized_aadhaar):
            risk_score += 25
            reasons.append("Aadhaar checksum invalid")

        if _is_missing(name):
            risk_score += 10
            reasons.append("Name could not be extracted")

    elif category == "Invoice":
        if _is_missing(invoice_number):
            risk_score += 15
            reasons.append("Invoice number missing")

        if _is_missing(total_amount):
            risk_score += 15
            reasons.append("Total amount missing")

        sub_val = _parse_numeric_amount(subtotal)
        tax_val = _parse_numeric_amount(tax_amount)
        tot_val = _parse_numeric_amount(total_amount)
        if sub_val is not None and tax_val is not None and tot_val is not None:
            tolerance = max(1.0, 0.005 * tot_val)
            if abs((sub_val + tax_val) - tot_val) > tolerance:
                risk_score += 25
                reasons.append("Invoice total does not equal subtotal plus tax")

    # 4. METADATA, ELA HEURISTIC & PLACEHOLDER CHECKS
    if meta_forensics.get("has_editing_software"):
        risk_score += 25
        reasons.append(
            meta_forensics.get("reason", "Editing software metadata detected")
        )

    ela_flagged = bool(not is_text_pdf and ela_info.get("suspicious_ela"))
    if ela_flagged:
        reasons.append(ELA_HEURISTIC_REASON)

    if _has_placeholder_name(name):
        risk_score += 20
        reasons.append("Placeholder or sample name detected")

    # 5. FINAL STATUS & RISK CLASSIFICATION
    reasons = _dedupe_preserve_order(reasons)
    all_reasons = _dedupe_preserve_order(reasons + quality_issues)

    severe_quality_failure = (
        not is_text_pdf
        and len(quality_issues) >= 3
        and risk_score < 40
        and not is_unknown
    )

    if is_unknown and (text_length < 50 or risk_score >= 45):
        fraud_risk = "High"
        verification_status = "Unrecognized Document"
    elif severe_quality_failure:
        fraud_risk = "Medium"
        verification_status = "Insufficient Quality"
    elif risk_score >= 45:
        fraud_risk = "High"
        verification_status = "High Risk"
    elif risk_score >= 25 or len(quality_issues) >= 1 or ela_flagged:
        fraud_risk = "Medium"
        verification_status = "Needs Review"
    else:
        fraud_risk = "Low"
        verification_status = "Checks Passed"

    if not all_reasons:
        all_reasons.append(
            "Implemented format, OCR, and visual checks passed (does not prove issuer authenticity)"
        )

    quality_penalty = min(len(quality_issues) * 3, 15)
    heuristic_score = max(100 - risk_score - quality_penalty, 5)

    return {
        "fraud_risk": fraud_risk,
        "verification_status": verification_status,
        "confidence_score": heuristic_score,
        "heuristic_score": heuristic_score,
        "risk_score": risk_score,
        "quality_issues": quality_issues,
        "reasons": all_reasons,
    }