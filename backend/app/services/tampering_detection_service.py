import io
import re
import cv2
import numpy as np
from PIL import Image


EDITING_SOFTWARE_SIGNATURES = [
    "photoshop",
    "canva",
    "illustrator",
    "gimp",
    "lightroom",
    "coreldraw",
    "affinity",
    "pixlr",
    "snapseed",
    "picsart",
    "fotor",
    "paint.net",
]

_METADATA_KEYS_TO_INSPECT = {
    "producer",
    "creator",
    "creatortool",
    "software",
    "application",
    "305",
}


# =========================
# ERROR LEVEL ANALYSIS (ELA)
# =========================

def analyze_ela(image_bytes, quality=90):
    """
    Performs Error Level Analysis (ELA) by re-encoding the image as JPEG
    and measuring localized error-level variance.
    Note: ELA is a heuristic indicator, not conclusive proof of tampering.
    """
    try:
        with Image.open(io.BytesIO(image_bytes)) as original:
            image_format = str(original.format or "UNKNOWN").upper()
            rgb_img = original.convert("RGB")
    except Exception:
        return {
            "ela_applicable": False,
            "ela_mean": 0.0,
            "ela_max": 0.0,
            "ela_std": 0.0,
            "hotspot_ratio": 0.0,
            "suspicious_ela": False,
            "reason": "Invalid image for ELA",
        }

    # Re-encode at target JPEG quality
    buffer = io.BytesIO()
    rgb_img.save(buffer, format="JPEG", quality=quality)
    buffer.seek(0)

    with Image.open(buffer) as resaved:
        orig_arr = np.asarray(rgb_img, dtype=np.float32)
        resaved_arr = np.asarray(resaved.convert("RGB"), dtype=np.float32)

    diff = np.abs(orig_arr - resaved_arr)
    gray_diff = np.mean(diff, axis=2)

    ela_mean = float(np.mean(gray_diff))
    ela_max = float(np.max(gray_diff))
    ela_std = float(np.std(gray_diff))

    # Measure percentage of pixels significantly above the image's own ELA baseline
    threshold = max(ela_mean + (3.0 * ela_std), 15.0)
    hotspot_ratio = float(np.mean(gray_diff > threshold))

    # Flag only when there is both strong localized contrast and a non-trivial hotspot area
    suspicious_ela = bool(
        image_format == "JPEG"
        and ela_max >= 35.0
        and ela_std >= 5.0
        and 0.005 <= hotspot_ratio <= 0.25
    )

    if image_format != "JPEG":
        reason = f"ELA heuristic is less reliable on {image_format} images"
    elif suspicious_ela:
        reason = "Localized ELA error-level anomalies detected (requires manual review)"
    else:
        reason = "No significant ELA anomalies detected"

    return {
        "ela_applicable": bool(image_format == "JPEG"),
        "ela_mean": round(ela_mean, 2),
        "ela_max": round(ela_max, 2),
        "ela_std": round(ela_std, 2),
        "hotspot_ratio": round(hotspot_ratio, 4),
        "suspicious_ela": suspicious_ela,
        "reason": reason,
    }


# =========================
# METADATA FORENSICS
# =========================

def analyze_metadata_forensics(metadata):
    """
    Inspects selected EXIF / PDF metadata fields for editing software traces.
    Missing metadata is recorded as informational, not automatic fraud.
    """
    metadata = metadata or {}
    detected_tools = []

    inspected_values = [
        str(value)
        for key, value in metadata.items()
        if value is not None and str(key).strip().lower() in _METADATA_KEYS_TO_INSPECT
    ]
    searchable_text = "\n".join(inspected_values).lower()

    for tool in EDITING_SOFTWARE_SIGNATURES:
        pattern = r"\b" + re.escape(tool) + r"\b"
        if re.search(pattern, searchable_text, flags=re.IGNORECASE):
            detected_tools.append(tool)

    has_editing_software = bool(len(detected_tools) > 0)
    metadata_stripped = bool(len(metadata) <= 2)

    if has_editing_software:
        reason = f"Editing software metadata detected: {', '.join(detected_tools)}"
    elif metadata_stripped:
        reason = "Minimal or stripped file metadata (informational only)"
    else:
        reason = "No editing software traces found in metadata"

    return {
        "has_editing_software": has_editing_software,
        "detected_tools": detected_tools,
        "metadata_stripped": metadata_stripped,
        "reason": reason,
    }