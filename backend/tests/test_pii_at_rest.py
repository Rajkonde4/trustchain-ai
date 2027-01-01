import io

import fitz
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from app.dependencies.auth import get_current_user_email
from app.routes import report_routes, upload_routes
from app.services.pdf_service import generate_pdf_report
from main import app


class _CapturingCollection:
    def __init__(self):
        self.inserted = []

    def insert_one(self, doc):
        self.inserted.append(dict(doc))
        return doc

    def update_one(self, filt, update):
        if "$set" in update:
            for doc in self.inserted:
                if doc.get("_id") == filt.get("_id"):
                    doc.update(update["$set"])
                    break

    def find_one(self, query, projection=None):
        for doc in self.inserted:
            if "_id" in query and doc.get("_id") != query["_id"]:
                continue
            if "user_email" in query and doc.get("user_email") != query["user_email"]:
                continue
            return dict(doc)
        return None


def _make_pan_png_bytes() -> bytes:
    img = Image.new("RGB", (600, 350), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    draw.text((40, 40), "INCOME TAX DEPARTMENT", fill=(0, 0, 0))
    draw.text((40, 90), "Name: RAJ KONDE", fill=(0, 0, 0))
    draw.text((40, 140), "PAN: ABCDE1234F", fill=(0, 0, 0))
    draw.text((40, 190), "DOB: 04/08/2005", fill=(0, 0, 0))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_upload_stores_masked_fields_and_relative_pdf(monkeypatch, tmp_path):
    fake_col = _CapturingCollection()
    monkeypatch.setenv("DISABLE_SPAWN_TIMEOUTS", "1")
    monkeypatch.setattr(upload_routes, "reports_collection", fake_col)
    monkeypatch.setattr(report_routes, "reports_collection", fake_col)
    monkeypatch.setattr(upload_routes, "generate_pdf_report", lambda **kwargs: str(tmp_path / "out.pdf"))
    monkeypatch.setattr(
        upload_routes,
        "extract_text_from_image",
        lambda _: ("INCOME TAX DEPARTMENT\nName: RAJ KONDE\nABCDE1234F\n04/08/2005", {"Producer": "Test"}),
    )
    monkeypatch.setattr(upload_routes, "_run_vision_suite", lambda _: {
        "blur": {"blur_score": 120, "is_blurry": False, "reason": "ok"},
        "contour": {"document_detected": True, "reason": "ok"},
        "screenshot": {"is_screenshot": False, "reason": "ok"},
        "brightness": {"brightness_score": 150, "is_dark": False, "reason": "ok"},
        "edge": {"edge_score": 100, "low_edges": False, "reason": "ok"},
        "text_regions": {"text_regions_detected": True, "region_count": 4, "reason": "ok"},
        "crop": {"suspicious_crop": False, "reason": "ok"},
        "compression": {"heavy_compression_detected": False, "reason": "ok"},
        "ela": {"suspicious_ela": False, "reason": "ok"},
        "image_quality": {"blur_score": 120, "quality_status": "Good"},
    })

    app.dependency_overrides[get_current_user_email] = lambda: "owner@example.com"
    try:
        client = TestClient(app)
        res = client.post(
            "/upload",
            files={"file": ("pan.png", _make_pan_png_bytes(), "image/png")},
        )
        assert res.status_code == 200
        assert len(fake_col.inserted) == 1
        stored = fake_col.inserted[0]

        for forbidden_key in ("pan_number", "aadhaar_number", "dob", "extracted_text"):
            assert forbidden_key not in stored
        assert stored["pan_masked"] == "******234F"
        assert stored["dob_masked"] == "**/**/2005"
        assert stored["has_extracted_text"] is True
        assert stored["extracted_text_length"] > 0
        assert not stored["pdf_report"].startswith("/")
        assert "ABCDE1234F" not in str(stored)
    finally:
        app.dependency_overrides.pop(get_current_user_email, None)


def test_pdf_contains_masked_identifiers_only(monkeypatch, tmp_path):
    monkeypatch.setattr("app.services.pdf_service.REPORTS_DIR", tmp_path)
    monkeypatch.setattr("app.services.pdf_service.QR_CODES_DIR", tmp_path)

    pdf_path = generate_pdf_report(
        report_id="rep-1",
        file="pan.png",
        document_category="PAN Card",
        verification_status="Checks Passed",
        fraud_risk="Low",
        confidence_score=95,
        document_hash="hash123",
        name="RAJ KONDE",
        pan_number="ABCDE1234F",
        aadhaar_number="2345 6789 0124",
        dob="01/01/1990",
        gender="Not Found",
        invoice_number=None,
        total_amount=None,
        verification_url="https://example.com/verify/tok",
        fraud_reasons=[],
    )

    doc = fitz.open(pdf_path)
    text = "\n".join(page.get_text() for page in doc)
    doc.close()

    assert "ABCDE1234F" not in text
    assert "2345 6789 0124" not in text
    assert "01/01/1990" not in text
    assert "******234F" in text


def test_download_works_with_relative_pdf_report(monkeypatch, tmp_path):
    from bson import ObjectId

    monkeypatch.setattr(report_routes, "REPORTS_DIR", tmp_path.resolve())
    oid = ObjectId()
    rel_name = f"report_{oid}.pdf"
    (tmp_path / rel_name).write_bytes(b"%PDF-1.4\n%%EOF\n")

    fake_col = _CapturingCollection()
    fake_col.inserted.append({
        "_id": oid,
        "user_email": "owner@example.com",
        "pdf_report": rel_name,
    })
    monkeypatch.setattr(report_routes, "reports_collection", fake_col)
    app.dependency_overrides[get_current_user_email] = lambda: "owner@example.com"
    app.dependency_overrides[report_routes.get_download_user_email] = lambda: "owner@example.com"

    try:
        client = TestClient(app)
        res = client.get(f"/download-report/{oid}")
        assert res.status_code == 200
    finally:
        app.dependency_overrides.pop(get_current_user_email, None)
        app.dependency_overrides.pop(report_routes.get_download_user_email, None)