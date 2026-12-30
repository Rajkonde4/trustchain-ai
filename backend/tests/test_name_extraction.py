from app.services.field_extraction_service import extract_name


def test_pan_next_line_name_ignores_father_and_headers():
    text = (
        "INCOME TAX DEPARTMENT\n"
        "GOVT. OF INDIA\n"
        "Name\n"
        "RAJ KONDE\n"
        "Father's Name\n"
        "SURESH KONDE\n"
        "Permanent Account Number\n"
        "ABCPE1234F"
    )
    assert extract_name(text, category="PAN Card") == "RAJ KONDE"


def test_pan_same_line_name():
    text = "INCOME TAX DEPARTMENT\nName: RAJ KONDE\nABCPE1234F"
    assert extract_name(text, category="PAN Card") == "RAJ KONDE"


def test_aadhaar_nearest_line_above_dob():
    text = (
        "GOVERNMENT OF INDIA\n"
        "RAJ KONDE\n"
        "DOB: 01/01/1990\n"
        "1234 5678 9012"
    )
    assert extract_name(text, category="Aadhaar Card") == "RAJ KONDE"


def test_invoice_and_blocked_only_return_not_found():
    assert extract_name("TAX INVOICE\nACME TRADERS PVT LTD\nTotal: 5900", category="Invoice") == "Not Found"
    assert extract_name("GOVT. OF INDIA\nINCOME TAX DEPARTMENT", category="PAN Card") == "Not Found"