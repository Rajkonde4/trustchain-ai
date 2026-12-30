from pathlib import Path
from starlette.requests import Request
import pytest
from fastapi import HTTPException

from app.services.fraud_detection_service import analyze_document
from app.routes import auth_routes, report_routes, upload_routes
from app.models.auth_models import SignupRequest


def test_pan_normalization_and_quality_penalty_cap():
    vision_analysis = {
        "blur_analysis": {"is_blurry": True, "reason": "Image appears blurry"},
        "contour_analysis": {"document_detected": True, "reason": "Document boundary detected"},
        "screenshot_analysis": {"is_screenshot": False, "reason": "No screenshot patterns detected"},
        "brightness_analysis": {"is_dark": False, "reason": "Brightness acceptable"},
        "edge_analysis": {"low_edges": True, "reason": "Very low document edge density"},
        "text_region_analysis": {"text_regions_detected": False, "region_count": 0, "reason": "Very few text regions detected"},
        "crop_analysis": {"suspicious_crop": False, "reason": "Crop dimensions acceptable"},
        "compression_analysis": {"heavy_compression_detected": False, "reason": "No significant compression artifacts detected"},
    }

    result = analyze_document(
        extracted_text="INCOME TAX DEPARTMENT PERMANENT ACCOUNT NUMBER ABCPE1234F DOB 01/01/1990",
        metadata={},
        document_category="PAN Card",
        pan_number="  abcpe1234f \n",
        aadhaar_number=None,
        name="RAJ KONDE",
        dob="01/01/1990",
        invoice_number=None,
        total_amount=None,
        blur_score=40.0,
        quality_status="Blurry",
        vision_analysis=vision_analysis,
        tampering_analysis={},
    )

    assert result["risk_score"] == 0
    assert result["confidence_score"] >= 85
    assert not any("Invalid PAN format" in r for r in result["reasons"])


def test_duplicate_signup_returns_409():
    class FakeUsers:
        def __init__(self):
            self.docs = [{"email": "raj@example.com", "name": "Raj", "password": "hashed"}]

        def find_one(self, query):
            return next((d for d in self.docs if d["email"] == query["email"]), None)

        def insert_one(self, doc):
            self.docs.append(doc)

    request = Request(
        {
            "type": "http",
            "method": "POST",
            "path": "/signup",
            "headers": [],
            "client": ("127.0.0.1", 12345),
        }
    )

    original = auth_routes.users_collection
    auth_routes.users_collection = FakeUsers()
    try:
        with pytest.raises(HTTPException) as exc:
            auth_routes.signup(
                SignupRequest(name="  Raj  ", email="RAJ@example.com ", password="Password123!"),
                request,
            )
        assert exc.value.status_code == 409
    finally:
        auth_routes.users_collection = original


def test_upload_filename_sanitization():
    assert upload_routes._sanitize_filename(r"..\..\evil\pan_scan.png") == "pan_scan.png"
    assert upload_routes._sanitize_filename("   ") == "upload"
    assert upload_routes._sanitize_filename(None) == "upload"


def test_report_path_containment(tmp_path, monkeypatch):
    reports_dir = tmp_path / "reports"
    reports_dir.mkdir()
    valid_pdf = reports_dir / "report_123.pdf"
    valid_pdf.write_bytes(b"%PDF-1.4 test")

    monkeypatch.setattr(report_routes, "REPORTS_DIR", str(reports_dir))

    assert Path(report_routes._safe_report_path("123", str(valid_pdf))) == valid_pdf.resolve()

    outside_file = tmp_path / "secret.pdf"
    outside_file.write_bytes(b"%PDF-1.4 secret")
    with pytest.raises(HTTPException) as exc:
        report_routes._safe_report_path("123", str(outside_file))
    assert exc.value.status_code == 403