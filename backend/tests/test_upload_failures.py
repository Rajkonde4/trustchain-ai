import io
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image
import pymupdf

from app.dependencies.auth import get_current_user_email
from app.routes import upload_routes
from app.services import pdf_service
from main import app


class _FakeCollection:
    def __init__(self):
        self.docs = []

    def insert_one(self, doc):
        self.docs.append(doc)

    def update_one(self, filt, update):
        if "$set" in update:
            for doc in self.docs:
                if doc.get("_id") == filt.get("_id"):
                    doc.update(update["$set"])
                    break


def _valid_png_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), color=(240, 240, 240)).save(buf, format="PNG")
    return buf.getvalue()


def test_sanitize_filename_strips_traversal_and_markup():
    assert upload_routes._sanitize_filename("..\\..\\<b>x.png") == "bx.png"


def test_markup_filenames_produce_valid_pdfs(monkeypatch, tmp_path):
    fake_col = _FakeCollection()
    monkeypatch.setattr(upload_routes, "reports_collection", fake_col)
    monkeypatch.setattr(pdf_service, "REPORTS_DIR", tmp_path / "reports")
    monkeypatch.setattr(pdf_service, "QR_CODES_DIR", tmp_path / "qr_codes")
    monkeypatch.setattr(
        upload_routes,
        "extract_text_from_image",
        lambda _data: ("TAX INVOICE ABCPE1234F", {"source_type": "image"}),
    )
    monkeypatch.setattr(upload_routes, "_run_vision_suite", lambda _data: {
        "blur": {"blur_score": 150.0, "is_blurry": False, "reason": "ok"},
        "contour": {"document_detected": True, "reason": "ok"},
        "screenshot": {"is_screenshot": False, "reason": "ok"},
        "brightness": {"brightness_score": 180.0, "is_dark": False, "reason": "ok"},
        "edge": {"edge_score": 25.0, "low_edges": False, "reason": "ok"},
        "text_regions": {"text_regions_detected": True, "region_count": 10, "reason": "ok"},
        "crop": {"suspicious_crop": False, "reason": "ok"},
        "compression": {"image_format": "PNG", "blockiness_ratio": 1.0, "quantization_mean": None, "heavy_compression_detected": False, "reason": "ok"},
        "ela": {"ela_applicable": False, "ela_mean": 0.0, "ela_max": 0.0, "ela_std": 0.0, "hotspot_ratio": 0.0, "suspicious_ela": False, "reason": "ok"},
        "image_quality": {"blur_score": 150.0, "quality_status": "Good"},
    })

    app.dependency_overrides[get_current_user_email] = lambda: "tester@example.com"
    try:
        client = TestClient(app)
        for name in ("<b>x.png", "<font color='red'>a&b.png"):
            res = client.post(
                "/upload",
                files={"file": (name, _valid_png_bytes(), "image/png")},
            )
            assert res.status_code == 200
            body = res.json()
            assert body["success"] is True
            pdf_file = Path(tmp_path / "reports" / f"report_{body['data']['report_id']}.pdf")
            assert pdf_file.exists()
            doc = pymupdf.open(str(pdf_file))
            assert doc.page_count >= 1
            doc.close()
    finally:
        app.dependency_overrides.clear()


def test_garbage_pdf_returns_422(monkeypatch):
    fake_col = _FakeCollection()
    monkeypatch.setattr(upload_routes, "reports_collection", fake_col)
    app.dependency_overrides[get_current_user_email] = lambda: "tester@example.com"
    try:
        client = TestClient(app)
        payload = b"%PDF-1.4\n" + b"garbage" * 50
        res = client.post(
            "/upload",
            files={"file": ("corrupt.pdf", payload, "application/pdf")},
        )
        assert res.status_code == 422
        assert res.json()["detail"] == "Unable to parse document content"
    finally:
        app.dependency_overrides.clear()