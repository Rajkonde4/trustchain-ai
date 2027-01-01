import os
from dotenv import load_dotenv
from PIL import Image

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY", "dev-insecure-secret-change-me")
PII_HASH_KEY = os.getenv("PII_HASH_KEY", "")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
MONGO_URI = os.getenv("MONGO_URI", "")
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
REPORTS_DIR = os.getenv("REPORTS_DIR", "reports")

MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_PDF_PAGES = int(os.getenv("MAX_PDF_PAGES", "10"))
MAX_IMAGE_PIXELS = int(os.getenv("MAX_IMAGE_PIXELS", "25000000"))
ALLOWED_FILE_TYPES = [
    "application/pdf",
    "image/png",
    "image/jpeg",
    "image/jpg",
]

# Single process-wide initialization to avoid per-request mutation across threads.
Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS

_INSECURE_SECRET_VALUES = {
    "",
    "dev-insecure-secret-change-me",
    "replace-with-a-long-random-secret",
    "replace-with-a-separate-32-plus-char-hmac-key",
    "changeme",
    "secret",
}


def validate_runtime_settings(require_mongo: bool = False) -> None:
    errors = []

    secret_val = (os.getenv("SECRET_KEY") or "").strip()
    if secret_val.lower() in _INSECURE_SECRET_VALUES or len(secret_val) < 32:
        errors.append("SECRET_KEY (must be set, non-default, and at least 32 chars)")

    pii_key_val = (os.getenv("PII_HASH_KEY") or "").strip()
    if pii_key_val.lower() in _INSECURE_SECRET_VALUES or len(pii_key_val) < 32:
        errors.append("PII_HASH_KEY (must be set, non-default, and at least 32 chars)")

    if secret_val and pii_key_val and secret_val == pii_key_val:
        errors.append("PII_HASH_KEY must not equal SECRET_KEY")

    mongo_val = (os.getenv("MONGO_URI") or "").strip()
    if require_mongo and not mongo_val:
        errors.append("MONGO_URI")

    if errors:
        raise RuntimeError(
            f"Invalid or missing runtime configuration: {', '.join(errors)}"
        )