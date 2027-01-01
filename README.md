# TrustChain AI

AI-Assisted Document Verification & Fraud Analysis Platform

---

## Overview

TrustChain AI is a full-stack intelligent document verification platform designed to analyze, classify, and generate reports for uploaded digital documents.

The platform combines:

- OCR (Optical Character Recognition)
- Fraud Analysis & Image/Metadata Forensics
- Document Intelligence Extraction
- QR-Based Public Verification
- PDF Verification Reports
- Dashboard Analytics

> **Prototype Disclaimer:** TrustChain AI is an OCR- and OpenCV-assisted document-analysis and fraud-risk assessment prototype. It uses heuristic and rule-based checks (file signatures, OCR/field checks, vision heuristics, ELA, compression/metadata forensics, SHA-256 hashing, and QR verification links). It is **not** an issuer-backed verification system, a trained ML fraud detector, or proof of authenticity.

---

## Features

- **Authentication:** Signup (`409` on duplicate email), JWT bearer login, ownership checks, rate limits, and `SECRET_KEY` / `PII_HASH_KEY` startup validation.
- **Upload Hardening:** Streaming size cap, page/pixel budgets, magic-byte checks, filename sanitization, and non-orphan report persistence.
- **Extraction & Masking:** PAN, Aadhaar, DOB, invoice fields, and masked identifiers at rest (`pan_masked`, `aadhaar_masked`, `dob_masked`) plus keyed hashes (`pan_hash`, `aadhaar_hash`).
- **Forensics & Scoring:** Metadata inspection, ELA, compression/quality heuristics, and deterministic validators; ELA-only signals surface as review heuristics without inflating risk scores.
- **Reports & Public Verify:** PDF reports with QR codes and redacted lookup at `/verify/{report_id}`.

---

## Tech Stack

- **Frontend:** React, Vite v8, React Router DOM, Tailwind CSS, Recharts
- **Backend:** FastAPI, Python 3.12, PyTesseract, OpenCV, Pillow, PyMuPDF, ReportLab, qrcode
- **Database:** MongoDB (`users` collection; reports collection name is configurable via `REPORTS_COLLECTION` — confirm production collection before migrating legacy data)

---

## Installation & Setup

### Clone Repository
```bash
git clone [https://github.com/Rajkonde4/trustchain-ai.git](https://github.com/Rajkonde4/trustchain-ai.git)
cd trustchain-ai

Frontend Setup
Bash
cd frontend
npm ci
npm run dev
Production build & lint:

Bash
npm run build
npx eslint .
Backend Setup
Bash
cd backend
python -m venv venv
# Windows
.\venv\Scripts\activate
# macOS/Linux
source venv/bin/activate
pip install -r requirements-dev.txt
pip check
Ensure Tesseract OCR is installed and on PATH.

Run Backend
Bash
uvicorn main:app --reload --host 127.0.0.1 --port 8000
Environment Variables
Backend (backend/.env)
Code snippet
MONGO_URI=your_mongodb_uri
SECRET_KEY=replace_with_32_plus_char_secret
PII_HASH_KEY=replace_with_32_plus_char_hash_key
ALGORITHM=HS256
FRONTEND_URL=http://localhost:5173
CORS_ORIGINS=http://localhost:5173
REPORTS_DIR=./reports
REPORTS_COLLECTION=verification_reports
Frontend (frontend/.env)
Code snippet
VITE_API_URL=[http://127.0.0.1:8000](http://127.0.0.1:8000)
VITE_FRONTEND_URL=http://localhost:5173
Verification Commands
Backend tests: cd backend && .\venv\Scripts\python.exe -m pytest -v

Dependency check: cd backend && .\venv\Scripts\python.exe -m pip check

Dataset evaluation: cd backend && .\venv\Scripts\python.exe .\scripts\evaluate_dataset.py

Frontend build & lint: cd frontend && npm run build && npx eslint .

Accuracy metrics are not currently published; run evaluate_dataset.py against a generated synthetic dataset for local measurements only.

Author
Developed by Raj Konde

License
This project is for educational and research purposes.