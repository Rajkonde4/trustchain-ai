import io
import cv2
import numpy as np
from PIL import Image


# =========================
# BLUR DETECTION
# =========================

def detect_blur(image_bytes):
    np_array = np.frombuffer(image_bytes, np.uint8)
    image = cv2.imdecode(np_array, cv2.IMREAD_COLOR)

    if image is None:
        return {
            "blur_score": 0.0,
            "is_blurry": True,
            "reason": "Image could not be processed",
        }

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    is_blurry = bool(blur_score < 100)

    reason = (
        "Image appears blurry"
        if is_blurry
        else "Image quality acceptable"
    )

    return {
        "blur_score": round(blur_score, 2),
        "is_blurry": is_blurry,
        "reason": reason,
    }


# =========================
# DOCUMENT CONTOUR DETECTION
# =========================

def detect_document_contour(image_bytes):
    np_array = np.frombuffer(image_bytes, np.uint8)
    image = cv2.imdecode(np_array, cv2.IMREAD_COLOR)

    if image is None:
        return {
            "document_detected": False,
            "reason": "Invalid image",
        }

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    edged = cv2.Canny(blurred, 75, 200)

    contours, _ = cv2.findContours(
        edged.copy(),
        cv2.RETR_LIST,
        cv2.CHAIN_APPROX_SIMPLE,
    )

    contours = sorted(
        contours,
        key=cv2.contourArea,
        reverse=True,
    )[:5]

    for contour in contours:
        perimeter = cv2.arcLength(contour, True)
        approx = cv2.approxPolyDP(contour, 0.02 * perimeter, True)

        if len(approx) == 4:
            return {
                "document_detected": True,
                "reason": "Document boundary detected",
            }

    return {
        "document_detected": False,
        "reason": "No document boundary detected",
    }


# =========================
# SCREENSHOT DETECTION
# =========================

def detect_screenshot(image_bytes):
    np_array = np.frombuffer(image_bytes, np.uint8)
    image = cv2.imdecode(np_array, cv2.IMREAD_COLOR)

    if image is None:
        return {
            "is_screenshot": False,
            "reason": "Invalid image",
        }

    height, width = image.shape[:2]
    mobile_ratios = [19.5 / 9, 20 / 9, 16 / 9]
    aspect_ratio = max(width, height) / min(width, height)

    for ratio in mobile_ratios:
        if abs(aspect_ratio - ratio) < 0.15:
            return {
                "is_screenshot": True,
                "reason": "Possible mobile screenshot detected",
            }

    return {
        "is_screenshot": False,
        "reason": "No screenshot patterns detected",
    }


# =========================
# BRIGHTNESS ANALYSIS
# =========================

def analyze_brightness(image_bytes):
    np_array = np.frombuffer(image_bytes, np.uint8)
    image = cv2.imdecode(np_array, cv2.IMREAD_COLOR)

    if image is None:
        return {
            "brightness_score": 0.0,
            "is_dark": True,
            "reason": "Invalid image",
        }

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    brightness_score = float(gray.mean())
    is_dark = bool(brightness_score < 60)

    reason = (
        "Image brightness too low"
        if is_dark
        else "Brightness acceptable"
    )

    return {
        "brightness_score": round(brightness_score, 2),
        "is_dark": is_dark,
        "reason": reason,
    }


# =========================
# EDGE DENSITY ANALYSIS
# =========================

def analyze_edge_density(image_bytes):
    np_array = np.frombuffer(image_bytes, np.uint8)
    image = cv2.imdecode(np_array, cv2.IMREAD_COLOR)

    if image is None:
        return {
            "edge_score": 0.0,
            "low_edges": True,
            "reason": "Invalid image",
        }

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 100, 200)
    edge_score = float(np.mean(edges))
    low_edges = bool(edge_score < 8)

    reason = (
        "Very low document edge density"
        if low_edges
        else "Document edge density acceptable"
    )

    return {
        "edge_score": round(edge_score, 2),
        "low_edges": low_edges,
        "reason": reason,
    }


# =========================
# TEXT REGION ANALYSIS
# =========================

