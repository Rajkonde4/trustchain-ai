from unittest import result

from app.services.fraud_detection_service import analyze_document


def test_text_pdf_skips_contour_and_ela_risk():
    result = analyze_document(
        extracted_text="TAX INVOICE GSTIN 27ABCDE1234F1Z5 TOTAL 5900.00",
        metadata={"Producer": "ReportLab"},
        document_category="Invoice",
        invoice_number="INV-101",
        total_amount="5900.00",
        vision_analysis={
            "contour_analysis": {
                "document_detected": False,
                "reason": "No document boundary detected",
            },
            "screenshot_analysis": {
                "is_screenshot": True,
                "reason": "Possible mobile screenshot detected",
            },
            "crop_analysis": {
                "suspicious_crop": True,
                "reason": "Suspicious crop dimensions detected",
            },
        },
        tampering_analysis={
            "ela_analysis": {
                "suspicious_ela": True,
                "reason": "Localized ELA error-level anomalies detected",
            },
        },
        source_type="text_pdf",
    )

    assert result["risk_score"] == 0
    assert result["fraud_risk"] == "Low"
    assert result["verification_status"] == "Checks Passed"
    assert not any("boundary" in str(r).lower() for r in result["reasons"])


def test_capture_heuristics_do_not_inflate_fraud_risk():
    result = analyze_document(
        extracted_text="INCOME TAX DEPARTMENT ABCDE1234F 04/08/2005 RAJ KONDE",
        metadata={},
        document_category="PAN Card",
        pan_number="ABCDE1234F",
        name="RAJ KONDE",
        dob="04/08/2005",
        vision_analysis={
            "contour_analysis": {"document_detected": False},
            "screenshot_analysis": {"is_screenshot": True},
            "crop_analysis": {"suspicious_crop": True},
        },
        source_type="image_or_scan",
    )

    assert result["risk_score"] == 0
    assert result["heuristic_score"] == result["confidence_score"]


def test_whole_word_matching_avoids_contestant_false_positive():
   result = analyze_document(
            extracted_text="INCOME TAX DEPARTMENT ABCPE1234F 04/08/2005 RAJ KONDE",
            metadata={},
            document_category="PAN Card",
            pan_number="ABCPE1234F",
            name="RAJ KONDE",
            dob="04/08/2005",
            vision_analysis={
                "contour_analysis": {"document_detected": False},
                "screenshot_analysis": {"is_screenshot": True},
                "crop_analysis": {"suspicious_crop": True},
            },
            source_type="image_or_scan",
        )

assert result["risk_score"] == 0
assert not any("placeholder" in str(r).lower() for r in result["reasons"])