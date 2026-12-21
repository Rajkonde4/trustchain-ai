import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.utils.exception_handler import global_exception_handler
from app.database.mongodb import (
    users_collection,
    reports_collection,
)
from app.routes import (
    auth_routes,
    upload_routes,
    report_routes,
)

# =========================
# FASTAPI APP
# =========================

app = FastAPI(title="TrustChain AI Backend")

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
# CORS
# =========================

default_origins = "http://localhost:5173,http://127.0.0.1:5173"
allowed_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", default_origins).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =========================
# HOME ROUTE
# =========================


@app.get("/")
def home():
    return {"message": "TrustChain AI Backend Running"}