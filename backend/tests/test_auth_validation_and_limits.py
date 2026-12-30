import pytest
from pydantic import ValidationError
from pymongo.errors import DuplicateKeyError

from app.database.indexes import ensure_indexes
from app.models.auth_models import SignupRequest
from app.utils.rate_limit import check_rate_limit, reset_rate_limits


def test_signup_validation_rejects_invalid_inputs_and_accepts_valid():
    with pytest.raises(ValidationError):
        SignupRequest(name="Raj", email="notanemail", password="password123")

    with pytest.raises(ValidationError):
        SignupRequest(name="Raj", email="raj@example.com", password="1")

    req = SignupRequest(name="  Raj Konde  ", email="RAJ@example.com", password="password9")
    assert req.name == "Raj Konde"
    assert req.email == "raj@example.com"


def test_rate_limit_returns_429_with_retry_after():
    reset_rate_limits()
    try:
        for _ in range(5):
            check_rate_limit("login:127.0.0.1|user@example.com", limit=5, window_seconds=900)

        with pytest.raises(Exception) as exc_info:
            check_rate_limit("login:127.0.0.1|user@example.com", limit=5, window_seconds=900)

        exc = exc_info.value
        assert getattr(exc, "status_code", None) == 429
        assert "Retry-After" in getattr(exc, "headers", {})
    finally:
        reset_rate_limits()


class _FakeCollection:
    def __init__(self):
        self.indexes = []
        self._emails = set()

    def create_index(self, keys, **kwargs):
        self.indexes.append((keys, kwargs))
        if kwargs.get("unique") and keys == [("email", 1)]:
            self._unique_email = True

    def insert_one(self, doc):
        email = doc.get("email")
        if getattr(self, "_unique_email", False) and email in self._emails:
            raise DuplicateKeyError("duplicate email")
        self._emails.add(email)


class _FakeDB:
    def __init__(self):
        self.cols = {"users": _FakeCollection(), "reports": _FakeCollection()}

    def __getitem__(self, name):
        return self.cols[name]


def test_ensure_indexes_and_duplicate_email_guard():
    db = _FakeDB()
    ensure_indexes(db)

    assert len(db["users"].indexes) == 1
    assert len(db["reports"].indexes) == 2

    db["users"].insert_one({"email": "dup@example.com"})
    with pytest.raises(DuplicateKeyError):
        db["users"].insert_one({"email": "dup@example.com"})