import asyncio
import hashlib
import io
import logging
import os
import re
import secrets
from datetime import datetime, timezone
from pathlib import PurePosixPath, PureWindowsPath

from bson import ObjectId
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from PIL import Image, UnidentifiedImageError

from app.config.settings import (
    FRONTEND_URL,
    MAX_FILE_SIZE,
    MAX_IMAGE_PIXELS,
    MAX_PDF_PAGES,
    REPORTS_DIR,
)
from app.dependencies.auth import get_current_user_email
from app.services.document_classifier_service import classify_document
from app.services.field_extraction_service import (
    extract_aadhaar_number,
    extract_dob,
    extract_invoice_number,
    extract_name,
    extract_pan_number,
    extract_subtotal,
    extract_tax_amount,
    extract_total_amount,
)
from app.services.fraud_detection_service import analyze_document
from app.services.image_analysis_service import analyze_image_quality
from app.services.masking_service import (
    keyed_hash,
    mask_aadhaar,
    mask_dob,
    mask_pan,
)
from app.services.ocr_service import (
    extract_text_from_image,
    extract_text_from_pdf,
)
from app.services.pdf_service import generate_pdf_report
from app.services.report_store import LocalReportStore, get_report_store
from app.services.tampering_detection_service import (
    analyze_ela,
    analyze_metadata_forensics,
)
from app.services.vision_analysis_service import (
    analyze_brightness,
    analyze_compression_artifacts,
    analyze_edge_density,
    detect_blur,
    detect_document_contour,
    detect_screenshot,
    detect_suspicious_crop,
    detect_text_regions,
)
from app.utils.file_signatures import detect_file_signature
from app.utils.rate_limit import check_rate_limit
from app.utils.response_handler import success_response
from app.utils.timeouts import run_with_timeout
from app.utils.validators import validate_file_size, validate_file_type

UPLOAD_RATE_LIMIT = int(os.getenv("UPLOAD_RATE_LIMIT", "30"))
UPLOAD_RATE_WINDOW = int(os.getenv("UPLOAD_RATE_WINDOW_SECONDS", "3600"))
UPLOAD_MAX_CONCURRENCY = int(os.getenv("UPLOAD_MAX_CONCURRENCY", "4"))
UPLOAD_BUSY_RETRY_AFTER = int(os.getenv("UPLOAD_BUSY_RETRY_AFTER_SECONDS", "5"))

router = APIRouter()
logger = logging.getLogger(__name__)
reports_collection = None

STAGE_TIMEOUT_SECONDS = float(os.getenv("UPLOAD_STAGE_TIMEOUT_SECONDS", "60"))
_METADATA_ALLOWLIST = (
    "source_type",
    "pdf_classification",
    "pages",
    "text_pages",
    "ocr_pages",
    "producer",
    "creator",
)
_UNSAFE_FILENAME_CHARS_RE = re.compile(r'[\x00-\x1f<>:"\'/\\|?*]')

_upload_semaphore: asyncio.Semaphore | None = None
_upload_semaphore_lock = asyncio.Lock()


async def _get_upload_semaphore() -> asyncio.Semaphore:
    global _upload_semaphore
    if _upload_semaphore is None:
        async with _upload_semaphore_lock:
            if _upload_semaphore is None:
                _upload_semaphore = asyncio.Semaphore(max(1, UPLOAD_MAX_CONCURRENCY))
    return _upload_semaphore


def _get_reports_collection():
    if reports_collection is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Report store unavailable",
        )
    return reports_collection


def _sanitize_filename(filename: str | None) -> str:
    raw = (filename or "upload").strip()
    win_name = PureWindowsPath(raw).name
    posix_name = PurePosixPath(win_name).name.strip()
    cleaned = _UNSAFE_FILENAME_CHARS_RE.sub("", posix_name)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if not cleaned or cleaned in {".", ".."}:
        return "upload"
    return cleaned[:120]


