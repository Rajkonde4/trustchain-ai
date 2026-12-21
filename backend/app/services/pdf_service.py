import os
import re
from datetime import datetime, timezone
from pathlib import Path
import qrcode

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image as RLImage,
)

BASE_DIR = Path(__file__).resolve().parents[2]
REPORTS_DIR = Path(os.getenv("REPORTS_DIR", BASE_DIR / "reports"))
QR_CODES_DIR = Path(os.getenv("QR_CODES_DIR", BASE_DIR / "qr_codes"))


def _safe(value, default="Not Found"):
    if value is None or str(value).strip() == "":
        return default
    return str(value)


def _mask_aadhaar(value):
    if value is None or str(value).strip() == "" or str(value).strip() in ("Not Found", "Not Extracted", "Unknown"):
        return _safe(value)
    digits = re.sub(r"\D", "", str(value))
    if len(digits) == 12:
        return f"XXXX XXXX {digits[-4:]}"
    return "XXXX XXXX XXXX"


def _risk_color(fraud_risk):
    risk = str(fraud_risk or "").lower()
    if risk == "low":
        return colors.HexColor("#16A34A")
    if risk == "medium":
        return colors.HexColor("#D97706")
    return colors.HexColor("#DC2626")


# =========================
# GENERATE PDF REPORT
# =========================

