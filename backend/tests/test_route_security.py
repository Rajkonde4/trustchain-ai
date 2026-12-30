from fastapi import FastAPI
from fastapi.testclient import TestClient
from bson import ObjectId
import pytest

from app.routes import upload_routes, report_routes
from app.utils import auth_utils
from app.utils.file_signatures import detect_file_signature


class FakeCollection:
    def __init__(self, docs=None):
        self.docs = list(docs or [])

    def find_one(self, query):
        for doc in self.docs:
            match = True
            for k, v in query.items():
                if doc.get(k) != v:
                    match = False
                    break
            if match:
                return dict(doc)
        return None

    def find(self, query, projection=None):
        results = []
        for doc in self.docs:
            if all(doc.get(k) == v for k, v in query.items()):
                item = dict(doc)
                if projection:
                    for field, val in projection.items():
                        if val == 0:
                            item.pop(field, None)
                results.append(item)
        return results

    def insert_one(self, doc):
        self.docs.append(dict(doc))


@pytest.fixture
def client(monkeypatch, tmp_path):
    owner_id = ObjectId()
    pdf_path = tmp_path / f"report_{owner_id}.pdf"
    pdf_path.write_bytes(b"%PDF-1.4\n%fake\n")

    fake_reports = FakeCollection([
        {
            "_id": owner_id,
            "user_email": "owner@example.com",
            "filename": "pan.pdf",
            "document_category": "PAN Card",
            "verification_status": "Needs Review",
            "fraud_risk": "Medium",
            "confidence_score": 70,
            "document_hash": "abc123",
            "verification_token": "tok_owner_verify_123",
            "pdf_report": str(pdf_path),
            "extracted_text": "SECRET OCR TEXT",
        }
    ])

    monkeypatch.setattr(report_routes, "reports_collection", fake_reports)
    monkeypatch.setattr(report_routes, "REPORTS_DIR", str(tmp_path))
    monkeypatch.setattr(upload_routes, "reports_collection", fake_reports)

    monkeypatch.setattr(
        auth_utils,
        "verify_token",
        lambda token: {"email": "owner@example.com"} if token == "owner-token"
        else ({"email": "other@example.com"} if token == "other-token" else None),
    )
    monkeypatch.setattr(
        "app.dependencies.auth.verify_token",
        lambda token: {"email": "owner@example.com"} if token == "owner-token"
        else ({"email": "other@example.com"} if token == "other-token" else None),
    )

    app = FastAPI()
    app.include_router(upload_routes.router)
    app.include_router(report_routes.router)
    return TestClient(app), str(owner_id), tmp_path


def test_missing_and_invalid_tokens_return_401(client):
    tc, report_id, _ = client
    assert tc.get("/reports").status_code == 401
    assert tc.get(f"/report/{report_id}", headers={"Authorization": "Bearer bad"}).status_code == 401
    assert tc.get(f"/download-report/{report_id}").status_code == 401


def test_report_ownership_enforced(client):
    tc, report_id, _ = client
    res = tc.get(f"/report/{report_id}", headers={"Authorization": "Bearer other-token"})
    assert res.status_code == 404

    res_owner = tc.get(f"/report/{report_id}", headers={"Authorization": "Bearer owner-token"})
    assert res_owner.status_code == 200
    assert res_owner.json()["filename"] == "pan.pdf"


def test_public_verify_does_not_leak_extracted_text(client):
    tc, report_id, _ = client

    raw_res = tc.get(f"/verify/{report_id}")
    assert raw_res.status_code == 404

    res = tc.get("/verify/tok_owner_verify_123")
    assert res.status_code == 200
    body = res.json()
    assert body["document_hash"] == "abc123"
    assert "extracted_text" not in body


def test_magic_byte_signature_detection():
    assert detect_file_signature(b"%PDF-1.7 test") == "application/pdf"
    assert detect_file_signature(b"\x89PNG\r\n\x1a\nrest") == "image/png"
    assert detect_file_signature(b"\xff\xd8\xff\xe0rest") == "image/jpeg"
    assert detect_file_signature(b"not a real pdf") is None


def test_path_traversal_blocked_on_download(client):
    tc, report_id, tmp_path = client
    outside = tmp_path.parent / "outside.pdf"
    outside.write_bytes(b"%PDF-1.4\noutside")
    report_routes.reports_collection.docs[0]["pdf_report"] = str(outside)

    res = tc.get(
        f"/download-report/{report_id}",
        headers={"Authorization": "Bearer owner-token"},
    )
    assert res.status_code == 403