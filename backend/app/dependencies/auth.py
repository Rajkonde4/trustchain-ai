from typing import Optional
from fastapi import Header, HTTPException, Query

from app.utils.auth_utils import verify_token


def _extract_token(
    authorization: Optional[str] = None,
    token_query: Optional[str] = None,
) -> str:
    if authorization:
        if not authorization.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Unauthorized")
        parts = authorization.split(" ", 1)
        if len(parts) != 2 or not parts[1].strip():
            raise HTTPException(status_code=401, detail="Unauthorized")
        return parts[1].strip()

    if token_query and token_query.strip():
        return token_query.strip()

    raise HTTPException(status_code=401, detail="Unauthorized")


def get_current_user_email(authorization: Optional[str] = Header(None)) -> str:
    token = _extract_token(authorization=authorization)
    payload = verify_token(token)
    if not payload or not isinstance(payload, dict) or not payload.get("email"):
        raise HTTPException(status_code=401, detail="Invalid Token")
    return payload["email"]


def get_download_user_email(
    authorization: Optional[str] = Header(None),
    token: Optional[str] = Query(None),
) -> str:
    raw_token = _extract_token(authorization=authorization, token_query=token)
    payload = verify_token(raw_token)
    if not payload or not isinstance(payload, dict) or not payload.get("email"):
        raise HTTPException(status_code=401, detail="Invalid Token")
    return payload["email"]