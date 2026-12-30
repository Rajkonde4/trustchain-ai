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


_BLOCKED_NAME_HEADERS = {
    "INCOME TAX DEPARTMENT",
    "PERMANENT ACCOUNT NUMBER",
    "GOVERNMENT OF INDIA",
    "GOVT. OF INDIA",
    "TAX INVOICE",
    "BILL TO",
    "TOTAL",
    "INVOICE",
}

_BLOCKED_NAME_TOKENS_RE = re.compile(
    r"\b(?:GOVT\.?|GOVERNMENT|INCOME\s+TAX|DEPARTMENT|INDIA|INVOICE|PERMANENT\s+ACCOUNT\s+NUMBER)\b",
    re.IGNORECASE,
)

_PAN_NAME_RE = re.compile(r"^[A-Za-z .]{2,40}$")
_AADHAAR_NAME_RE = re.compile(r"^[A-Za-z ]{2,40}$")
_DOB_LINE_RE = re.compile(r"\b(?:DOB|DATE\s+OF\s+BIRTH|YEAR\s+OF\s+BIRTH|YOB)\b", re.IGNORECASE)
_FATHER_LABEL_RE = re.compile(r"^(?:FATHER'?S?\s+NAME|FATHER)\s*:?$", re.IGNORECASE)
_NAME_LABEL_RE = re.compile(r"^NAME\s*:?$", re.IGNORECASE)
_NAME_INLINE_RE = re.compile(r"^NAME\s*[:\-]\s*(.+)$", re.IGNORECASE)


def _clean_candidate_name(raw: str | None) -> str | None:
    if not raw:
        return None
    cleaned = re.sub(r"^NAME\s*[:\-]\s*", "", str(raw).strip(), flags=re.IGNORECASE)
    cleaned = " ".join(cleaned.split()).strip(" .:-")
    if not cleaned:
        return None
    upper = cleaned.upper()
    if upper in _BLOCKED_NAME_HEADERS or _BLOCKED_NAME_TOKENS_RE.search(upper):
        return None
    return cleaned


def _is_valid_name_words(candidate: str, *, allow_dots: bool) -> bool:
    pattern = _PAN_NAME_RE if allow_dots else _AADHAAR_NAME_RE
    if not pattern.match(candidate):
        return False
    words = candidate.split()
    if not (2 <= len(words) <= 4):
        return False
    return all(any(ch.isalpha() for ch in w) for w in words)


# =========================
# EXTRACT NAME
# =========================

def extract_name(text: str, category: str | None = None) -> str:
    if not text:
        return "Not Found"

    normalized_category = (category or "").strip().lower()
    lines = [" ".join(raw.strip().split()) for raw in text.splitlines()]
    lines = [line for line in lines if line]

    if normalized_category == "pan card":
        for idx, line in enumerate(lines):
            inline_match = _NAME_INLINE_RE.match(line)
            if inline_match:
                candidate = _clean_candidate_name(inline_match.group(1))
                if candidate and _is_valid_name_words(candidate, allow_dots=True):
                    return candidate

            if _NAME_LABEL_RE.match(line):
                if idx > 0 and _FATHER_LABEL_RE.match(lines[idx - 1]):
                    continue
                if idx + 1 < len(lines):
                    next_line = lines[idx + 1]
                    if _FATHER_LABEL_RE.match(next_line):
                        continue
                    candidate = _clean_candidate_name(next_line)
                    if candidate and _is_valid_name_words(candidate, allow_dots=True):
                        return candidate
        return "Not Found"

    if normalized_category == "aadhaar card":
        for idx, line in enumerate(lines):
            if _DOB_LINE_RE.search(line):
                for prev_idx in range(idx - 1, -1, -1):
                    candidate = _clean_candidate_name(lines[prev_idx])
                    if candidate and _is_valid_name_words(candidate, allow_dots=False):
                        return candidate
                break
        return "Not Found"

    return "Not Found"

def _parse_amount(raw: str) -> float | None:
    cleaned = raw.replace(",", "").strip()
    try:
        return float(cleaned)
    except ValueError:
        return None


def extract_subtotal(text: str) -> float | None:
    if not text:
        return None
    match = re.search(
        rf"\b(?:Sub\s*total|Subtotal)\b\s*[:\-]?\s*{CURRENCY_PREFIX}?\s*{AMOUNT_PATTERN}",
        text,
        re.IGNORECASE,
    )
    return _parse_amount(match.group(1)) if match else None


def extract_tax_amount(text: str) -> float | None:
    if not text:
        return None

    cgst = re.search(
        rf"\bCGST\b\s*[:\-]?\s*{CURRENCY_PREFIX}?\s*{AMOUNT_PATTERN}",
        text,
        re.IGNORECASE,
    )
    sgst = re.search(
        rf"\bSGST\b\s*[:\-]?\s*{CURRENCY_PREFIX}?\s*{AMOUNT_PATTERN}",
        text,
        re.IGNORECASE,
    )
    if cgst and sgst:
        v1, v2 = _parse_amount(cgst.group(1)), _parse_amount(sgst.group(1))
        if v1 is not None and v2 is not None:
            return round(v1 + v2, 2)

    match = re.search(
        rf"\b(?:IGST|GST|Tax\s*Amount|VAT|Tax)\b\s*[:\-]?\s*{CURRENCY_PREFIX}?\s*{AMOUNT_PATTERN}",
        text,
        re.IGNORECASE,
    )
    return _parse_amount(match.group(1)) if match else None