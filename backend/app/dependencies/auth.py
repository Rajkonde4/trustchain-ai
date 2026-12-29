from typing import Optional

from fastapi import Header, HTTPException, status

from app.utils.auth_utils import verify_token

_UNAUTHORIZED_HEADERS = {"WWW-Authenticate": "Bearer"}


def _extract_bearer_token(authorization: Optional[str] = None) -> str:
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized",
            headers=_UNAUTHORIZED_HEADERS,
        )
    parts = authorization.strip().split(None, 1)
    if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1].strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized",
            headers=_UNAUTHORIZED_HEADERS,
        )
    return parts[1].strip()


def get_current_user_email(authorization: Optional[str] = Header(None)) -> str:
    token = _extract_bearer_token(authorization=authorization)
    payload = verify_token(token)
    raw_email = payload.get("email") if isinstance(payload, dict) else None
    if not isinstance(raw_email, str) or not raw_email.strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers=_UNAUTHORIZED_HEADERS,
        )
    return raw_email.strip().lower()


def get_download_user_email(authorization: Optional[str] = Header(None)) -> str:
    return get_current_user_email(authorization=authorization)