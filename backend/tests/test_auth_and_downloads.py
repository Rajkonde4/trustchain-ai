import time
from fastapi.testclient import TestClient

from app.dependencies.auth import get_download_user_email
from app.routes import report_routes
from app.utils.auth_utils import create_access_token, verify_token
from main import app


def test_expired_token_rejected():
    token = create_access_token({"email": "user@example.com"}, expires_minutes=-1)
    assert verify_token(token) is None

    client = TestClient(app)
    res = client.get("/reports", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 401


def test_download_rejects_query_token():
    token = create_access_token({"email": "user@example.com"}, expires_minutes=15)
    client = TestClient(app)
    res = client.get(f"/download-report/000000000000000000000000?token={token}")
    assert res.status_code == 401


def test_valid_token_has_exp_and_iat():
    token = create_access_token({"email": "user@example.com"}, expires_minutes=15)
    payload = verify_token(token)
    assert payload is not None
    assert payload["exp"] > int(time.time())
    assert payload["iat"] <= int(time.time())