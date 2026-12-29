from io import BytesIO
import pytest
from bson import ObjectId
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.dependencies.auth import get_current_user_email, get_download_user_email
from app.routes import report_routes, upload_routes
from app.services.masking_service import mask_aadhaar, mask_dob, mask_pan


def _build_test_app() -> FastAPI:
    app = FastAPI()
    app.include_router(upload_routes.router)
    app.include_router(report_routes.router)

    def _override_user() -> str:
        return "owner@example.com"

    app.dependency_overrides[get_current_user_email] = _override_user
    app.dependency_overrides[get_download_user_email] = _override_user
    return app


def test_masking_edge_cases():
    assert mask_pan(None) is None
    assert mask_pan("") is None
    assert mask_pan("abc") == "***"
    assert mask_pan("abcde1234f") == "******234F"

    assert mask_aadhaar(None) is None
    assert mask_aadhaar("abcd") is None
    assert mask_aadhaar("1234") == "XXXX"
    assert mask_aadhaar("1234 5678 9012") == "XXXX-XXXX-9012"

    assert mask_dob(None) is None
    assert mask_dob("1995") == "****"
    assert mask_dob("04/08/2005") == "**/**/2005"
    assert mask_dob("2005-08-04") == "**/**/2005"
    assert mask_dob("Aug2005") == "****2005"


def test_unbound_report_store_returns_503(monkeypatch):
    app = _build_test_app()
    client = TestClient(app)

    monkeypatch.setattr(report_routes, "reports_collection", None)
    res = client.get(
        f"/report/{ObjectId()}",
        headers={"Authorization": "Bearer valid-token"},
    )
    assert res.status_code == 503


def test_upload_over_max_bytes_returns_413(monkeypatch):
    app = _build_test_app()
    client = TestClient(app)

    class _FakeCollection:
        def insert_one(self, doc):
            return doc

    monkeypatch.setattr(upload_routes, "reports_collection", _FakeCollection())
    monkeypatch.setattr(upload_routes, "MAX_FILE_SIZE", 16)
    monkeypatch.setattr(upload_routes, "validate_file_type", lambda ct: True)

    payload = BytesIO(b"x" * 64)
    res = client.post(
        "/upload",
        headers={"Authorization": "Bearer valid-token"},
        files={"file": ("doc.pdf", payload, "application/pdf")},
    )
    assert res.status_code == 413


def test_non_owner_report_returns_404(monkeypatch):
    app = _build_test_app()
    client = TestClient(app)

    foreign_id = ObjectId()

    class _FakeCollection:
        def find_one(self, query, *args, **kwargs):
            if query.get("_id") == foreign_id and query.get("user_email") == "owner@example.com":
                return {"_id": foreign_id, "user_email": "owner@example.com"}
            return None

    monkeypatch.setattr(report_routes, "reports_collection", _FakeCollection())
    res = client.get(
        f"/report/{ObjectId()}",
        headers={"Authorization": "Bearer valid-token"},
    )
    assert res.status_code == 404