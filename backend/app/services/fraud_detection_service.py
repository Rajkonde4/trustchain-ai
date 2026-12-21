import re


# =========================
# HELPER: FIELD PRESENCE
# =========================

def _is_missing(value):
    return not value or value in ("Not Found", "Not Extracted", "Unknown")


def _dedupe_preserve_order(items):
    seen = set()
    result = []
    for item in items:
        if item and item not in seen:
            seen.add(item)
            result.append(item)
    return result


# =========================
# FRAUD ANALYSIS ENGINE
# =========================

def analyze_document(
    extracted_text,
    metadata,
    document_category,
    pan_number,
    aadhaar_number,
    name,
    dob,
    invoice_number,
    total_amount,
    blur_score,
    quality_status,
    vision_analysis,
    tampering_analysis=None,
):
    risk_score = 0
    quality_issues = []
    reasons = []

    text = (extracted_text or "").strip()
    text_length = len(text)
    word_count = len(text.split()) if text else 0

    vision_analysis = vision_analysis or {}
    blur_info = vision_analysis.get("blur_analysis", {})
    contour_info = vision_analysis.get("contour_analysis", {})
    screenshot_info = vision_analysis.get("screenshot_analysis", {})
    brightness_info = vision_analysis.get("brightness_analysis", {})
    edge_info = vision_analysis.get("edge_analysis", {})
    text_region_info = vision_analysis.get("text_region_analysis", {})
    crop_info = vision_analysis.get("crop_analysis", {})
    compression_info = vision_analysis.get("compression_analysis", {})

    tampering_analysis = tampering_analysis or {}
    ela_info = tampering_analysis.get("ela_analysis", {})
    meta_forensics = tampering_analysis.get("metadata_forensics", {})

    # =========================
    # 1. IMAGE & OCR QUALITY (SEPARATED FROM FRAUD)
    # =========================

    if blur_info.get("is_blurry") or quality_status in ("Very Blurry", "Blurry"):
        quality_issues.append(
            blur_info.get("reason", "Image appears blurry")
        )

    if brightness_info.get("is_dark"):
        quality_issues.append(
            brightness_info.get("reason", "Image brightness too low")
        )

    if compression_info.get("heavy_compression_detected"):
        quality_issues.append(
            compression_info.get("reason", "Heavy JPEG compression artifacts detected")
        )

    if text_length < 50:
        quality_issues.append("Very low OCR text extracted")
    elif word_count < 10:
        quality_issues.append("Low readable content detected")
    elif word_count > 0 and (text_length / word_count) < 3:
        quality_issues.append("Poor OCR readability detected")

    if edge_info.get("low_edges"):
        quality_issues.append(
            edge_info.get("reason", "Very low document edge density")
        )

    if not text_region_info.get("text_regions_detected", True):
        quality_issues.append(
            text_region_info.get("reason", "Very few text regions detected")
        )

    quality_issues = _dedupe_preserve_order(quality_issues)

    # =========================
    # 2. DOCUMENT CLASSIFICATION
    # =========================

    is_unknown = document_category == "Unknown Document"
    if is_unknown:
        risk_score += 30
        reasons.append("Document type could not be identified")

    # =========================
    # 3. CATEGORY-SPECIFIC FIELD & FORMAT CHECKS
    # =========================

    normalized_pan = (pan_number or "").strip().upper()
    normalized_aadhaar = re.sub(r"\s+", " ", (aadhaar_number or "").strip())

    if document_category == "PAN Card":
        if _is_missing(normalized_pan):
            risk_score += 25
            reasons.append("PAN number missing")
        elif not re.match(r"^[A-Z]{5}[0-9]{4}[A-Z]{1}$", normalized_pan):
            risk_score += 25
            reasons.append("Invalid PAN format detected")

        if _is_missing(name):
            risk_score += 10
            reasons.append("Name could not be extracted")

        if _is_missing(dob):
            risk_score += 10
            reasons.append("Date of birth could not be extracted")

    elif document_category == "Aadhaar Card":
        if _is_missing(normalized_aadhaar):
            risk_score += 25
            reasons.append("Aadhaar number missing")
        elif not re.match(r"^\d{4}\s\d{4}\s\d{4}$", normalized_aadhaar):
            risk_score += 25
            reasons.append("Invalid Aadhaar format detected")

        if _is_missing(name):
            risk_score += 10
            reasons.append("Name could not be extracted")

    elif document_category == "Invoice":
        if _is_missing(invoice_number):
            risk_score += 15
            reasons.append("Invoice number missing")

        if _is_missing(total_amount):
            risk_score += 15
            reasons.append("Total amount missing")

    # =========================
    # 4. TAMPERING, METADATA & SUSPICIOUS CONTENT SIGNALS
    # =========================

    if meta_forensics.get("has_editing_software"):
        risk_score += 25
        reasons.append(
            meta_forensics.get("reason", "Editing software metadata detected")
        )
    elif not meta_forensics:
        suspicious_tools = ["photoshop", "canva", "illustrator"]
        metadata_string = str(metadata or "").lower()
        for tool in suspicious_tools:
            if tool in metadata_string:
                risk_score += 25
                reasons.append(f"Editing software metadata detected: {tool}")

    if ela_info.get("suspicious_ela"):
        risk_score += 15
        reasons.append(
            ela_info.get("reason", "Localized ELA error-level anomalies detected")
        )

    if not _is_missing(name):
        suspicious_names = ["TEST", "SAMPLE", "DEMO", "UNKNOWN"]
        for suspicious in suspicious_names:
            if suspicious in name.upper():
                risk_score += 20
                reasons.append("Suspicious placeholder name detected")
                break

    # =========================
    # 5. VISUAL / LAYOUT HEURISTICS
    # =========================

    if not contour_info.get("document_detected", True):
        risk_score += 15
        reasons.append(
            contour_info.get("reason", "No document boundary detected")
        )

    if screenshot_info.get("is_screenshot"):
        risk_score += 15
        reasons.append(
            screenshot_info.get("reason", "Possible mobile screenshot detected")
        )

    if crop_info.get("suspicious_crop"):
        risk_score += 10
        reasons.append(
            crop_info.get("reason", "Suspicious crop dimensions detected")
        )

    reasons = _dedupe_preserve_order(reasons)
    all_reasons = _dedupe_preserve_order(reasons + quality_issues)

    # =========================
    # 6. FINAL STATUS & RISK CLASSIFICATION
    # =========================

    severe_quality_failure = (
        len(quality_issues) >= 3 and risk_score < 40 and not is_unknown
    )

    if is_unknown and (text_length < 50 or risk_score >= 45):
        fraud_risk = "High"
        verification_status = "Unrecognized Document"
    elif risk_score >= 60:
        fraud_risk = "High"
        verification_status = "High Risk"
    elif severe_quality_failure:
        fraud_risk = "Medium"
        verification_status = "Insufficient Quality"
    elif risk_score >= 25 or len(quality_issues) >= 1:
        fraud_risk = "Medium"
        verification_status = "Needs Review"
    else:
        fraud_risk = "Low"
        verification_status = "Checks Passed"

    if not all_reasons:
        all_reasons.append(
            "Implemented format, OCR, and visual checks passed (does not prove issuer authenticity)"
        )

    quality_penalty = min(len(quality_issues) * 3, 15)
    confidence_score = max(100 - risk_score - quality_penalty, 5)

    return {
        "fraud_risk": fraud_risk,
        "verification_status": verification_status,
        "confidence_score": confidence_score,
        "risk_score": risk_score,
        "quality_issues": quality_issues,
        "reasons": all_reasons,
    }