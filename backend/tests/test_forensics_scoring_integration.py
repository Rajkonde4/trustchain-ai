import io

from reportlab.pdfgen import canvas

from app.services.fraud_detection_service import analyze_document
from app.services.ocr_service import extract_text_from_pdf
from app.services.tampering_detection_service import analyze_metadata_forensics


def test_pdf_metadata_forensics_flows_into_analyze_document(tmp_path):
    pdf_path = tmp_path / "edited_invoice.pdf"
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    c.setProducer("Adobe Photoshop 25")
    c.setCreator("Canva")
    c.drawString(72, 720, "TAX INVOICE Invoice No: INV-1 Total Amount: Rs 100")
    c.save()
    pdf_bytes = buf.getvalue()
    pdf_path.write_bytes(pdf_bytes)

    extracted_text, metadata, _ = extract_text_from_pdf(pdf_bytes)
    forensics = analyze_metadata_forensics(metadata)
    result = analyze_document(
        extracted_text=extracted_text,
        metadata=metadata,
        document_category="Invoice",
        invoice_number="INV-1",
        total_amount="100",
        tampering_analysis={"metadata_forensics": forensics, "ela_analysis": {}},
        source_type="text_pdf",
    )

    assert forensics["has_editing_software"] is True
    assert result["verification_status"] == "Needs Review"
    assert result["risk_score"] == 25
    assert any("photoshop" in str(r).lower() for r in result["reasons"])


def test_metadata_forensics_ignores_non_target_keys_and_substrings():
    result = analyze_metadata_forensics(
        {
            "producer": "Contestant Report Tool",
            "comment": "gimp-like",
        }
    )

    assert result["has_editing_software"] is False
    assert result["detected_tools"] == []