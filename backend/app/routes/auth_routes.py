from fastapi import APIRouter, HTTPException, status

from app.utils.auth_utils import (
    hash_password,
    verify_password,
    create_access_token,
)
from app.utils.response_handler import (
    success_response,
    error_response,
)
from app.models.auth_models import (
    SignupRequest,
    LoginRequest,
)
from app.models.response_models import StandardResponse

router = APIRouter()

# =========================
# INJECTED COLLECTION
# =========================

users_collection = None


# =========================
# SIGNUP
# =========================

@router.post(
    "/signup",
    response_model=StandardResponse,
    status_code=status.HTTP_201_CREATED,
)
def signup(data: SignupRequest):
    normalized_email = data.email.strip().lower()
    existing_user = users_collection.find_one({"email": normalized_email})

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User already exists",
        )

    hashed_password = hash_password(data.password)

    user_data = {
        "name": data.name.strip(),
        "email": normalized_email,
        "password": hashed_password,
    }

    users_collection.insert_one(user_data)

    return success_response("Signup successful")


# =========================
# LOGIN
# =========================

@router.post("/login", response_model=StandardResponse)
def login(data: LoginRequest):
    normalized_email = data.email.strip().lower()
    user = users_collection.find_one({"email": normalized_email})

    if not user:
        return error_response("Invalid Email")

    valid_password = verify_password(data.password, user["password"])

    if not valid_password:
        return error_response("Invalid Password")

    token = create_access_token({
        "email": user["email"],
        "name": user["name"],
    })

    return success_response(
        "Login successful",
        {
            "access_token": token,
            "user": {
                "id": str(user["_id"]),
                "name": user["name"],
                "email": user["email"],
            },
        },
    )