def _allowlist_metadata(metadata: dict | None) -> dict:
    src = metadata or {}
    return {key: src[key] for key in _METADATA_ALLOWLIST if key in src}


def _classify_pdf_source(
    detected_mime: str,
    extracted_text: str | None,
    metadata: dict | None,
) -> str:
    if detected_mime != "application/pdf":
        return "image_or_scan"

    meta = metadata or {}
    meta_source = str(meta.get("source_type") or "").strip().lower()
    text_pages = int(meta.get("text_pages") or 0)
    ocr_pages = int(meta.get("ocr_pages") or 0)

    if text_pages > 0 and ocr_pages > 0:
        return "mixed_pdf"
    if meta_source in {"text_pdf", "digital_pdf"} or (text_pages > 0 and ocr_pages == 0):
        return "text_pdf"
    if meta_source in {"scanned_pdf", "image_pdf"} or ocr_pages > 0:
        return "scanned_pdf"
    if (extracted_text or "").strip():
        return "text_pdf"
    return "scanned_pdf"


async def _read_upload_with_cap(file: UploadFile, max_bytes: int) -> bytes:
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await file.read(1024 * 1024)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="File Too Large",
            )
        chunks.append(chunk)
    return b"".join(chunks)


def _validate_image_budget(data: bytes) -> None:
    try:
        with Image.open(io.BytesIO(data)) as img:
            width, height = img.size
            if width * height > MAX_IMAGE_PIXELS:
                raise ValueError("Image exceeds maximum allowed pixel budget")
            img.verify()
    except (UnidentifiedImageError, Image.DecompressionBombError, ValueError) as exc:
        raise ValueError("Invalid or oversized image") from exc


def _validate_pdf_page_count(data: bytes) -> None:
    import sys

    doc_mod = sys.modules.get("fitz")
    if doc_mod is None:
        try:
            import fitz as doc_mod
        except ImportError:
            try:
                import pymupdf as doc_mod
            except ImportError:
                return

    try:
        with doc_mod.open(stream=data, filetype="pdf") as doc:
            if doc.page_count > MAX_PDF_PAGES:
                raise ValueError("PDF exceeds maximum page count")
    except ValueError:
        raise
    except Exception as exc:
        raise RuntimeError("Unable to inspect PDF page count") from exc


def _parse_pdf_stage(contents: bytes) -> tuple[str, dict, bytes | None]:
    _validate_pdf_page_count(contents)
    return extract_text_from_pdf(contents)


def _parse_image_stage(contents: bytes) -> tuple[str, dict]:
    _validate_image_budget(contents)
    return extract_text_from_image(contents)


def _run_vision_suite(payload: bytes) -> dict:
    image_analysis = analyze_image_quality(payload)
    return {
        "blur": detect_blur(payload),
        "contour": detect_document_contour(payload),
        "screenshot": detect_screenshot(payload),
        "brightness": analyze_brightness(payload),
        "edge": analyze_edge_density(payload),
        "text_regions": detect_text_regions(payload),
        "crop": detect_suspicious_crop(payload),
        "compression": analyze_compression_artifacts(payload),
        "ela": analyze_ela(payload),
        "image_quality": image_analysis,
    }


def _persist_pdf_to_store(relative_pdf_name: str, generated_path: str | None) -> None:
    store = get_report_store(REPORTS_DIR)
    if isinstance(store, LocalReportStore):
        return
    if not generated_path:
        return
    pdf_file = PureWindowsPath(generated_path)
    # Only mirror if a real file was written locally by generate_pdf_report.
    from pathlib import Path

    local_file = Path(generated_path)
    if local_file.is_file():
        store.put_bytes(relative_pdf_name, local_file.read_bytes(), content_type="application/pdf")


