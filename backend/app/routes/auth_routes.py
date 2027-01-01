import inspect
import os
from fastapi import APIRouter, HTTPException, Request, status
from pymongo.errors import DuplicateKeyError

from app.models.auth_models import LoginRequest, SignupRequest
from app.utils.auth_utils import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    create_access_token,
    hash_password,
    verify_password,
)
from app.utils.rate_limit import check_rate_limit, get_client_ip, reset_rate_limits
from app.utils.response_handler import success_response

router = APIRouter()
users_collection = None

SIGNUP_RATE_LIMIT = int(os.getenv("SIGNUP_RATE_LIMIT", "5"))
SIGNUP_RATE_WINDOW = int(os.getenv("SIGNUP_RATE_WINDOW_SECONDS", "3600"))
LOGIN_FAIL_LIMIT = int(os.getenv("LOGIN_FAIL_LIMIT", "5"))
LOGIN_FAIL_WINDOW = int(os.getenv("LOGIN_FAIL_WINDOW_SECONDS", "900"))


def _get_users_collection():
    if users_collection is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication store unavailable",
        )
    return users_collection


def _extract_stored_hash(user: dict) -> str:
    password_hash = user.get("password_hash")
    if isinstance(password_hash, str) and password_hash.strip():
        return password_hash
    legacy_password = user.get("password")
    if isinstance(legacy_password, str) and legacy_password.strip():
        return legacy_password
    return ""


def _reset_login_rate_limit(login_key: str) -> None:
    try:
        params = inspect.signature(reset_rate_limits).parameters
    except (TypeError, ValueError):
        reset_rate_limits()
        return

    if len(params) == 0:
        reset_rate_limits()
        return

    try:
        reset_rate_limits(login_key)
    except TypeError:
        reset_rate_limits()


@router.post("/signup", status_code=status.HTTP_201_CREATED)
def signup(data: SignupRequest, request: Request):
    client_ip = get_client_ip(request)
    check_rate_limit(
        f"signup:{client_ip}",
        limit=SIGNUP_RATE_LIMIT,
        window_seconds=SIGNUP_RATE_WINDOW,
    )

    collection = _get_users_collection()
    normalized_email = data.email.strip().lower()
    existing_user = collection.find_one({"email": normalized_email})
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User already exists",
        )

    cleaned_name = data.name.strip()
    user_doc = {
        "name": cleaned_name,
        "email": normalized_email,
        "password_hash": hash_password(data.password),
    }

    try:
        result = collection.insert_one(user_doc)
    except DuplicateKeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User already exists",
        ) from exc

    user_id = str(result.inserted_id)
    token = create_access_token(
        {"sub": user_id, "email": normalized_email, "name": cleaned_name}
    )
    return success_response(
        "Account created successfully",
        {
            "access_token": token,
            "token_type": "bearer",
            "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            "user": {
                "id": user_id,
                "name": cleaned_name,
                "email": normalized_email,
            },
        },
    )


@router.post("/login")
def login(data: LoginRequest, request: Request):
    collection = _get_users_collection()
    normalized_email = data.email.strip().lower()
    login_key = f"login:{get_client_ip(request)}|{normalized_email}"

    user = collection.find_one({"email": normalized_email})
    stored_hash = _extract_stored_hash(user) if user else ""

    if not user or not verify_password(data.password, stored_hash):
        check_rate_limit(
            login_key,
            limit=LOGIN_FAIL_LIMIT,
            window_seconds=LOGIN_FAIL_WINDOW,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    _reset_login_rate_limit(login_key)
    user_id = str(user["_id"])
    user_name = user.get("name", "")
    token = create_access_token(
        {"sub": user_id, "email": user["email"], "name": user_name}
    )
    return success_response(
        "Login successful",
        {
            "access_token": token,
            "token_type": "bearer",
            "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            "user": {
                "id": user_id,
                "name": user_name,
                "email": user["email"],
            },
        },
    )