import re

CURRENCY_PREFIX = r"(?:INR|Rs\.?|₹|USD|\$)"
AMOUNT_PATTERN = r"([0-9][0-9,]*(?:\.[0-9]{1,2})?)"


# =========================
# EXTRACT PAN NUMBER
# =========================

def extract_pan_number(text: str) -> str:
    if not text:
        return "Not Found"

    match = re.search(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b", text.upper())
    return match.group(0) if match else "Not Found"


# =========================
# EXTRACT AADHAAR NUMBER
# =========================

def extract_aadhaar_number(text: str) -> str:
    if not text:
        return "Not Found"

    match = re.search(r"\b\d{4}\s?\d{4}\s?\d{4}\b", text)
    return match.group(0) if match else "Not Found"


# =========================
# EXTRACT DOB
# =========================

def extract_dob(text: str) -> str:
    if not text:
        return "Not Found"

    match = re.search(r"\b\d{2}[/-]\d{2}[/-]\d{4}\b", text)
    return match.group(0) if match else "Not Found"


# =========================
# EXTRACT INVOICE NUMBER
# =========================

def extract_invoice_number(text: str) -> str:
    if not text:
        return "Not Found"

    patterns = [
        r"\bInvoice\s*(?:No\.?|Number|#)\s*[:\-]?\s*([A-Z0-9\-]+)",
        r"Invoice\s*#[:\-]?\s*([A-Z0-9\-]+)",
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1).strip()

    return "Not Found"


# =========================
# EXTRACT TOTAL AMOUNT
# =========================

def extract_total_amount(text: str) -> str:
    if not text:
        return "Not Found"

    patterns = [
        rf"\b(?:Total\s*Amount|Grand\s*Total|Amount\s*Due|Amount\s*Payable|Balance\s*Due)\b\s*[:\-]?\s*{CURRENCY_PREFIX}?\s*{AMOUNT_PATTERN}",
        rf"{CURRENCY_PREFIX}\s*{AMOUNT_PATTERN}",
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1).replace(",", "").strip()

    return "Not Found"


# =========================
# EXTRACT NAME
# =========================

def extract_name(text: str) -> str:
    if not text:
        return "Not Extracted"

    blocked_headers = {
        "INCOME TAX DEPARTMENT",
        "PERMANENT ACCOUNT NUMBER",
        "GOVERNMENT OF INDIA",
        "TAX INVOICE",
    }
    blocked_prefixes = (
        "VID",
        "UID",
        "ENROLMENT",
        "ENROLLMENT",
        "AADHAAR",
        "AADHAR",
        "PAN",
        "DOB",
        "YOB",
        "INVOICE",
        "TOTAL",
    )

    for raw_line in text.splitlines():
        line = " ".join(raw_line.strip().split())
        if not line:
            continue
        upper = line.upper()
        if upper in blocked_headers:
            continue
        if re.match(rf"^(?:{'|'.join(blocked_prefixes)})\b\s*[:\-]?", upper):
            continue

        digits = sum(ch.isdigit() for ch in line)
        letters = sum(ch.isalpha() for ch in line)
        if letters == 0 or digits > letters * 0.4:
            continue

        words = line.split()
        if len(words) >= 2 and line.isupper() and len(line) < 40:
            return line

    return "Not Extracted"