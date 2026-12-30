from app.services.fraud_detection_service import analyze_document
from app.validators.india_ids import (
    is_valid_aadhaar,
    is_valid_pan,
    verhoeff_check_digit,
    verhoeff_valid,
)


def test_verhoeff_known_vector_and_mutation():
    assert verhoeff_valid("2363") is True
    assert verhoeff_valid("2364") is False


def test_synthetic_aadhaar_checksum_generation_and_mutation():
    base_11 = "23456789012"
    check = verhoeff_check_digit(base_11)
    candidate = base_11 + check
    assert len(candidate) == 12
    assert is_valid_aadhaar(candidate) is True

    mutated = ("3" if candidate[0] != "3" else "4") + candidate[1:]
    assert is_valid_aadhaar(mutated) is False


def test_pan_structure_validation():
    assert is_valid_pan("ABCPE1234F") is True
    assert is_valid_pan("abcpe1234f") is True
    assert is_valid_pan("ABCDE1234F") is False


def test_invoice_arithmetic_mismatch_flags_needs_review():
    clean = analyze_document(
        extracted_text="Tax Invoice INV-100 Subtotal 5000 GST 900 Total 5900",
        metadata={},
        document_category="Invoice",
        pan_number=None,
        aadhaar_number=None,
        name=None,
        dob=None,
        invoice_number="INV-100",
        total_amount="5900",
        subtotal=5000.0,
        tax_amount=900.0,
        vision_analysis={},
        tampering_analysis={},
        quality_status="Good",
        source_type="text_pdf",
    )
    assert "Invoice total does not equal subtotal plus tax" not in clean["reasons"]

    mismatched = analyze_document(
        extracted_text="Tax Invoice INV-100 Subtotal 5000 GST 900 Total 9900",
        metadata={},
        document_category="Invoice",
        pan_number=None,
        aadhaar_number=None,
        name=None,
        dob=None,
        invoice_number="INV-100",
        total_amount="9900",
        subtotal=5000.0,
        tax_amount=900.0,
        vision_analysis={},
        tampering_analysis={},
        quality_status="Good",
        source_type="text_pdf",
    )
    assert mismatched["verification_status"] == "Needs Review"
    assert "Invoice total does not equal subtotal plus tax" in mismatched["reasons"]