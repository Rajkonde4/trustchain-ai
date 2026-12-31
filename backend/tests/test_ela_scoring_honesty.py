from app.services.fraud_detection_service import ELA_HEURISTIC_REASON, analyze_document


def test_ela_only_forces_needs_review_without_increasing_risk_score():
    baseline = analyze_document(
        extracted_text="TAX INVOICE Invoice No: INV-1 Total Amount: Rs 100",
        metadata={"source_type": "image"},
        document_category="Invoice",
        invoice_number="INV-1",
        total_amount="100",
        vision_analysis={},
        tampering_analysis={"ela_analysis": {"suspicious_ela": False}},
        quality_status="Good",
        source_type="image_or_scan",
    )

    flagged = analyze_document(
        extracted_text="TAX INVOICE Invoice No: INV-1 Total Amount: Rs 100",
        metadata={"source_type": "image"},
        document_category="Invoice",
        invoice_number="INV-1",
        total_amount="100",
        vision_analysis={},
        tampering_analysis={"ela_analysis": {"suspicious_ela": True}},
        quality_status="Good",
        source_type="image_or_scan",
    )

    assert flagged["risk_score"] == baseline["risk_score"]
    assert flagged["verification_status"] == "Needs Review"
    assert flagged["fraud_risk"] == "Medium"
    assert ELA_HEURISTIC_REASON in flagged["reasons"]
    assert ELA_HEURISTIC_REASON not in flagged["quality_issues"]


def test_clean_text_pdf_keeps_checks_passed():
    result = analyze_document(
        extracted_text="TAX INVOICE Invoice No: INV-1 Total Amount: Rs 100",
        metadata={"source_type": "pdf", "text_pages": 1, "ocr_pages": 0},
        document_category="Invoice",
        invoice_number="INV-1",
        total_amount="100",
        vision_analysis={},
        tampering_analysis={"ela_analysis": {"suspicious_ela": True}},
        quality_status="Unknown",
        source_type="text_pdf",
    )

    assert result["verification_status"] == "Checks Passed"
    assert result["fraud_risk"] == "Low"
    assert result["risk_score"] == 0