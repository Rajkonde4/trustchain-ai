import re


# =========================
# DOCUMENT CLASSIFIER
# =========================

def classify_document(text):
    if not text or not text.strip():
        return "Unknown Document"

    upper_text = text.upper()

    # Prevent TrustChain's own generated reports from being misclassified
    if "TRUSTCHAIN" in upper_text and "VERIFICATION REPORT" in upper_text:
        return "Unknown Document"

    scores = {
        "PAN Card": 0,
        "Aadhaar Card": 0,
        "Passport": 0,
        "Invoice": 0,
        "Resume": 0,
        "Driving License": 0,
    }

    # =========================
    # PAN CARD
    # =========================
    if "INCOME TAX DEPARTMENT" in upper_text:
        scores["PAN Card"] += 2
    if "PERMANENT ACCOUNT NUMBER" in upper_text:
        scores["PAN Card"] += 2
    if "GOVT. OF INDIA" in upper_text or "GOVERNMENT OF INDIA" in upper_text:
        scores["PAN Card"] += 1
    if re.search(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b", upper_text):
        scores["PAN Card"] += 2

    # =========================
    # AADHAAR CARD
    # =========================
    if "UNIQUE IDENTIFICATION AUTHORITY OF INDIA" in upper_text:
        scores["Aadhaar Card"] += 3
    if "UIDAI" in upper_text:
        scores["Aadhaar Card"] += 2
    if "AADHAAR" in upper_text or "AADHAR" in upper_text:
        scores["Aadhaar Card"] += 1
    if "GOVERNMENT OF INDIA" in upper_text:
        scores["Aadhaar Card"] += 1
    if re.search(r"\b\d{4}\s\d{4}\s\d{4}\b", upper_text):
        scores["Aadhaar Card"] += 2

    # =========================
    # PASSPORT
    # =========================
    if "REPUBLIC OF INDIA" in upper_text:
        scores["Passport"] += 2
    if "PASSPORT" in upper_text:
        scores["Passport"] += 1
    if "MINISTRY OF EXTERNAL AFFAIRS" in upper_text:
        scores["Passport"] += 2
    if "NATIONALITY" in upper_text:
        scores["Passport"] += 1
    if "PLACE OF ISSUE" in upper_text or "DATE OF EXPIRY" in upper_text:
        scores["Passport"] += 1

    # =========================
    # INVOICE
    # =========================
    if "TAX INVOICE" in upper_text:
        scores["Invoice"] += 2
    elif "INVOICE" in upper_text:
        scores["Invoice"] += 1
    if "BILL TO" in upper_text:
        scores["Invoice"] += 2
    if "TOTAL AMOUNT" in upper_text or "GRAND TOTAL" in upper_text:
        scores["Invoice"] += 1
    if "SUBTOTAL" in upper_text or "GST" in upper_text:
        scores["Invoice"] += 1

    # =========================
    # RESUME
    # =========================
    if "CURRICULUM VITAE" in upper_text or "RESUME" in upper_text:
        scores["Resume"] += 2
    if "EDUCATION" in upper_text:
        scores["Resume"] += 1
    if "SKILLS" in upper_text:
        scores["Resume"] += 1
    if "EXPERIENCE" in upper_text:
        scores["Resume"] += 1
    if "PROJECTS" in upper_text:
        scores["Resume"] += 1

    # =========================
    # DRIVING LICENSE
    # =========================
    if "DRIVING LICENCE" in upper_text or "DRIVING LICENSE" in upper_text:
        scores["Driving License"] += 2
    if "DL NO" in upper_text or "DL NUMBER" in upper_text:
        scores["Driving License"] += 2
    if "MOTOR VEHICLES" in upper_text or "TRANSPORT" in upper_text:
        scores["Driving License"] += 1
    if "VALID TILL" in upper_text or "VALIDITY" in upper_text:
        scores["Driving License"] += 1

    best_category = max(scores, key=scores.get)
    if scores[best_category] >= 3:
        return best_category

    return "Unknown Document"