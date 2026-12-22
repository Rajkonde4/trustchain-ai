import os
from pathlib import Path
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse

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

router = APIRouter()
reports_collection = None

BASE_DIR = Path(__file__).resolve().parents[2]
REPORTS_DIR = os.path.abspath(os.getenv("REPORTS_DIR", str(BASE_DIR / "reports")))


def _safe_report_path(report_id: str, stored_path: str | None) -> str:
    candidate = os.path.abspath(
        stored_path or os.path.join(REPORTS_DIR, f"report_{report_id}.pdf")
    )
    if os.path.commonpath([REPORTS_DIR, candidate]) != REPORTS_DIR:
        raise HTTPException(status_code=403, detail="Invalid report path")
    if not os.path.exists(candidate):
        raise HTTPException(status_code=404, detail="PDF file not found on disk")
    return candidate


def _build_masked_fields(report: dict) -> dict[str, str | None]:
    return {
        "name": report.get("name"),
        "pan_number": mask_pan(report.get("pan_number")),
        "aadhaar_number": mask_aadhaar(report.get("aadhaar_number")),
        "dob": mask_dob(report.get("dob")),
        "invoice_number": report.get("invoice_number"),
        "total_amount": report.get("total_amount"),
    }


@router.get("/report/{report_id}", response_model=ReportDetailResponse)
def get_single_report(
    report_id: str,
    user_email: str = Depends(get_current_user_email),
):
    if not ObjectId.is_valid(report_id):
        raise HTTPException(status_code=400, detail="Invalid Report ID")

    report = reports_collection.find_one({
        "_id": ObjectId(report_id),
        "user_email": user_email,
    })

    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    analysis = report.get("analysis") if isinstance(report.get("analysis"), dict) else {}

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
        reasons=report.get("reasons") or analysis.get("reasons") or [],
        has_extracted_text=bool(report.get("extracted_text")),
    )


@router.get("/reports", response_model=list[ReportSummaryResponse])
def get_reports(user_email: str = Depends(get_current_user_email)):
    reports = list(
        reports_collection.find(
            {"user_email": user_email},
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
    if not ObjectId.is_valid(report_id):
        raise HTTPException(status_code=400, detail="Invalid Report ID")

    report = reports_collection.find_one({
        "_id": ObjectId(report_id),
        "user_email": user_email,
    })

    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    pdf_path = _safe_report_path(report_id, report.get("pdf_report"))

    return FileResponse(
        pdf_path,
        media_type="application/pdf",
        filename=f"report_{report_id}.pdf",
    )


@router.get("/verify/{report_id}", response_model=PublicVerifyResponse)
def verify_document(report_id: str):
    report = None
    if ObjectId.is_valid(report_id):
        report = reports_collection.find_one({"_id": ObjectId(report_id)})
    if not report:
        report = reports_collection.find_one({"verification_token": report_id})
    if not report:
        raise HTTPException(status_code=404, detail="Invalid Verification ID")

    return PublicVerifyResponse(
        verification_status=report.get("verification_status"),
        document_category=report.get("document_category"),
        fraud_risk=report.get("fraud_risk"),
        document_hash=report.get("document_hash"),
    )