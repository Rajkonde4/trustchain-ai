from typing import Optional

from fastapi import Header, HTTPException

from app.utils.auth_utils import verify_token


def _extract_bearer_token(authorization: Optional[str] = None) -> str:
    if not authorization:
        raise HTTPException(status_code=401, detail="Unauthorized")
    parts = authorization.split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1].strip():
        raise HTTPException(status_code=401, detail="Unauthorized")
    return parts[1].strip()


def get_current_user_email(authorization: Optional[str] = Header(None)) -> str:
    token = _extract_bearer_token(authorization=authorization)
    payload = verify_token(token)
    if not payload or not payload.get("email"):
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return payload["email"]


def get_download_user_email(authorization: Optional[str] = Header(None)) -> str:
    return get_current_user_email(authorization=authorization)