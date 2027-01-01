from contextlib import asynccontextmanager
import logging
import os

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.config.settings import validate_runtime_settings
from app.database.indexes import ensure_indexes
from app.database.mongodb import db, reports_collection, users_collection
from app.routes import auth_routes, report_routes, upload_routes
from app.utils.exception_handler import global_exception_handler

logger = logging.getLogger(__name__)

API_CSP = (
    "default-src 'none'; "
    "frame-ancestors 'none'; "
    "base-uri 'none'; "
    "form-action 'none'"
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    validate_runtime_settings(require_mongo=True)
    try:
        ensure_indexes(db)
    except Exception as exc:
        logger.error("Startup index creation failed: %s", exc.__class__.__name__)
    yield


# =========================
# FASTAPI APP
# =========================

app = FastAPI(title="TrustChain AI Backend", lifespan=lifespan)

app.add_exception_handler(Exception, global_exception_handler)

# =========================
# DEPENDENCY INJECTION
# =========================

auth_routes.users_collection = users_collection
upload_routes.reports_collection = reports_collection
report_routes.reports_collection = reports_collection

# =========================
# REGISTER ROUTES
# =========================

app.include_router(auth_routes.router)
app.include_router(upload_routes.router)
app.include_router(report_routes.router)

# =========================
# CORS & SECURITY HEADERS
# =========================

default_origins = (
    "https://trusttchain.netlify.app,"
    "http://localhost:5173,"
    "http://127.0.0.1:5173"
)
allowed_origins = [
    origin.strip().rstrip("/")
    for origin in os.getenv("CORS_ORIGINS", default_origins).split(",")
    if origin.strip() and origin.strip() != "*"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Content-Security-Policy", API_CSP)
    if request.url.path in ("/login", "/signup"):
        response.headers.setdefault("Cache-Control", "no-store")
    return response


# =========================
# HOME & HEALTH ROUTES
# =========================


@app.get("/")
def home():
    return {"message": "TrustChain AI Backend Running"}


@app.get("/health")
def health():
    return {
        "status": "ok",
        "collections_bound": all(
            col is not None
            for col in (
                auth_routes.users_collection,
                upload_routes.reports_collection,
                report_routes.reports_collection,
            )
        ),
    }