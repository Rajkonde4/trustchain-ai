import re


def mask_pan(pan: str | None) -> str | None:
    if not pan:
        return None
    cleaned = re.sub(r"\s+", "", str(pan)).upper()
    if len(cleaned) <= 4:
        return "*" * len(cleaned)
    return f"{'*' * (len(cleaned) - 4)}{cleaned[-4:]}"


def mask_aadhaar(aadhaar: str | None) -> str | None:
    if not aadhaar:
        return None
    digits = re.sub(r"\D", "", str(aadhaar))
    if not digits:
        return None
    if len(digits) <= 4:
        return "X" * len(digits)
    return f"XXXX-XXXX-{digits[-4:]}"


def mask_dob(dob: str | None) -> str | None:
    if not dob:
        return None
    text = str(dob).strip()
    if len(text) <= 4:
        return "****"
    if re.fullmatch(r"\d{4}[-/]\d{2}[-/]\d{2}", text):
        return f"**/**/{text[:4]}"
    if "/" in text or "-" in text:
        return f"**/**/{text[-4:]}"
    return f"****{text[-4:]}"