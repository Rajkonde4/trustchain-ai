import logging
import os
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt
from jose.exceptions import ExpiredSignatureError
from passlib.context import CryptContext
from passlib.exc import UnknownHashError

from app.config.settings import ALGORITHM, SECRET_KEY

logger = logging.getLogger("trustchain.auth")

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str | None) -> bool:
    if (
        not plain_password
        or not isinstance(hashed_password, str)
        or not hashed_password.strip()
    ):
        return False
    try:
        return pwd_context.verify(plain_password, hashed_password)
    except UnknownHashError:
        logger.warning("Unrecognized password hash format encountered during login")
        return False
    except ValueError:
        logger.warning("Malformed password hash encountered during login")
        return False


def create_access_token(data: dict, expires_minutes: int | None = None) -> str:
    now = datetime.now(timezone.utc)
    ttl_minutes = expires_minutes if expires_minutes is not None else ACCESS_TOKEN_EXPIRE_MINUTES
    payload = {
        **data,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=ttl_minutes)).timestamp()),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def verify_token(token: str) -> dict | None:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        if not isinstance(payload, dict) or not payload.get("email"):
            return None
        return payload
    except ExpiredSignatureError:
        logger.warning("JWT token expired")
        return None
    except JWTError as exc:
        logger.warning("JWT verification failed: %s", exc.__class__.__name__)
        return None
    except Exception as exc:
        logger.warning("Unexpected token error: %s", exc.__class__.__name__)
        return None