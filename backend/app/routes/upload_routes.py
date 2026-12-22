import hashlib
import secrets
from datetime import datetime, timezone
from pathlib import Path
from bson import ObjectId
from fastapi import APIRouter, Depends, UploadFile, File

from app.config.settings import FRONTEND_URL
from app.dependencies.auth import get_current_user_email
from app.utils.response_handler import success_response, error_response
from app.utils.validators import validate_file_type, validate_file_size
from app.utils.file_signatures import detect_file_signature
from app.services.ocr_service import (
    extract_text_from_pdf,
    extract_text_from_image,
)
from app.services.pdf_service import generate_pdf_report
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

router = APIRouter()
reports_collection = None


from pathlib import PurePosixPath, PureWindowsPath


def _sanitize_filename(filename: str | None) -> str:
    raw = (filename or "upload").strip()
    win_name = PureWindowsPath(raw).name
    posix_name = PurePosixPath(win_name).name
    cleaned = posix_name.strip().lstrip(".")
    # Preserve normal filenames like "pan_scan.png" while stripping traversal prefixes
    cleaned = PurePosixPath(win_name).name.strip()
    return cleaned or "upload"


@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    user_email: str = Depends(get_current_user_email),
):
    if not validate_file_type(file.content_type):
        return error_response("Unsupported File Type")

    contents = await file.read()
    if not contents:
        return error_response("Empty file uploaded")

    if not validate_file_size(len(contents)):
        return error_response("File Too Large")

    detected_mime = detect_file_signature(contents)
    if not detected_mime:
        return error_response("Invalid or unsupported file signature")

    normalized_type = "image/jpeg" if file.content_type == "image/jpg" else file.content_type
    if detected_mime != normalized_type:
        return error_response("File content does not match declared type")

    try:
        if detected_mime == "application/pdf":
            extracted_text, metadata, vision_bytes = extract_text_from_pdf(contents)
        else:
            extracted_text, metadata = extract_text_from_image(contents)
            vision_bytes = contents
    except ValueError:
        return error_response("Unable to parse document content")

    if vision_bytes:
        blur_analysis = detect_blur(vision_bytes)
        contour_analysis = detect_document_contour(vision_bytes)
        screenshot_analysis = detect_screenshot(vision_bytes)
        brightness_analysis = analyze_brightness(vision_bytes)
        edge_analysis = analyze_edge_density(vision_bytes)
        text_region_analysis = detect_text_regions(vision_bytes)
        crop_analysis = detect_suspicious_crop(vision_bytes)
        compression_analysis = analyze_compression_artifacts(vision_bytes)
        ela_analysis = analyze_ela(vision_bytes)

        image_analysis = analyze_image_quality(vision_bytes)
        blur_score = image_analysis["blur_score"]
        quality_status = image_analysis["quality_status"]
    else:
        blur_analysis = {"blur_score": 0, "is_blurry": False, "reason": "No visual page available"}
        contour_analysis = {"document_detected": False, "reason": "No visual page available"}
        screenshot_analysis = {"is_screenshot": False, "reason": "No visual page available"}
        brightness_analysis = {"brightness_score": 0, "is_dark": False, "reason": "No visual page available"}
        edge_analysis = {"edge_score": 0, "low_edges": False, "reason": "No visual page available"}
        text_region_analysis = {"text_regions_detected": False, "region_count": 0, "reason": "No visual page available"}
        crop_analysis = {"suspicious_crop": False, "reason": "No visual page available"}
        compression_analysis = {
            "image_format": "UNKNOWN",
            "blockiness_ratio": 0.0,
            "quantization_mean": None,
            "heavy_compression_detected": False,
            "reason": "No visual page available",
        }
        ela_analysis = {
            "ela_applicable": False,
            "ela_mean": 0.0,
            "ela_max": 0.0,
            "ela_std": 0.0,
            "hotspot_ratio": 0.0,
            "suspicious_ela": False,
            "reason": "No visual page available",
        }
        blur_score = 0
        quality_status = "Unknown"

    metadata_forensics = analyze_metadata_forensics(metadata)

    vision_analysis = {
        "blur_analysis": blur_analysis,
        "contour_analysis": contour_analysis,
        "screenshot_analysis": screenshot_analysis,
        "brightness_analysis": brightness_analysis,
        "edge_analysis": edge_analysis,
        "text_region_analysis": text_region_analysis,
        "crop_analysis": crop_analysis,
        "compression_analysis": compression_analysis,
    }

    tampering_analysis = {
        "ela_analysis": ela_analysis,
        "metadata_forensics": metadata_forensics,
    }

    document_hash = hashlib.sha256(contents).hexdigest()
    safe_filename = _sanitize_filename(file.filename)

    name = extract_name(extracted_text)
    pan_number = extract_pan_number(extracted_text)
    aadhaar_number = extract_aadhaar_number(extracted_text)
    dob = extract_dob(extracted_text)
    invoice_number = extract_invoice_number(extracted_text)
    total_amount = extract_total_amount(extracted_text)
    document_category = classify_document(extracted_text)

    is_text_pdf = (
        detected_mime == "application/pdf"
        and bool((extracted_text or "").strip())
    )

    analysis = analyze_document(
        extracted_text=extracted_text,
        metadata=metadata,
        document_category=document_category,
        pan_number=pan_number,
        aadhaar_number=aadhaar_number,
        name=name,
        dob=dob,
        invoice_number=invoice_number,
        total_amount=total_amount,
        vision_analysis=vision_analysis,
        tampering_analysis=tampering_analysis,
        quality_status=quality_status,
        source_type="text_pdf" if is_text_pdf else "image_or_scan",
    )

    report_id = str(ObjectId())
    verification_token = secrets.token_urlsafe(24)
    verification_url = f"{FRONTEND_URL}/verify/{verification_token}"
    created_at = datetime.now(timezone.utc)

    pdf_file = generate_pdf_report(
        report_id=report_id,
        file=safe_filename,
        document_category=document_category,
        verification_status=analysis["verification_status"],
        fraud_risk=analysis["fraud_risk"],
        confidence_score=analysis["confidence_score"],
        document_hash=document_hash,
        name=name,
        pan_number=pan_number,
        aadhaar_number=aadhaar_number,
        dob=dob,
        gender="Not Found",
        invoice_number=invoice_number,
        total_amount=total_amount,
        verification_url=verification_url,
        fraud_reasons=analysis["reasons"],
        vision_analysis=vision_analysis,
        tampering_analysis=tampering_analysis,
    )

    reports_collection.insert_one({
        "_id": ObjectId(report_id),
        "filename": safe_filename,
        "document_category": document_category,
        "verification_status": analysis["verification_status"],
        "fraud_risk": analysis["fraud_risk"],
        "confidence_score": analysis["confidence_score"],
        "document_hash": document_hash,
        "verification_token": verification_token,
        "pdf_report": pdf_file,
        "extracted_text": extracted_text,
        "metadata": metadata,
        "vision_analysis": vision_analysis,
        "tampering_analysis": tampering_analysis,
        "verification_url": verification_url,
        "user_email": user_email,
        "name": name,
        "pan_number": pan_number,
        "aadhaar_number": aadhaar_number,
        "dob": dob,
        "invoice_number": invoice_number,
        "total_amount": total_amount,
        "quality_issues": analysis.get("quality_issues", []),
        "fraud_reasons": analysis["reasons"],
        "created_at": created_at,
    })

    return success_response(
        "Upload successful",
        {
            "report_id": report_id,
            "verification_token": verification_token,
            "document_hash": document_hash,
        },
    )