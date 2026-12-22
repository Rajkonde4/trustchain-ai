from fastapi import APIRouter, HTTPException, status

from app.models.auth_models import LoginRequest, SignupRequest
from app.utils.auth_utils import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    create_access_token,
    hash_password,
    verify_password,
)
from app.utils.response_handler import success_response

router = APIRouter()
users_collection = None


@router.post("/signup", status_code=status.HTTP_201_CREATED)
def signup(data: SignupRequest):
    normalized_email = data.email.strip().lower()
    existing_user = users_collection.find_one({"email": normalized_email})
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User already exists",
        )

    user_doc = {
        "name": data.name.strip(),
        "email": normalized_email,
        "password_hash": hash_password(data.password),
    }
    result = users_collection.insert_one(user_doc)
    user_id = str(result.inserted_id)

    token = create_access_token({"email": normalized_email, "name": user_doc["name"]})
    return success_response(
        "Account created successfully",
        {
            "access_token": token,
            "token_type": "bearer",
            "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            "user": {
                "id": user_id,
                "name": user_doc["name"],
                "email": normalized_email,
            },
        },
    )


@router.post("/login")
def login(data: LoginRequest):
    normalized_email = data.email.strip().lower()
    user = users_collection.find_one({"email": normalized_email})
    if not user or not verify_password(data.password, user.get("password_hash", "")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    token = create_access_token({"email": user["email"], "name": user.get("name", "")})
    return success_response(
        "Login successful",
        {
            "access_token": token,
            "token_type": "bearer",
            "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            "user": {
                "id": str(user["_id"]),
                "name": user.get("name", ""),
                "email": user["email"],
            },
        },
    )