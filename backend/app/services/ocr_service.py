import io
import os
import pymupdf
import pytesseract
from PIL import Image


# =========================
# TESSERACT CONFIGURATION
# =========================

_default_win_tesseract = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
if os.getenv("TESSERACT_CMD"):
    pytesseract.pytesseract.tesseract_cmd = os.getenv("TESSERACT_CMD")
elif os.name == "nt" and os.path.exists(_default_win_tesseract):
    pytesseract.pytesseract.tesseract_cmd = _default_win_tesseract

OCR_TIMEOUT_SECONDS = float(os.getenv("OCR_TIMEOUT_SECONDS", "25"))


def _run_ocr(image: Image.Image) -> str:
    try:
        return pytesseract.image_to_string(image, timeout=OCR_TIMEOUT_SECONDS)
    except RuntimeError as exc:
        raise TimeoutError("OCR timed out") from exc


# =========================
# EXTRACT TEXT FROM PDF
# =========================

def extract_text_from_pdf(contents):
    extracted_text = ""
    metadata = {}
    first_page_image_bytes = None

    try:
        pdf_document = pymupdf.open(
            stream=contents,
            filetype="pdf"
        )
    except Exception as e:
        raise ValueError(f"Invalid or corrupted PDF file: {e}")

    try:
        metadata["pages"] = len(pdf_document)
        metadata["source_type"] = "pdf"

        if pdf_document.metadata:
            for key, value in pdf_document.metadata.items():
                if value:
                    metadata[key] = str(value)

        ocr_pages = 0
        text_pages = 0

        for page_number in range(len(pdf_document)):
            page = pdf_document.load_page(page_number)

            # Render first page at higher resolution for visual analysis
            if page_number == 0:
                pix_preview = page.get_pixmap(matrix=pymupdf.Matrix(2, 2))
                first_page_image_bytes = pix_preview.tobytes("png")

            # Try native selectable text first
            native_text = page.get_text("text").strip()

            if len(native_text) >= 20:
                extracted_text += native_text + "\n"
                text_pages += 1
            else:
                # Fallback to OCR for scanned pages
                pix = page.get_pixmap(matrix=pymupdf.Matrix(2, 2))
                image_bytes = pix.tobytes("png")
                with Image.open(io.BytesIO(image_bytes)) as image:
                    page_text = _run_ocr(image)
                extracted_text += page_text + "\n"
                ocr_pages += 1

        metadata["text_pages"] = text_pages
        metadata["ocr_pages"] = ocr_pages
    finally:
        pdf_document.close()

    return extracted_text, metadata, first_page_image_bytes


# =========================
# EXTRACT TEXT FROM IMAGE
# =========================

def extract_text_from_image(contents):
    metadata = {"source_type": "image"}

    try:
        image = Image.open(io.BytesIO(contents))
    except Exception as e:
        raise ValueError(f"Invalid or corrupted image file: {e}")

    try:
        metadata["format"] = image.format
        metadata["mode"] = image.mode
        metadata["size"] = image.size

        exif_data = image.getexif()
        for tag_id, value in exif_data.items():
            metadata[str(tag_id)] = str(value)

        extracted_text = _run_ocr(image)
    finally:
        image.close()

    return extracted_text, metadata