def generate_pdf_report(
    report_id,
    file,
    document_category,
    verification_status,
    fraud_risk,
    confidence_score,
    document_hash,
    name,
    pan_number,
    aadhaar_number,
    dob,
    gender,
    invoice_number,
    total_amount,
    verification_url,
    fraud_reasons,
    vision_analysis=None,
    tampering_analysis=None,
):
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    QR_CODES_DIR.mkdir(parents=True, exist_ok=True)

    pdf_path = REPORTS_DIR / f"report_{report_id}.pdf"
    qr_path = QR_CODES_DIR / f"qr_{report_id}.png"

    # =========================
    # GENERATE QR
    # =========================

    qr = qrcode.make(verification_url)
    qr.save(qr_path)

    # =========================
    # PDF DOCUMENT SETUP
    # =========================

    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=30,
    )

    styles = getSampleStyleSheet()
    elements = []

    title_style = ParagraphStyle(
        "CustomTitle",
        parent=styles["Heading1"],
        fontSize=20,
        leading=24,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=4,
    )

    subtitle_style = ParagraphStyle(
        "CustomSubtitle",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#475569"),
        spaceAfter=16,
    )

    section_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=13,
        leading=16,
        textColor=colors.HexColor("#1E3A8A"),
        spaceBefore=14,
        spaceAfter=8,
    )

    cell_style = ParagraphStyle(
        "CellText",
        parent=styles["BodyText"],
        fontSize=9.5,
        leading=12,
        textColor=colors.HexColor("#1E293B"),
    )

    disclaimer_style = ParagraphStyle(
        "Disclaimer",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor("#64748B"),
    )

    def _styled_table(data, col_widths):
        table = Table(data, colWidths=col_widths, repeatRows=1)
        table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A8A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 10),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
                ("TOPPADDING", (0, 0), (-1, 0), 8),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 1), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 1), (-1, -1), 6),
            ])
        )
        return table

    # =========================
    # HEADER
    # =========================

    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    elements.append(Paragraph("TrustChain AI Verification Report", title_style))
    elements.append(
        Paragraph(
            f"Report ID: {_safe(report_id)} &nbsp;|&nbsp; Generated: {generated_at}",
            subtitle_style,
        )
    )

    # =========================
    # 1. VERIFICATION SUMMARY
    # =========================

    elements.append(Paragraph("1. Verification Summary", section_style))

    risk_hex = _risk_color(fraud_risk).hexval().replace("0x", "#")
    filename = getattr(file, "filename", str(file))

    summary_data = [
        ["Field", "Value"],
        ["Filename", Paragraph(_safe(filename), cell_style)],
        ["Document Category", Paragraph(_safe(document_category), cell_style)],
        ["Verification Status", Paragraph(f"<b>{_safe(verification_status)}</b>", cell_style)],
        [
            "Fraud Risk",
            Paragraph(f"<b><font color='{risk_hex}'>{_safe(fraud_risk)}</font></b>", cell_style),
        ],
        ["Confidence Score", Paragraph(f"{_safe(confidence_score, '0')}%", cell_style)],
        ["SHA-256 Document Hash", Paragraph(_safe(document_hash), cell_style)],
    ]
    elements.append(_styled_table(summary_data, [160, 360]))

    # =========================
    # 2. EXTRACTED FIELDS
    # =========================

    elements.append(Paragraph("2. Extracted Document Fields", section_style))

    fields_data = [
        ["Field", "Extracted Value"],
        ["Name", Paragraph(_safe(name), cell_style)],
        ["PAN Number", Paragraph(_safe(pan_number), cell_style)],
        ["Aadhaar Number", Paragraph(_mask_aadhaar(aadhaar_number), cell_style)],
        ["Date of Birth", Paragraph(_safe(dob), cell_style)],
        ["Invoice Number", Paragraph(_safe(invoice_number), cell_style)],
        ["Total Amount", Paragraph(_safe(total_amount), cell_style)],
    ]
    elements.append(_styled_table(fields_data, [160, 360]))

    # =========================
    # 3. VISION & COMPRESSION ANALYSIS
    # =========================

    if vision_analysis:
        elements.append(Paragraph("3. Vision & Compression Analysis", section_style))

        blur = vision_analysis.get("blur_analysis", {})
        contour = vision_analysis.get("contour_analysis", {})
        screenshot = vision_analysis.get("screenshot_analysis", {})
        brightness = vision_analysis.get("brightness_analysis", {})
        edge = vision_analysis.get("edge_analysis", {})
        text_reg = vision_analysis.get("text_region_analysis", {})
        crop = vision_analysis.get("crop_analysis", {})
        comp = vision_analysis.get("compression_analysis", {})

        vision_data = [
            ["Check", "Metric / Result", "Assessment"],
            [
                "Blur Detection",
                f"Score: {blur.get('blur_score', 'N/A')}",
                Paragraph(_safe(blur.get("reason"), "N/A"), cell_style),
            ],
            [
                "Document Contour",
                "Detected" if contour.get("document_detected") else "Not Detected",
                Paragraph(_safe(contour.get("reason"), "N/A"), cell_style),
            ],
            [
                "Screenshot Heuristic",
                "Flagged" if screenshot.get("is_screenshot") else "Normal",
                Paragraph(_safe(screenshot.get("reason"), "N/A"), cell_style),
            ],
            [
                "Brightness",
                f"Score: {brightness.get('brightness_score', 'N/A')}",
                Paragraph(_safe(brightness.get("reason"), "N/A"), cell_style),
            ],
            [
                "Edge Density",
                f"Score: {edge.get('edge_score', 'N/A')}",
                Paragraph(_safe(edge.get("reason"), "N/A"), cell_style),
            ],
            [
                "Text Regions",
                f"Count: {text_reg.get('region_count', 0)}",
                Paragraph(_safe(text_reg.get("reason"), "N/A"), cell_style),
            ],
            [
                "Crop Dimensions",
                "Suspicious" if crop.get("suspicious_crop") else "Acceptable",
                Paragraph(_safe(crop.get("reason"), "N/A"), cell_style),
            ],
            [
                "JPEG Compression",
                f"Blockiness: {comp.get('blockiness_ratio', 'N/A')} | Q: {comp.get('quantization_mean', 'N/A')}",
                Paragraph(_safe(comp.get("reason"), "N/A"), cell_style),
            ],
        ]
        elements.append(_styled_table(vision_data, [120, 150, 250]))

    # =========================
    # 4. TAMPERING & METADATA FORENSICS
    # =========================

    if tampering_analysis:
        elements.append(Paragraph("4. Tampering & Metadata Forensics", section_style))

        ela = tampering_analysis.get("ela_analysis", {})
        meta = tampering_analysis.get("metadata_forensics", {})

        detected_tools = ", ".join(meta.get("detected_tools", [])) or "None"

        tampering_data = [
            ["Forensic Check", "Indicators", "Assessment"],
            [
                "Error Level Analysis (ELA)",
                f"Mean: {ela.get('ela_mean', 'N/A')} | Max: {ela.get('ela_max', 'N/A')} | Hotspots: {ela.get('hotspot_ratio', 'N/A')}",
                Paragraph(_safe(ela.get("reason"), "N/A"), cell_style),
            ],
            [
                "Metadata Forensics",
                f"Tools: {detected_tools} | Stripped: {'Yes' if meta.get('metadata_stripped') else 'No'}",
                Paragraph(_safe(meta.get("reason"), "N/A"), cell_style),
            ],
        ]
        elements.append(_styled_table(tampering_data, [140, 160, 220]))

    # =========================
    # 5. FRAUD & QUALITY FINDINGS
    # =========================

    elements.append(Paragraph("5. Analysis Findings & Reasons", section_style))

    reasons_list = fraud_reasons or ["No issues flagged."]
    for reason in reasons_list:
        elements.append(Paragraph(f"&bull; {_safe(reason)}", cell_style))
        elements.append(Spacer(1, 3))

    # =========================
    # 6. VERIFICATION QR & DISCLAIMER
    # =========================

    elements.append(Paragraph("6. Online Verification", section_style))

    qr_image = RLImage(str(qr_path), width=110, height=110)
    qr_table = Table(
        [
            [
                qr_image,
                Paragraph(
                    f"<b>Verify this report online:</b><br/>{_safe(verification_url)}<br/><br/>"
                    "<i>Note: Automated OCR, vision, and forensic heuristics assist human review "
                    "and do not constitute official government issuer verification.</i>",
                    disclaimer_style,
                ),
            ]
        ],
        colWidths=[125, 395],
    )
    qr_table.setStyle(
        TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ])
    )
    elements.append(qr_table)

    # =========================
    # BUILD PDF
    # =========================

    try:
        doc.build(elements)
    finally:
        if qr_path.exists():
            try:
                qr_path.unlink()
            except OSError:
                pass

    return str(pdf_path)