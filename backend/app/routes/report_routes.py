import os
from bson import ObjectId
from fastapi import APIRouter, Header, HTTPException, Query
from fastapi.responses import FileResponse

from app.utils.auth_utils import verify_token

router = APIRouter()

# INJECTED COLLECTION
reports_collection = None


# =========================
# HELPER: EXTRACT USER EMAIL
# =========================

def _get_authenticated_email(authorization: str = None, token_query: str = None):
    token = None

    if authorization and authorization.startswith("Bearer "):
        parts = authorization.split(" ", 1)
        if len(parts) == 2 and parts[1].strip():
            token = parts[1].strip()
    elif token_query and token_query.strip():
        token = token_query.strip()

    if not token:
        return None, "Unauthorized"

    payload = verify_token(token)
    if not payload or not payload.get("email"):
        return None, "Invalid Token"

    return payload.get("email"), None


# =========================
# GET SINGLE REPORT
# =========================

@router.get("/report/{report_id}")
def get_single_report(
    report_id: str,
    authorization: str = Header(None),
):
    user_email, auth_error = _get_authenticated_email(authorization)
    if auth_error:
        return {"message": auth_error}

    if not ObjectId.is_valid(report_id):
        return {"message": "Invalid Report ID"}

    report = reports_collection.find_one({
        "_id": ObjectId(report_id),
        "user_email": user_email,
    })

    if not report:
        return {"message": "Report not found"}

    report["_id"] = str(report["_id"])
    return report


# =========================
# GET ALL REPORTS
# =========================

@router.get("/reports")
def get_reports(authorization: str = Header(None)):
    user_email, auth_error = _get_authenticated_email(authorization)
    if auth_error:
        return {"message": auth_error}

    reports = list(
        reports_collection.find(
            {"user_email": user_email},
            {"extracted_text": 0},
        )
    )

    for report in reports:
        report["_id"] = str(report["_id"])

    return reports


# =========================
# DOWNLOAD PDF REPORT
# =========================

@router.get("/download-report/{report_id}")
def download_report(
    report_id: str,
    authorization: str = Header(None),
    token: str = Query(None),
):
    user_email, auth_error = _get_authenticated_email(authorization, token)
    if auth_error:
        raise HTTPException(status_code=401, detail=auth_error)

    if not ObjectId.is_valid(report_id):
        raise HTTPException(status_code=400, detail="Invalid Report ID")

    report = reports_collection.find_one({
        "_id": ObjectId(report_id),
        "user_email": user_email,
    })

    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    pdf_file = report.get("pdf_report") or f"reports/report_{report_id}.pdf"
    if not os.path.exists(pdf_file):
        raise HTTPException(status_code=404, detail="PDF file not found on disk")

    return FileResponse(
        pdf_file,
        media_type="application/pdf",
        filename=f"report_{report_id}.pdf",
    )


# =========================
# VERIFY DOCUMENT (PUBLIC)
# =========================

@router.get("/verify/{report_id}")
def verify_document(report_id: str):
    if not ObjectId.is_valid(report_id):
        return {"status": "Invalid Verification ID"}

    report = reports_collection.find_one({"_id": ObjectId(report_id)})

    if not report:
        return {"status": "Invalid Verification ID"}

    return {
        "verification_status": report.get("verification_status"),
        "document_category": report.get("document_category"),
        "filename": report.get("filename"),
        "fraud_risk": report.get("fraud_risk"),
        "confidence_score": report.get("confidence_score"),
        "document_hash": report.get("document_hash"),
    }