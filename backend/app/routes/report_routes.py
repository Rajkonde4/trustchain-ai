import os
from pathlib import Path
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse

from app.dependencies.auth import (
    get_current_user_email,
    get_download_user_email,
)

router = APIRouter()
reports_collection = None

BASE_DIR = Path(__file__).resolve().parents[2]
REPORTS_DIR = os.path.abspath(os.getenv("REPORTS_DIR", str(BASE_DIR / "reports")))


def _safe_report_path(report_id: str, stored_path: str | None) -> str:
    candidate = os.path.abspath(stored_path or os.path.join(REPORTS_DIR, f"report_{report_id}.pdf"))
    if os.path.commonpath([REPORTS_DIR, candidate]) != REPORTS_DIR:
        raise HTTPException(status_code=403, detail="Invalid report path")
    if not os.path.exists(candidate):
        raise HTTPException(status_code=404, detail="PDF file not found on disk")
    return candidate


@router.get("/report/{report_id}")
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

    report["_id"] = str(report["_id"])
    return report


@router.get("/reports")
def get_reports(user_email: str = Depends(get_current_user_email)):
    reports = list(
        reports_collection.find(
            {"user_email": user_email},
            {"extracted_text": 0},
        )
    )

    for report in reports:
        report["_id"] = str(report["_id"])

    return reports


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


@router.get("/verify/{report_id}")
def verify_document(report_id: str):
    if not ObjectId.is_valid(report_id):
        raise HTTPException(status_code=404, detail="Invalid Verification ID")

    report = reports_collection.find_one({"_id": ObjectId(report_id)})
    if not report:
        raise HTTPException(status_code=404, detail="Invalid Verification ID")

    return {
        "verification_status": report.get("verification_status"),
        "document_category": report.get("document_category"),
        "filename": report.get("filename"),
        "fraud_risk": report.get("fraud_risk"),
        "confidence_score": report.get("confidence_score"),
        "document_hash": report.get("document_hash"),
    }