@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    user_email: str = Depends(get_current_user_email),
):
    collection = _get_reports_collection()
    normalized_user_email = user_email.strip().lower()

    check_rate_limit(
        f"upload:{normalized_user_email}",
        limit=UPLOAD_RATE_LIMIT,
        window_seconds=UPLOAD_RATE_WINDOW,
    )

    semaphore = await _get_upload_semaphore()
    if semaphore.locked() and semaphore._value == 0:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Upload server busy",
            headers={"Retry-After": str(UPLOAD_BUSY_RETRY_AFTER)},
        )

    await semaphore.acquire()
    try:
        if not validate_file_type(file.content_type):
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail="Unsupported File Type",
            )

        contents = await _read_upload_with_cap(file, MAX_FILE_SIZE)
        if not contents:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Empty file uploaded",
            )

        if not validate_file_size(len(contents)):
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="File Too Large",
            )

        detected_mime = detect_file_signature(contents)
        if not detected_mime:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or unsupported file signature",
            )

        normalized_type = "image/jpeg" if file.content_type == "image/jpg" else file.content_type
        if detected_mime != normalized_type:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File content does not match declared type",
            )

        try:
            if detected_mime == "application/pdf":
                extracted_text, metadata, vision_bytes = await asyncio.to_thread(
                    run_with_timeout,
                    _parse_pdf_stage,
                    (contents,),
                    None,
                    STAGE_TIMEOUT_SECONDS,
                )
            else:
                extracted_text, metadata = await asyncio.to_thread(
                    run_with_timeout,
                    _parse_image_stage,
                    (contents,),
                    None,
                    STAGE_TIMEOUT_SECONDS,
                )
                vision_bytes = contents
        except TimeoutError as exc:
            raise HTTPException(
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                detail="Document parsing timed out",
            ) from exc
        except (ValueError, RuntimeError) as exc:
            logger.warning("Document parsing failed: %s", exc.__class__.__name__)
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Unable to parse document content",
            ) from exc

        pdf_classification = _classify_pdf_source(detected_mime, extracted_text, metadata)
        metadata = dict(metadata or {})
        metadata["pdf_classification"] = pdf_classification

        run_vision = vision_bytes is not None and (
            detected_mime != "application/pdf"
            or pdf_classification in {"scanned_pdf", "mixed_pdf"}
        )

        if run_vision:
            try:
                suite = await asyncio.to_thread(
                    run_with_timeout,
                    _run_vision_suite,
                    (vision_bytes,),
                    None,
                    STAGE_TIMEOUT_SECONDS,
                )
            except TimeoutError as exc:
                raise HTTPException(
                    status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                    detail="Vision analysis timed out",
                ) from exc
            except RuntimeError as exc:
                logger.warning("Vision analysis failed: %s", exc.__class__.__name__)
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Unable to analyze document visuals",
                ) from exc

            blur_analysis = suite["blur"]
            contour_analysis = suite["contour"]
            screenshot_analysis = suite["screenshot"]
            brightness_analysis = suite["brightness"]
            edge_analysis = suite["edge"]
            text_region_analysis = suite["text_regions"]
            crop_analysis = suite["crop"]
            compression_analysis = suite["compression"]
            ela_analysis = suite["ela"]
            image_analysis = suite["image_quality"]
            blur_score = image_analysis["blur_score"]
            quality_status = image_analysis["quality_status"]
        else:
            skipped_reason = (
                "Skipped for native text PDF"
                if detected_mime == "application/pdf" and pdf_classification == "text_pdf"
                else "No visual page available"
            )
            blur_analysis = {"blur_score": 0, "is_blurry": False, "reason": skipped_reason}
            contour_analysis = {"document_detected": False, "reason": skipped_reason}
            screenshot_analysis = {"is_screenshot": False, "reason": skipped_reason}
            brightness_analysis = {"brightness_score": 0, "is_dark": False, "reason": skipped_reason}
            edge_analysis = {"edge_score": 0, "low_edges": False, "reason": skipped_reason}
            text_region_analysis = {"text_regions_detected": False, "region_count": 0, "reason": skipped_reason}
            crop_analysis = {"suspicious_crop": False, "reason": skipped_reason}
            compression_analysis = {
                "image_format": "UNKNOWN",
                "blockiness_ratio": 0.0,
                "quantization_mean": None,
                "heavy_compression_detected": False,
                "reason": skipped_reason,
            }
            ela_analysis = {
                "ela_applicable": False,
                "ela_mean": 0.0,
                "ela_max": 0.0,
                "ela_std": 0.0,
                "hotspot_ratio": 0.0,
                "suspicious_ela": False,
                "reason": skipped_reason,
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

        document_category = classify_document(extracted_text)
        name = extract_name(extracted_text, category=document_category)
        pan_number = extract_pan_number(extracted_text)
        aadhaar_number = extract_aadhaar_number(extracted_text)
        dob = extract_dob(extracted_text)
        invoice_number = extract_invoice_number(extracted_text)
        total_amount = extract_total_amount(extracted_text)
        subtotal = extract_subtotal(extracted_text)
        tax_amount = extract_tax_amount(extracted_text)

        analysis_source_type = (
            "text_pdf" if pdf_classification in {"text_pdf", "mixed_pdf"} else "image_or_scan"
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
            subtotal=subtotal,
            tax_amount=tax_amount,
            vision_analysis=vision_analysis,
            tampering_analysis=tampering_analysis,
            quality_status=quality_status,
            source_type=analysis_source_type,
        )

        report_id = str(ObjectId())
        verification_token = secrets.token_urlsafe(24)
        verification_url = f"{FRONTEND_URL}/verify/{verification_token}"
        created_at = datetime.now(timezone.utc)
        relative_pdf_name = f"report_{report_id}.pdf"

        raw_text = extracted_text or ""
        report_doc = {
            "_id": ObjectId(report_id),
            "filename": safe_filename,
            "document_category": document_category,
            "verification_status": analysis["verification_status"],
            "fraud_risk": analysis["fraud_risk"],
            "confidence_score": analysis["confidence_score"],
            "document_hash": document_hash,
            "verification_token": verification_token,
            "pdf_report": None,
            "has_extracted_text": bool(raw_text.strip()),
            "extracted_text_length": len(raw_text),
            "metadata": _allowlist_metadata(metadata),
            "vision_analysis": vision_analysis,
            "tampering_analysis": tampering_analysis,
            "verification_url": verification_url,
            "user_email": normalized_user_email,
            "name": name,
            "pan_masked": mask_pan(pan_number),
            "pan_hash": keyed_hash(pan_number),
            "aadhaar_masked": mask_aadhaar(aadhaar_number),
            "aadhaar_hash": keyed_hash(aadhaar_number),
            "dob_masked": mask_dob(dob),
            "invoice_number": invoice_number,
            "total_amount": total_amount,
            "quality_issues": analysis.get("quality_issues", []),
            "fraud_reasons": analysis["reasons"],
            "created_at": created_at,
        }

        await asyncio.to_thread(collection.insert_one, report_doc)

        try:
            generated_path = await asyncio.wait_for(
                asyncio.to_thread(
                    generate_pdf_report,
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
                ),
                timeout=STAGE_TIMEOUT_SECONDS,
            )
            await asyncio.to_thread(_persist_pdf_to_store, relative_pdf_name, generated_path)
            await asyncio.to_thread(
                collection.update_one,
                {"_id": ObjectId(report_id)},
                {"$set": {"pdf_report": relative_pdf_name}},
            )
        except Exception as exc:
            logger.warning("PDF generation failed for report %s: %s", report_id, exc.__class__.__name__)

        return success_response(
            "Upload successful",
            {
                "report_id": report_id,
                "verification_token": verification_token,
                "document_hash": document_hash,
            },
        )
    finally:
        semaphore.release()