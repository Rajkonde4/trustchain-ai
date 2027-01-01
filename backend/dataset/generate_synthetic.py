import csv
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter
import pymupdf

DATASET_DIR = Path(__file__).resolve().parent
SAMPLES_DIR = DATASET_DIR / "samples"
MANIFEST_PATH = DATASET_DIR / "manifest.csv"

SEED = 20270101


def _draw_card_image(
    path: Path,
    lines: list[str],
    size: tuple[int, int] = (900, 560),
    bg_color: tuple[int, int, int] = (248, 249, 252),
    blur_radius: float = 0.0,
    jpeg_quality: int | None = None,
    patch_box: tuple[int, int, int, int] | None = None,
) -> None:
    img = Image.new("RGB", size, bg_color)
    draw = ImageDraw.Draw(img)
    draw.rectangle([20, 20, size[0] - 20, size[1] - 20], outline=(35, 55, 85), width=3)
    y = 65
    for line in lines:
        draw.text((60, y), line, fill=(20, 25, 35))
        y += 58
    if patch_box is not None:
        x0, y0, x1, y1 = patch_box
        draw.rectangle([x0, y0, x1, y1], fill=(210, 45, 45))
    if blur_radius > 0:
        img = img.filter(ImageFilter.GaussianBlur(radius=blur_radius))
    if jpeg_quality is not None:
        img.save(path, format="JPEG", quality=jpeg_quality)
    else:
        img.save(path, format="PNG")


def _wrap_image_in_pdf(image_path: Path, pdf_path: Path) -> None:
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)
    page.insert_image(page.rect, filename=str(image_path))
    doc.save(str(pdf_path))
    doc.close()


def _write_invoice_pdf(
    path: Path,
    inv_no: str,
    subtotal: int,
    tax: int,
    total: int,
    producer: str = "TrustChain Synthetic Generator",
    creator: str = "pytest-fixture",
) -> None:
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)
    text = (
        f"TAX INVOICE\n"
        f"Invoice No: {inv_no}\n"
        f"Vendor: Fictional Supplies Pvt Ltd\n"
        f"Subtotal: {subtotal}.00\n"
        f"GST: {tax}.00\n"
        f"Total Amount: {total}.00\n"
    )
    page.insert_text((72, 100), text, fontsize=14)
    doc.set_metadata({"producer": producer, "creator": creator, "title": inv_no})
    doc.save(str(path))
    doc.close()


def generate_dataset(count: int = 32) -> list[dict[str, str]]:
    rng = random.Random(SEED)
    SAMPLES_DIR.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, str]] = []

    pan_holders = [
        ("AARAV SHARMA", "ABCPE1234F"),
        ("PRIYA DESHMUKH", "BCKPE4321G"),
        ("ROHAN KULKARNI", "CDLPE7890H"),
        ("NEHA JOSHI", "DEMPE2468J"),
    ]
    aadhaar_holders = [
        ("VIKRAM PATIL", "XXXX-XXXX-9012"),
        ("ANANYA GOKHALE", "XXXX-XXXX-3456"),
        ("SIDDHARTH NAIK", "XXXX-XXXX-7891"),
        ("MEERA CHAVAN", "XXXX-XXXX-2233"),
    ]

    for i in range(count):
        idx = i + 1
        bucket = i % 6
        if bucket == 0:
            holder, pan = pan_holders[i % len(pan_holders)]
            filename = f"syn_pan_clean_{idx:02d}.png"
            _draw_card_image(
                SAMPLES_DIR / filename,
                ["INCOME TAX DEPARTMENT", f"Name: {holder}", f"PAN: {pan}", "DOB: 12/04/1995"],
            )
            rows.append({
                "filename": filename,
                "expected_status": "No issues found by the implemented checks",
                "document_type": "PAN Card",
                "edit_applied": "none",
            })
        elif bucket == 1:
            holder, pan = pan_holders[i % len(pan_holders)]
            filename = f"syn_pan_patched_{idx:02d}.png"
            _draw_card_image(
                SAMPLES_DIR / filename,
                ["INCOME TAX DEPARTMENT", f"Name: {holder}", f"PAN: {pan}", "DOB: 12/04/1995"],
                patch_box=(520, 140, 820, 230),
            )
            rows.append({
                "filename": filename,
                "expected_status": "Suspicious indicators found",
                "document_type": "PAN Card",
                "edit_applied": "pasted_patch",
            })
        elif bucket == 2:
            holder, masked_uid = aadhaar_holders[i % len(aadhaar_holders)]
            filename = f"syn_aadhaar_blur_{idx:02d}.jpg"
            _draw_card_image(
                SAMPLES_DIR / filename,
                ["UNIQUE IDENTIFICATION", f"Name: {holder}", f"VID: {masked_uid}", "YOB: 1992"],
                bg_color=(140, 145, 150),
                blur_radius=3.5,
                jpeg_quality=35,
            )
            rows.append({
                "filename": filename,
                "expected_status": "Image quality too low to assess",
                "document_type": "Aadhaar Card",
                "edit_applied": "blur_and_compression",
            })
        elif bucket == 3:
            subtotal = rng.choice([5000, 12000, 24500, 8000])
            tax = int(subtotal * 0.18)
            total = subtotal + tax
            filename = f"syn_invoice_clean_{idx:02d}.pdf"
            _write_invoice_pdf(SAMPLES_DIR / filename, f"SYN-{1000 + idx}", subtotal, tax, total)
            rows.append({
                "filename": filename,
                "expected_status": "No issues found by the implemented checks",
                "document_type": "Invoice",
                "edit_applied": "none",
            })
        elif bucket == 4:
            subtotal = 5900
            tax = 1062
            altered_total = 95900
            filename = f"syn_invoice_altered_{idx:02d}.pdf"
            _write_invoice_pdf(
                SAMPLES_DIR / filename,
                f"SYN-{2000 + idx}",
                subtotal,
                tax,
                altered_total,
                producer="Adobe Photoshop 25",
                creator="Canva",
            )
            rows.append({
                "filename": filename,
                "expected_status": "Validation failures found",
                "document_type": "Invoice",
                "edit_applied": "changed_amount_and_editor_metadata",
            })
        else:
            holder, pan = pan_holders[i % len(pan_holders)]
            png_name = f"syn_pan_scan_src_{idx:02d}.png"
            pdf_name = f"syn_pan_scan_pdf_{idx:02d}.pdf"
            png_path = SAMPLES_DIR / png_name
            _draw_card_image(
                png_path,
                ["INCOME TAX DEPARTMENT", f"Name: {holder}", f"PAN: {pan}"],
                jpeg_quality=None,
            )
            _wrap_image_in_pdf(png_path, SAMPLES_DIR / pdf_name)
            png_path.unlink(missing_ok=True)
            rows.append({
                "filename": pdf_name,
                "expected_status": "Suspicious indicators found",
                "document_type": "PAN Card",
                "edit_applied": "image_only_pdf_wrap",
            })

    with MANIFEST_PATH.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["filename", "expected_status", "document_type", "edit_applied"],
        )
        writer.writeheader()
        writer.writerows(rows)

    return rows


if __name__ == "__main__":
    created = generate_dataset(32)
    print(f"Generated {len(created)} synthetic samples in {SAMPLES_DIR}")