def detect_text_regions(image_bytes):
    np_array = np.frombuffer(image_bytes, np.uint8)
    image = cv2.imdecode(np_array, cv2.IMREAD_COLOR)

    if image is None:
        return {
            "text_regions_detected": False,
            "region_count": 0,
            "reason": "Invalid image",
        }

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    thresh = cv2.adaptiveThreshold(
        gray,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY_INV,
        11,
        2,
    )

    contours, _ = cv2.findContours(
        thresh,
        cv2.RETR_EXTERNAL,
        cv2.CHAIN_APPROX_SIMPLE,
    )

    text_like_regions = 0
    for contour in contours:
        x, y, w, h = cv2.boundingRect(contour)
        if w > 20 and h > 8 and w > h:
            text_like_regions += 1

    detected = bool(text_like_regions > 15)
    reason = (
        "Structured text regions detected"
        if detected
        else "Very few text regions detected"
    )

    return {
        "text_regions_detected": detected,
        "region_count": int(text_like_regions),
        "reason": reason,
    }


# =========================
# SUSPICIOUS CROP DETECTION
# =========================

def detect_suspicious_crop(image_bytes):
    np_array = np.frombuffer(image_bytes, np.uint8)
    image = cv2.imdecode(np_array, cv2.IMREAD_COLOR)

    if image is None:
        return {
            "suspicious_crop": True,
            "reason": "Invalid image",
        }

    height, width = image.shape[:2]
    aspect_ratio = float(width / height)

    suspicious = bool(
        aspect_ratio > 3
        or aspect_ratio < 0.3
        or width < 250
        or height < 250
    )

    reason = (
        "Suspicious crop dimensions detected"
        if suspicious
        else "Crop dimensions acceptable"
    )

    return {
        "suspicious_crop": suspicious,
        "reason": reason,
    }


# =========================
# COMPRESSION ARTIFACT ANALYSIS
# =========================

def analyze_compression_artifacts(image_bytes):
    np_array = np.frombuffer(image_bytes, np.uint8)
    image = cv2.imdecode(np_array, cv2.IMREAD_COLOR)

    if image is None:
        return {
            "image_format": "UNKNOWN",
            "blockiness_ratio": 0.0,
            "quantization_mean": None,
            "heavy_compression_detected": False,
            "reason": "Invalid image",
        }

    image_format = "UNKNOWN"
    quantization_mean = None

    try:
        with Image.open(io.BytesIO(image_bytes)) as pil_img:
            image_format = str(pil_img.format or "UNKNOWN").upper()
            qtables = getattr(pil_img, "quantization", None)
            if qtables and 0 in qtables:
                quantization_mean = round(float(np.mean(qtables[0])), 2)
    except Exception:
        pass

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY).astype(np.float64)
    height, width = gray.shape

    blockiness_ratio = 1.0
    if height >= 16 and width >= 16:
        # Horizontal differences across columns
        h_diff = np.abs(gray[:, 1:] - gray[:, :-1])
        h_boundary_cols = np.arange(7, width - 1, 8)
        h_mask = np.zeros(width - 1, dtype=bool)
        h_mask[h_boundary_cols] = True

        h_boundary_mean = float(np.mean(h_diff[:, h_mask]))
        h_interior_mean = float(np.mean(h_diff[:, ~h_mask]))

        # Vertical differences across rows
        v_diff = np.abs(gray[1:, :] - gray[:-1, :])
        v_boundary_rows = np.arange(7, height - 1, 8)
        v_mask = np.zeros(height - 1, dtype=bool)
        v_mask[v_boundary_rows] = True

        v_boundary_mean = float(np.mean(v_diff[v_mask, :]))
        v_interior_mean = float(np.mean(v_diff[~v_mask, :]))

        boundary_avg = (h_boundary_mean + v_boundary_mean) / 2.0
        interior_avg = (h_interior_mean + v_interior_mean) / 2.0

        if interior_avg > 1e-6:
            blockiness_ratio = round(float(boundary_avg / interior_avg), 3)

    high_blockiness = bool(blockiness_ratio > 1.25)
    high_quantization = bool(
        quantization_mean is not None and quantization_mean > 40.0
    )
    heavy_compression = bool(high_blockiness or high_quantization)

    if high_blockiness and high_quantization:
        reason = "Strong JPEG compression and 8x8 blocking artifacts detected"
    elif high_blockiness:
        reason = "Noticeable 8x8 block boundary artifacts detected"
    elif high_quantization:
        reason = "Heavy JPEG quantization compression detected"
    else:
        reason = "No significant compression artifacts detected"

    return {
        "image_format": image_format,
        "blockiness_ratio": float(blockiness_ratio),
        "quantization_mean": quantization_mean,
        "heavy_compression_detected": heavy_compression,
        "reason": reason,
    }