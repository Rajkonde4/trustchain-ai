import re
from pydantic import BaseModel, field_validator

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _normalize_email(value: str) -> str:
    email = (value or "").strip().lower()
    if not email or len(email) > 254 or not _EMAIL_RE.match(email):
        raise ValueError("Invalid email address")
    return email


# =========================
# SIGNUP MODEL
# =========================

class SignupRequest(BaseModel):
    name: str
    email: str
    password: str

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        cleaned = (value or "").strip()
        if not cleaned or len(cleaned) > 100:
            raise ValueError("Name must be between 1 and 100 characters")
        return cleaned

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return _normalize_email(value)

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str, info) -> str:
        if not isinstance(value, str):
            raise ValueError("Password must be a string")
        raw_bytes = value.encode("utf-8")
        if len(raw_bytes) < 8 or len(raw_bytes) > 72:
            raise ValueError("Password must be between 8 and 72 bytes")
        email = (info.data.get("email") or "").strip().lower()
        if email and value.strip().lower() == email:
            raise ValueError("Password must not match email")
        return value


# =========================
# LOGIN MODEL
# =========================

class LoginRequest(BaseModel):
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return _normalize_email(value)

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if not isinstance(value, str) or not value:
            raise ValueError("Password is required")
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password exceeds maximum length")
        return value