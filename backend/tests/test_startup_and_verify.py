import pytest
from bson import ObjectId
from fastapi.testclient import TestClient

from app.config import settings
from app.routes import report_routes
from main import app


class _TokenOnlyCollection:
    def __init__(self, docs):
        self.docs = docs

    def find_one(self, query, projection=None):
        if set(query.keys()) != {"verification_token"}:
            return None
        for doc in self.docs:
            if doc.get("verification_token") == query["verification_token"]:
                return dict(doc)
        return None


def test_validate_runtime_settings_rejects_missing_or_weak_keys(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "short")
    monkeypatch.setenv("PII_HASH_KEY", "short")
    monkeypatch.setenv("MONGO_URI", "mongodb://localhost:27017/db")
    with pytest.raises(RuntimeError):
        settings.validate_runtime_settings(require_mongo=True)


def test_validate_runtime_settings_rejects_matching_keys(monkeypatch):
    same = "same-secret-key-value-0123456789abcdef"
    monkeypatch.setenv("SECRET_KEY", same)
    monkeypatch.setenv("PII_HASH_KEY", same)
    monkeypatch.setenv("MONGO_URI", "mongodb://localhost:27017/db")
    with pytest.raises(RuntimeError):
        settings.validate_runtime_settings(require_mongo=True)


def test_validate_runtime_settings_accepts_distinct_strong_keys(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "auth-secret-key-value-0123456789abcdef")
    monkeypatch.setenv("PII_HASH_KEY", "pii-hash-key-value-0123456789abcdef")
    monkeypatch.setenv("MONGO_URI", "mongodb://localhost:27017/db")
    settings.validate_runtime_settings(require_mongo=True)


def test_verify_rejects_raw_object_id_and_accepts_token(monkeypatch):
    oid = ObjectId()
    doc = {
        "_id": oid,
        "verification_token": "tok_valid_123",
        "verification_status": "Checks Passed",
        "document_category": "Invoice",
        "fraud_risk": "Low",
        "document_hash": "hash_abc",
    }
    monkeypatch.setattr(report_routes, "reports_collection", _TokenOnlyCollection([doc]))

    client = TestClient(app)
    raw_res = client.get(f"/verify/{oid}")
    assert raw_res.status_code == 404

    ok_res = client.get("/verify/tok_valid_123")
    assert ok_res.status_code == 200
    assert ok_res.json()["document_hash"] == "hash_abc"