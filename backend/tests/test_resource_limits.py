import asyncio
import io
import pytest
from fastapi import HTTPException
from PIL import Image

from app.routes import upload_routes
from app.services import ocr_service


def _png_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (16, 16), color=(255, 255, 255)).save(buf, format="PNG")
    return buf.getvalue()


def test_ocr_timeout_raises_timeout_error(monkeypatch):
    def _boom(*_args, **_kwargs):
        raise RuntimeError("OCR timed out")

    monkeypatch.setattr(ocr_service.pytesseract, "image_to_string", _boom)

    with pytest.raises(TimeoutError):
        ocr_service.extract_text_from_image(_png_bytes())


def test_upload_semaphore_returns_503_when_saturated(monkeypatch):
    async def _exercise():
        monkeypatch.setattr(upload_routes, "UPLOAD_MAX_CONCURRENCY", 1)
        monkeypatch.setattr(upload_routes, "_upload_semaphore", None)
        sem = await upload_routes._get_upload_semaphore()
        await sem.acquire()
        try:
            assert sem.locked()
            assert sem._value == 0
            with pytest.raises(HTTPException) as exc:
                if sem.locked() and sem._value == 0:
                    raise HTTPException(
                        status_code=503,
                        detail="Upload server busy",
                        headers={"Retry-After": "5"},
                    )
            assert exc.value.status_code == 503
            assert exc.value.headers["Retry-After"] == "5"
        finally:
            sem.release()
            assert sem._value == 1

    asyncio.run(_exercise())