from bson import ObjectId
from fastapi.testclient import TestClient

from app.dependencies.auth import get_current_user_email
from app.routes import report_routes
from main import app


class _FakeCursor(list):
    def __init__(self, items):
        super().__init__(items)


class _FakeCollection:
    def __init__(self, docs):
        self.docs = docs

    def find_one(self, query, projection=None):
        for doc in self.docs:
            if "_id" in query and doc["_id"] != query["_id"]:
                continue
            if "verification_token" in query and doc.get("verification_token") != query["verification_token"]:
                continue
            if "user_email" in query and doc.get("user_email") != query["user_email"]:
                continue
            return dict(doc)
        return None

    def find(self, query, projection=None):
        out = []
        for doc in self.docs:
            if "user_email" in query and doc.get("user_email") != query["user_email"]:
                continue
            item = dict(doc)
            if projection:
                for key, val in projection.items():
                    if val == 0 and key != "_id":
                        item.pop(key, None)
            out.append(item)
        return _FakeCursor(out)


def test_report_and_verify_contracts_mask_sensitive_fields():
    oid = ObjectId()
    doc = {
        "_id": oid,
        "user_email": "owner@example.com",
        "filename": "pan_sample.png",
        "verification_status": "Needs Review",
        "document_category": "PAN Card",
        "fraud_risk": "Medium",
        "confidence_score": 80,
        "document_hash": "abc123hash",
        "verification_token": "tok_secret_share_123",
        "pdf_report": "/app/reports/report_secret.pdf",
        "extracted_text": "RAW OCR TEXT WITH PAN ABCDE1234F",
        "name": "RAJ KONDE",
        "pan_number": "ABCDE1234F",
        "aadhaar_number": "123456789012",
        "dob": "04/08/2005",
    }

    prev_collection = report_routes.reports_collection
    report_routes.reports_collection = _FakeCollection([doc])
    app.dependency_overrides[get_current_user_email] = lambda: "owner@example.com"

    try:
        client = TestClient(app)

        detail = client.get(f"/report/{oid}")
        assert detail.status_code == 200
        detail_json = detail.json()
        assert "extracted_text" not in detail_json
        assert "pdf_report" not in detail_json
        assert detail_json["has_extracted_text"] is True
        assert detail_json["extracted_fields"]["pan_number"] != "ABCDE1234F"
        assert detail_json["extracted_fields"]["aadhaar_number"] != "123456789012"

        listing = client.get("/reports")
        assert listing.status_code == 200
        for row in listing.json():
            assert "extracted_text" not in row
            assert "pdf_report" not in row

        verify = client.get("/verify/tok_secret_share_123")
        assert verify.status_code == 200
        verify_json = verify.json()
        assert set(verify_json.keys()) == {
            "verification_status",
            "document_category",
            "fraud_risk",
            "document_hash",
        }
    finally:
        report_routes.reports_collection = prev_collection
        app.dependency_overrides.pop(get_current_user_email, None)


def test_report_returns_stored_fraud_reasons():
    report_id = ObjectId()
    stored_reasons = ["Document type could not be identified"]
    doc = {
        "_id": report_id,
        "user_email": "user@example.com",
        "filename": "doc.pdf",
        "fraud_reasons": stored_reasons,
        "quality_issues": [],
        "extracted_text": "",
    }

    prev_collection = report_routes.reports_collection
    report_routes.reports_collection = _FakeCollection([doc])
    app.dependency_overrides[get_current_user_email] = lambda: "user@example.com"

    try:
        client = TestClient(app)
        res = client.get(
            f"/report/{report_id}",
            headers={"Authorization": "Bearer test-token"},
        )
        assert res.status_code == 200
        assert res.json()["reasons"] == stored_reasons
    finally:
        report_routes.reports_collection = prev_collection
        app.dependency_overrides.pop(get_current_user_email, None)


def test_verify_unknown_token_returns_404():
    prev_collection = report_routes.reports_collection
    report_routes.reports_collection = _FakeCollection([])

    try:
        client = TestClient(app)
        res = client.get("/verify/nonexistent-token-123")
        assert res.status_code == 404
    finally:
        report_routes.reports_collection = prev_collection