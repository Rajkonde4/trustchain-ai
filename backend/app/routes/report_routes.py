import os
from pathlib import Path

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse, Response

from app.dependencies.auth import (
    get_current_user_email,
    get_download_user_email,
)
from app.models.report_models import (
    PublicVerifyResponse,
    ReportDetailResponse,
    ReportSummaryResponse,
)
from app.services.masking_service import mask_aadhaar, mask_dob, mask_pan
from app.services.report_store import LocalReportStore, get_report_store

router = APIRouter()
reports_collection = None

BASE_DIR = Path(__file__).resolve().parents[2]
REPORTS_DIR = Path(os.getenv("REPORTS_DIR", str(BASE_DIR / "reports"))).resolve()


def _safe_report_path(report_id: str, stored_path: str | None) -> Path:
    reports_root = Path(REPORTS_DIR).resolve()
    if stored_path:
        normalized = str(stored_path).replace("\\", "/").strip()
        candidate_raw = Path(normalized)
        raw_candidate = (
            candidate_raw if candidate_raw.is_absolute() else (reports_root / candidate_raw)
        )
    else:
        raw_candidate = reports_root / f"report_{report_id}.pdf"

    candidate = raw_candidate.resolve()
    try:
        candidate.relative_to(reports_root)
    except ValueError as exc:
        raise HTTPException(status_code=403, detail="Invalid report path") from exc

    if not candidate.is_file():
        raise HTTPException(status_code=404, detail="PDF file not found on disk")
    return candidate


def _get_reports_collection():
    if reports_collection is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Report store unavailable",
        )
    return reports_collection


def _build_masked_fields(report: dict) -> dict[str, str | None]:
    pan_src = (
        report.get("pan_masked")
        if report.get("pan_masked") is not None
        else report.get("pan_number")
    )
    aadhaar_src = (
        report.get("aadhaar_masked")
        if report.get("aadhaar_masked") is not None
        else report.get("aadhaar_number")
    )
    dob_src = (
        report.get("dob_masked")
        if report.get("dob_masked") is not None
        else report.get("dob")
    )
    return {
        "name": report.get("name"),
        "pan_number": mask_pan(pan_src),
        "aadhaar_number": mask_aadhaar(aadhaar_src),
        "dob": mask_dob(dob_src),
        "invoice_number": report.get("invoice_number"),
        "total_amount": report.get("total_amount"),
    }


@router.get("/report/{report_id}", response_model=ReportDetailResponse)
def get_single_report(
    report_id: str,
    user_email: str = Depends(get_current_user_email),
):
    collection = _get_reports_collection()
    if not ObjectId.is_valid(report_id):
        raise HTTPException(status_code=400, detail="Invalid Report ID")

    normalized_email = user_email.strip().lower()
    report = collection.find_one({
        "_id": ObjectId(report_id),
        "user_email": normalized_email,
    })

    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    analysis = report.get("analysis") if isinstance(report.get("analysis"), dict) else {}
    reasons = (
        report.get("fraud_reasons")
        or report.get("reasons")
        or analysis.get("reasons")
        or []
    )
    if "has_extracted_text" in report:
        has_text = bool(report.get("has_extracted_text"))
    elif "extracted_text_length" in report:
        has_text = int(report.get("extracted_text_length") or 0) > 0
    else:
        has_text = bool(report.get("extracted_text"))

    return ReportDetailResponse(
        _id=str(report["_id"]),
        filename=report.get("filename", ""),
        verification_status=report.get("verification_status"),
        document_category=report.get("document_category"),
        fraud_risk=report.get("fraud_risk"),
        confidence_score=report.get("confidence_score"),
        document_hash=report.get("document_hash"),
        verification_token=report.get("verification_token"),
        created_at=report.get("created_at"),
        extracted_fields=_build_masked_fields(report),
        quality_issues=report.get("quality_issues") or analysis.get("quality_issues") or [],
        reasons=reasons,
        has_extracted_text=has_text,
    )


@router.get("/reports", response_model=list[ReportSummaryResponse])
def get_reports(user_email: str = Depends(get_current_user_email)):
    collection = _get_reports_collection()
    normalized_email = user_email.strip().lower()
    reports = list(
        collection.find(
            {"user_email": normalized_email},
            {"extracted_text": 0, "pdf_report": 0},
        )
    )

    return [
        ReportSummaryResponse(
            _id=str(report["_id"]),
            filename=report.get("filename", ""),
            verification_status=report.get("verification_status"),
            document_category=report.get("document_category"),
            fraud_risk=report.get("fraud_risk"),
            confidence_score=report.get("confidence_score"),
            document_hash=report.get("document_hash"),
            verification_token=report.get("verification_token"),
            created_at=report.get("created_at"),
        )
        for report in reports
    ]


@router.get("/download-report/{report_id}")
def download_report(
    report_id: str,
    user_email: str = Depends(get_download_user_email),
):
    collection = _get_reports_collection()
    if not ObjectId.is_valid(report_id):
        raise HTTPException(status_code=400, detail="Invalid Report ID")

    normalized_email = user_email.strip().lower()
    report = collection.find_one({
        "_id": ObjectId(report_id),
        "user_email": normalized_email,
    })

    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    stored_pdf = report.get("pdf_report")
    store = get_report_store(REPORTS_DIR)

    if not isinstance(store, LocalReportStore):
        key = (stored_pdf or f"report_{report_id}.pdf").replace("\\", "/").lstrip("/")
        if ".." in Path(key).parts:
            raise HTTPException(status_code=403, detail="Invalid report path")
        try:
            pdf_bytes = store.get_bytes(key)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail="PDF file not found in report store") from exc
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="report_{report_id}.pdf"'},
        )

    pdf_path = _safe_report_path(report_id, stored_pdf)

    return FileResponse(
        str(pdf_path),
        media_type="application/pdf",
        filename=f"report_{report_id}.pdf",
    )


@router.get("/verify/{token}", response_model=PublicVerifyResponse)
def verify_document(token: str):
    collection = _get_reports_collection()
    report = collection.find_one({"verification_token": token})
    if not report:
        raise HTTPException(status_code=404, detail="Invalid Verification Token")

    return PublicVerifyResponse(
        verification_status=report.get("verification_status"),
        document_category=report.get("document_category"),
        fraud_risk=report.get("fraud_risk"),
        document_hash=report.get("document_hash"),
    )