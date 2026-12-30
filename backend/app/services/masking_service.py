import hashlib
import hmac
import re

from app.config import settings

_PLACEHOLDERS = {"", "n/a", "na", "none", "null", "not found", "not extracted", "unknown"}


def _is_placeholder(value: str | None) -> bool:
    if value is None:
        return True
    return str(value).strip().lower() in _PLACEHOLDERS


def keyed_hash(value: str | None) -> str | None:
    if _is_placeholder(value):
        return None
    normalised = re.sub(r"[\s-]+", "", str(value).strip()).upper()
    if not normalised:
        return None
    key = (getattr(settings, "PII_HASH_KEY", "") or "").encode("utf-8")
    return hmac.new(key, normalised.encode("utf-8"), hashlib.sha256).hexdigest()


def mask_pan(pan: str | None) -> str | None:
    if _is_placeholder(pan):
        return None
    cleaned = re.sub(r"\s+", "", str(pan)).upper()
    if re.fullmatch(r"\*{4,}[A-Z0-9]{3,4}", cleaned):
        return cleaned
    if len(cleaned) <= 4:
        return "*" * len(cleaned)
    return f"{'*' * (len(cleaned) - 4)}{cleaned[-4:]}"


def mask_aadhaar(aadhaar: str | None) -> str | None:
    if _is_placeholder(aadhaar):
        return None
    text = str(aadhaar).strip()
    if re.fullmatch(r"X{4}-X{4}-\d{4}", text, flags=re.IGNORECASE):
        return text.upper()
    digits = re.sub(r"\D", "", text)
    if not digits:
        return None
    if len(digits) <= 4:
        return "X" * len(digits)
    return f"XXXX-XXXX-{digits[-4:]}"


def mask_dob(dob: str | None) -> str | None:
    if _is_placeholder(dob):
        return None
    text = str(dob).strip()
    if re.fullmatch(r"\*\*/\*\*/\d{4}", text):
        return text
    if len(text) <= 4:
        return "****"
    if re.fullmatch(r"\d{4}[-/]\d{2}[-/]\d{2}", text):
        return f"**/**/{text[:4]}"
    if "/" in text or "-" in text:
        return f"**/**/{text[-4:]}"
    return f"****{text[-4:]}"