import os
from dotenv import load_dotenv

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY", "dev-insecure-secret-change-me")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
MONGO_URI = os.getenv("MONGO_URI", "")
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
REPORTS_DIR = os.getenv("REPORTS_DIR", "reports")

MAX_FILE_SIZE = 10 * 1024 * 1024
ALLOWED_FILE_TYPES = [
    "application/pdf",
    "image/png",
    "image/jpeg",
    "image/jpg",
]


def validate_runtime_settings(require_mongo: bool = False) -> None:
    missing = []
    if not os.getenv("SECRET_KEY") or SECRET_KEY == "dev-insecure-secret-change-me":
        missing.append("SECRET_KEY")
    if require_mongo and not MONGO_URI:
        missing.append("MONGO_URI")
    if missing:
        raise RuntimeError(f"Missing or insecure required environment variables: {', '.join(missing)}")