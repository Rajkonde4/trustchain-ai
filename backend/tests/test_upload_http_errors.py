from fastapi.testclient import TestClient

from app.dependencies.auth import get_current_user_email
from app.routes import upload_routes
from main import app


class _FakeCollection:
    def insert_one(self, _doc):
        return None


def test_upload_rejection_status_codes(monkeypatch):
    monkeypatch.setattr(upload_routes, "reports_collection", _FakeCollection())
    app.dependency_overrides[get_current_user_email] = lambda: "tester@example.com"
    try:
        client = TestClient(app)

        res_type = client.post(
            "/upload",
            files={"file": ("doc.txt", b"hello", "text/plain")},
        )
        assert res_type.status_code == 415

        res_empty = client.post(
            "/upload",
            files={"file": ("empty.png", b"", "image/png")},
        )
        assert res_empty.status_code == 400

        res_sig = client.post(
            "/upload",
            files={"file": ("fake.png", b"not-a-png", "image/png")},
        )
        assert res_sig.status_code == 400
    finally:
        app.dependency_overrides.clear()