# TrustChain AI

AI-Assisted Document Verification & Fraud Analysis Platform

---

## Overview

TrustChain AI is a full-stack intelligent document verification platform designed to analyze, classify, verify, and generate trust reports for uploaded digital documents.

The platform combines:

- OCR (Optical Character Recognition)
- Fraud Analysis & Image/Metadata Forensics
- Document Intelligence Extraction
- QR-Based Public Verification
- PDF Verification Reports
- Dashboard Analytics

to create a unified document trust workflow system.

> **Prototype Disclaimer:** TrustChain AI is an OCR- and OpenCV-assisted document-analysis and fraud-risk assessment prototype. It uses rule-based and heuristic checks (file signatures, OCR/field checks, vision heuristics, ELA, compression/metadata forensics, SHA-256 hashing, and QR verification links). It is **not** an issuer-backed verification system, a trained ML fraud detector, or proof of authenticity.

---

## Features

### Authentication System
- User Signup (returns HTTP `409` on duplicate email)
- User Login with JWT Bearer Authentication
- Protected Routes & Ownership Checks
- Persistent Login State & Logout Functionality

### Intelligent Document Upload
- Drag & Drop Upload with PDF & Image Support
- Upload Preview & Processing Animations
- Protected Upload Workflow with Filename Sanitization & File-Signature Checks

### OCR & Extraction Engine
Supported document types and fields include:
- **Core classified types:** PAN Cards, Aadhaar Cards, Invoices (unsupported layouts such as ration cards are currently labeled `Unknown Document`)
- **Additional target fields:** Passport Number, Nationality, Expiry Date, Email, Phone Number, Skills, IFSC Code, Account Number, Bank Name, University Name, CGPA, and Voter ID
- **Extracted core fields:** PAN Number, Aadhaar Number (masked in generated PDFs and public verification responses), Date of Birth, Invoice Number, Total Amount (supports `INR` / currency prefixes and decimals), and Name

### Fraud Detection & Forensics
- Metadata Inspection (Photoshop / Canva / editing software traces)
- Error Level Analysis (ELA) *(note: ELA heuristic is less reliable on PNG images)*
- JPEG Compression & Blockiness Analysis
- OCR Quality, Blur, Brightness, Edge Density & Text-Region Heuristics
- Missing Field Detection & Card-Contour Checks (skipped for rendered PDF pages)
- Confidence Scoring & Risk Classification (`Low` / `Medium` / `High`)

### Dashboard Analytics
- User-scoped Upload History & Reports Management (backed by MongoDB `trustchain_ai.verification_reports`)
- Fraud Risk Distribution & Pass Rate Trends
- Verification Status Overview

### PDF Verification Reports & QR Public Verification
- ReportLab-generated PDFs with Fraud Risk, Confidence Score, Extracted Intelligence (sensitive IDs masked), Vision/Forensics table, SHA-256 Document Hash, and Verification Status
- Embedded QR code pointing to `/verify/{report_id}` for redacted public verification status lookup

---

## Tech Stack

- **Frontend:** React, Vite v8, React Router DOM, Tailwind CSS, Recharts
- **Backend:** FastAPI, Python 3.12, PyTesseract, OpenCV, pdf2image, Pillow, ReportLab, qrcode
- **Database:** MongoDB (`trustchain_ai` database with `users` and `verification_reports` collections)

---

## System Architecture

```text
Upload Document
        ↓
OCR / PDF Text Extraction
        ↓
Document Classification
        ↓
Field Extraction
        ↓
Vision, ELA & Metadata Forensics
        ↓
Fraud Analysis & Confidence Scoring
        ↓
PDF Report Generation & QR Code
        ↓
Public Redacted Verification (/verify/{report_id})
```

---

## Project Structure

```text
trustchain-ai/
├── frontend/
│   ├── src/
│   ├── components/
│   ├── pages/
│   └── context/
├── backend/
│   ├── main.py
│   ├── app/
│   ├── dataset/
│   ├── reports/
│   ├── qr_codes/
│   ├── scripts/
│   ├── tests/
│   └── requirements.txt
└── README.md
```

---

## Installation & Setup

### Clone Repository
```bash
git clone https://github.com/Rajkonde4/trustchain-ai.git
cd trustchain-ai
```

### Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Frontend runs on `http://localhost:5173`.

For a production build:
```bash
npm run build
```
*(On Windows PowerShell, use `npm.cmd run build` if script execution policy blocks `npm.ps1`.)*

### Backend Setup
```bash
cd backend
python -m venv venv
# Windows
.\venv\Scripts\activate
# macOS/Linux
source venv/bin/activate
pip install -r requirements.txt
```

**System dependency:** Ensure **Tesseract OCR** is installed and available on your system `PATH` (no hardcoded Windows path is used).

### Run Backend
```bash
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```
Backend runs on `http://127.0.0.1:8000`.

---

## Environment Variables

### Backend (`backend/.env`)
```env
MONGO_URI=your_mongodb_uri
JWT_SECRET=your_secret_key
CORS_ORIGINS=http://localhost:5173
REPORTS_DIR=./reports
```

### Frontend (`frontend/.env`)
```env
VITE_API_URL=http://127.0.0.1:8000
VITE_FRONTEND_URL=http://localhost:5173
```

---

## API Routes

Routes are mounted directly at root (no `/api` prefix):

- `GET /` — Health check
- `POST /signup` — Create user account (`409` on duplicate email)
- `POST /login` — Authenticate and receive JWT bearer token
- `POST /upload` — Upload document for analysis and report generation *(auth required)*
- `GET /reports` — List authenticated user's reports *(auth required)*
- `GET /report/{report_id}` — Fetch single report *(auth + ownership required)*
- `GET /download-report/{report_id}` — Download generated PDF *(auth + ownership required)*
- `GET /verify/{report_id}` — Public QR verification endpoint *(redacted metadata only)*

---

## Verification & Evaluation Commands

- **Backend tests:** `cd backend && .\venv\Scripts\python.exe -m pytest -v`
- **Dataset evaluation:** `cd backend && .\venv\Scripts\python.exe .\scripts\evaluate_dataset.py`
- **Frontend production build:** `cd frontend && npm.cmd run build`

Current baseline: **19/19 pytest tests passing**. The 5-sample synthetic dataset (`backend/dataset/`) is intentionally minimal (`P=0.60, R=1.00, F1=0.75` on current stub fixtures) and should be expanded with diverse real-world genuine, tampered, and low-quality documents before calibrating thresholds for production use.

---

## Current Limitations & Roadmap

### Current Limitations
- AI-assisted verification workflow prototype (not a government-grade forensic authenticity engine)
- Not connected to official issuer databases
- Production hardening (HTTPS, rate limiting, external object storage for PDFs, MongoDB indexes/retention/audit logs) is not yet enabled

### Future Roadmap
- Expanded labeled evaluation dataset & ML-based fraud detection
- Layout Verification AI & additional document classifiers (e.g., ration cards)
- Signature verification & face matching
- Cloud object storage, rate limiting & production deployment

---

## Author

Developed by Raj Konde

## License

This project is for educational and research purposes.