import io
import numpy as np
import cv2
from PIL import Image, ImageDraw
from reportlab.pdfgen import canvas
from app.services.tampering_detection_service import (
    analyze_ela,
    analyze_metadata_forensics,
)
from app.services.document_classifier_service import classify_document
from app.services.ocr_service import extract_text_from_image, extract_text_from_pdf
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


def _make_random_image_bytes(width=800, height=600):
    """Generates a random noise JPEG simulating a non-document image."""
    rng = np.random.default_rng(42)
    img = rng.integers(0, 256, size=(height, width, 3), dtype=np.uint8)
    ok, buf = cv2.imencode(".jpg", img)
    assert ok
    return buf.tobytes()


def _make_synthetic_pan_image_bytes():
    """Generates a clean white image with PAN-like text for OCR testing."""
    img = Image.new("RGB", (900, 550), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    draw.rectangle([20, 20, 880, 530], outline=(0, 0, 0), width=4)
    draw.text((60, 60), "INCOME TAX DEPARTMENT", fill=(0, 0, 0))
    draw.text((60, 120), "GOVT. OF INDIA", fill=(0, 0, 0))
    draw.text((60, 180), "PERMANENT ACCOUNT NUMBER", fill=(0, 0, 0))
    draw.text((60, 240), "ABCDE1234F", fill=(0, 0, 0))
    draw.text((60, 300), "NAME: TEST USER", fill=(0, 0, 0))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _make_synthetic_invoice_pdf_bytes():
    """Generates a simple in-memory Invoice PDF."""
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    c.drawString(72, 750, "TAX INVOICE")
    c.drawString(72, 720, "BILL TO: Acme Corp")
    c.drawString(72, 690, "SUBTOTAL: 5000")
    c.drawString(72, 660, "GST: 900")
    c.drawString(72, 630, "TOTAL AMOUNT: 5900")
    c.save()
    return buf.getvalue()


def _assert_native_types(obj):
    """Ensures no NumPy scalar/array types leak into MongoDB BSON payloads."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            assert isinstance(k, str)
            _assert_native_types(v)
    elif isinstance(obj, (list, tuple)):
        for item in obj:
            _assert_native_types(item)
    else:
        assert not isinstance(obj, (np.generic, np.ndarray)), f"Found NumPy type: {type(obj)}"


# =========================
# 1. CLASSIFIER TESTS
# =========================

def test_classifier_rejects_own_report():
    text = "TrustChain AI Verification Report - PAN Number: Not Found"
    assert classify_document(text) == "Unknown Document"


def test_classifier_detects_pan():
    text = "INCOME TAX DEPARTMENT GOVT. OF INDIA PERMANENT ACCOUNT NUMBER ABCDE1234F"
    assert classify_document(text) == "PAN Card"


def test_classifier_detects_invoice():
    text = "TAX INVOICE BILL TO Acme Corp SUBTOTAL 5000 GST 900 TOTAL AMOUNT 5900"
    assert classify_document(text) == "Invoice"


# =========================
# 2. OCR + PDF TESTS
# =========================

def test_pdf_extraction_and_classification():
    pdf_bytes = _make_synthetic_invoice_pdf_bytes()
    text, _metadata, _preview = extract_text_from_pdf(pdf_bytes)
    assert "TAX INVOICE" in text.upper()
    assert classify_document(text) == "Invoice"


def test_image_ocr_on_synthetic_pan():
    img_bytes = _make_synthetic_pan_image_bytes()
    text, _metadata = extract_text_from_image(img_bytes)
    assert len(text.strip()) > 0
    assert classify_document(text) == "PAN Card"


# =========================
# 3. VISION PIPELINE TESTS
# =========================

def test_vision_pipeline_on_random_image_returns_bson_safe_types():
    img_bytes = _make_random_image_bytes()
    results = {
        "blur": detect_blur(img_bytes),
        "contour": detect_document_contour(img_bytes),
        "screenshot": detect_screenshot(img_bytes),
        "brightness": analyze_brightness(img_bytes),
        "edge_density": analyze_edge_density(img_bytes),
        "text_regions": detect_text_regions(img_bytes),
        "suspicious_crop": detect_suspicious_crop(img_bytes),
        "compression": analyze_compression_artifacts(img_bytes),
    }
    _assert_native_types(results)


def test_compression_artifact_analysis_detects_heavy_jpeg():
    rng = np.random.default_rng(7)
    img = rng.integers(0, 256, size=(400, 600, 3), dtype=np.uint8)

    ok_low, buf_low = cv2.imencode(".jpg", img, [int(cv2.IMWRITE_JPEG_QUALITY), 15])
    assert ok_low
    low_q_result = analyze_compression_artifacts(buf_low.tobytes())
    _assert_native_types(low_q_result)
    assert low_q_result["image_format"] == "JPEG"
    assert low_q_result["heavy_compression_detected"] is True

    ok_high, buf_high = cv2.imencode(".jpg", img, [int(cv2.IMWRITE_JPEG_QUALITY), 95])
    assert ok_high
    high_q_result = analyze_compression_artifacts(buf_high.tobytes())
    _assert_native_types(high_q_result)
    assert high_q_result["heavy_compression_detected"] is False

    # =========================
# 4. TAMPERING & METADATA TESTS
# =========================

def test_ela_returns_bson_safe_output():
    img_bytes = _make_random_image_bytes()
    result = analyze_ela(img_bytes)
    _assert_native_types(result)
    assert result["ela_applicable"] is True
    assert "suspicious_ela" in result


def test_metadata_forensics_detects_editing_software():
    edited_meta = {"source_type": "pdf", "producer": "Adobe Photoshop 2025"}
    result = analyze_metadata_forensics(edited_meta)
    _assert_native_types(result)
    assert result["has_editing_software"] is True
    assert "photoshop" in result["detected_tools"]

    clean_meta = {"source_type": "image", "format": "JPEG", "mode": "RGB", "size": (800, 600)}
    clean_result = analyze_metadata_forensics(clean_meta)
    _assert_native_types(clean_result)
    assert clean_result["has_editing_software"] is False