import asyncio
import io
import sys
import types

import pytest
from fastapi import HTTPException
from PIL import Image

from app.routes import upload_routes


class _DummyUploadFile:
    def __init__(self, chunks: list[bytes], filename: str = "doc.png"):
        self._chunks = list(chunks)
        self.filename = filename

    async def read(self, size: int = -1) -> bytes:
        if not self._chunks:
            return b""
        chunk = self._chunks.pop(0)
        if size > 0 and len(chunk) > size:
            remainder = chunk[size:]
            self._chunks.insert(0, remainder)
            return chunk[:size]
        return chunk


def test_read_upload_with_cap_raises_413_on_oversized_stream():
    upload = _DummyUploadFile([b"a" * 600, b"b" * 600], filename="huge.bin")

    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(upload_routes._read_upload_with_cap(upload, max_bytes=1024))

    assert exc_info.value.status_code == 413
    assert exc_info.value.detail == "File Too Large"


def test_read_upload_with_cap_returns_bytes_within_limit():
    payload = b"hello-trustchain"
    upload = _DummyUploadFile([payload[:5], payload[5:]], filename="ok.png")

    result = asyncio.run(upload_routes._read_upload_with_cap(upload, max_bytes=1024))
    assert result == payload


def test_validate_image_budget_rejects_oversized_dimensions(monkeypatch):
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), color="white").save(buf, format="PNG")
    png_bytes = buf.getvalue()

    monkeypatch.setattr(upload_routes, "MAX_IMAGE_PIXELS", 1000)

    with pytest.raises(ValueError, match="Invalid or oversized image"):
        upload_routes._validate_image_budget(png_bytes)


def test_validate_image_budget_does_not_mutate_pil_max_pixels(monkeypatch):
    buf = io.BytesIO()
    Image.new("RGB", (16, 16), color="blue").save(buf, format="PNG")
    png_bytes = buf.getvalue()

    sentinel_limit = 12_345_678
    monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", sentinel_limit)
    monkeypatch.setattr(upload_routes, "MAX_IMAGE_PIXELS", 5000)

    upload_routes._validate_image_budget(png_bytes)

    assert Image.MAX_IMAGE_PIXELS == sentinel_limit


def test_validate_pdf_page_count_rejects_excess_pages(monkeypatch):
    class _FakeDoc:
        page_count = 12

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    fake_fitz = types.SimpleNamespace(open=lambda stream, filetype: _FakeDoc())
    monkeypatch.setitem(sys.modules, "fitz", fake_fitz)
    monkeypatch.setattr(upload_routes, "MAX_PDF_PAGES", 10)

    with pytest.raises(ValueError, match="PDF exceeds maximum page count"):
        upload_routes._validate_pdf_page_count(b"%PDF-1.4 fake")


def test_validate_pdf_page_count_allows_within_limit(monkeypatch):
    class _FakeDoc:
        page_count = 3

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    fake_fitz = types.SimpleNamespace(open=lambda stream, filetype: _FakeDoc())
    monkeypatch.setitem(sys.modules, "fitz", fake_fitz)
    monkeypatch.setattr(upload_routes, "MAX_PDF_PAGES", 10)

    upload_routes._validate_pdf_page_count(b"%PDF-1.4 fake")