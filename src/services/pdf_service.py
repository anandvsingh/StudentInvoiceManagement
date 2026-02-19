"""
PDF Generation Service — ReportLab-based A4 invoice PDF.

The A4 page is split horizontally at the midpoint:
  - Top half  → "INSTITUTE COPY"
  - Bottom half → "STUDENT COPY"

Institute branding (logo, QR, name, address) comes from configuration.ini.
"""

import logging
import os
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas

from src.config import settings
from src.config.constants import APP_NAME
from src.database.models import Invoice
from src.utils.formatters import format_currency, format_date

logger = logging.getLogger(__name__)

# A4 dimensions in points (1 pt = 1/72 inch)
PAGE_W, PAGE_H = A4  # 595.28, 841.89
HALF_H = PAGE_H / 2
MARGIN = 12 * mm
INNER_W = PAGE_W - 2 * MARGIN


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def generate_invoice_pdf(invoice: Invoice, output_path: str) -> str:
    """Generate the dual-copy invoice PDF and return the file path."""
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    c = Canvas(output_path, pagesize=A4)

    # Top half — Institute Copy
    _draw_invoice_half(c, invoice, y_offset=HALF_H, copy_label="INSTITUTE COPY")

    # Dashed cut line
    c.saveState()
    c.setDash(6, 3)
    c.setStrokeColor(colors.grey)
    c.line(MARGIN, HALF_H, PAGE_W - MARGIN, HALF_H)
    c.restoreState()

    # Bottom half — Student Copy
    _draw_invoice_half(c, invoice, y_offset=0, copy_label="STUDENT COPY")

    c.save()

    file_size = os.path.getsize(output_path)
    logger.info(
        "Invoice PDF generated",
        extra={
            "invoice_number": invoice.invoice_number,
            "pdf_path": output_path,
            "file_size_bytes": file_size,
        },
    )
    return output_path


# ---------------------------------------------------------------------------
# Internal drawing helpers
# ---------------------------------------------------------------------------

def _draw_invoice_half(
    c: Canvas,
    invoice: Invoice,
    y_offset: float,
    copy_label: str,
) -> None:
    """Draw one complete invoice inside the given half of the page."""
    # y_offset is the bottom edge of this half
    top = y_offset + HALF_H - MARGIN
    left = MARGIN
    right = PAGE_W - MARGIN
    col_mid = PAGE_W / 2

    y = top  # current drawing y position (descending)

    # ------ Header row: Logo | Institute Name | QR ------
    y = _draw_header(c, invoice, left, right, y, copy_label)

    # ------ Horizontal separator ------
    y -= 2 * mm
    c.setStrokeColor(colors.black)
    c.setLineWidth(0.5)
    c.line(left, y, right, y)
    y -= 4 * mm

    # ------ Student details & Form info ------
    y = _draw_student_details(c, invoice, left, right, y, col_mid)

    # ------ Separator ------
    y -= 2 * mm
    c.line(left, y, right, y)
    y -= 3 * mm

    # ------ Fee Acknowledgement header ------
    c.setFont("Helvetica-Bold", 8)
    c.drawCentredString(col_mid, y, "FEE ACKNOWLEDGEMENT — STUDENT COPY" if "STUDENT" in copy_label else "FEE ACKNOWLEDGEMENT — INSTITUTE COPY")
    y -= 4 * mm

    # ------ Fee Table ------
    y = _draw_fee_table(c, invoice, left, right, y)

    # ------ Payment Mode ------
    y -= 3 * mm
    y = _draw_payment_mode(c, invoice, left, y)

    # ------ Installment / Due Details ------
    if invoice.installments:
        y -= 3 * mm
        y = _draw_installments(c, invoice, left, right, y)

    # ------ Refund Details ------
    if invoice.refunds:
        y -= 3 * mm
        y = _draw_refunds(c, invoice, left, right, y)

    # ------ Signature line ------
    sig_y = y_offset + MARGIN + 4 * mm
    c.setFont("Helvetica", 7)
    c.drawString(left, sig_y, "Rupees/Signature")
    c.drawCentredString(col_mid, sig_y, f"Date: {format_date(invoice.invoice_date)}")
    c.drawRightString(right, sig_y, "Authorised Signatory / Stamp")


def _draw_header(
    c: Canvas, invoice: Invoice, left: float, right: float, y: float, copy_label: str
) -> float:
    """Draw the institute banner image across the full width, plus copy label."""
    logo_path = settings.LOGO_PATH

    # Copy label (small, right-aligned)
    c.setFont("Helvetica-Bold", 7)
    c.drawRightString(right, y, f"* {copy_label} *")
    y -= 3 * mm

    banner_w = right - left  # full inner width
    # Target banner height — proportional, capped to keep room for content
    banner_h = 28 * mm

    img_y = y - banner_h
    if Path(logo_path).exists():
        try:
            c.drawImage(
                logo_path, left, img_y,
                width=banner_w, height=banner_h,
                preserveAspectRatio=True, anchor="c", mask="auto",
            )
        except Exception:
            logger.warning("Could not draw banner image", extra={"logo_path": logo_path})
            # Fallback: draw institute name as text
            c.setFont("Helvetica-Bold", 12)
            c.drawCentredString((left + right) / 2, y - 10 * mm, settings.INSTITUTE_NAME)
    else:
        # No image — draw text fallback
        c.setFont("Helvetica-Bold", 12)
        c.drawCentredString((left + right) / 2, y - 10 * mm, settings.INSTITUTE_NAME)
        c.setFont("Helvetica", 7)
        c.drawCentredString((left + right) / 2, y - 16 * mm, settings.INSTITUTE_ADDRESS)

    return img_y - 2 * mm


def _draw_student_details(
    c: Canvas, invoice: Invoice, left: float, right: float, y: float, col_mid: float
) -> float:
    """Draw student name, father, mother, form no, course, centre etc."""
    fs = 7
    line_h = 10
    c.setFont("Helvetica", fs)

    def _row(label: str, value: str, x: float, label2: str = "", value2: str = "", x2: float = 0):
        nonlocal y
        c.setFont("Helvetica-Bold", fs)
        c.drawString(x, y, f"{label}:")
        c.setFont("Helvetica", fs)
        c.drawString(x + c.stringWidth(f"{label}: ", "Helvetica-Bold", fs), y, value or "")
        if label2:
            c.setFont("Helvetica-Bold", fs)
            c.drawString(x2, y, f"{label2}:")
            c.setFont("Helvetica", fs)
            c.drawString(x2 + c.stringWidth(f"{label2}: ", "Helvetica-Bold", fs), y, value2 or "")
        y -= line_h

    _row("Form No.", invoice.form_number or "", left,
         "Invoice No.", invoice.invoice_number, col_mid)
    _row("Student Name", invoice.student_name, left,
         "Course Code", invoice.course_code or "", col_mid)
    _row("Father Name", invoice.father_name or "", left,
         "Class Start Date", format_date(invoice.class_start_date), col_mid)
    _row("Mother Name", invoice.mother_name or "", left,
         "Paid by", invoice.payment_mode or "", col_mid)
    _row("Stream & Course", invoice.stream_and_course or "", left)
    _row("Center", invoice.center or "", left)

    return y


def _draw_fee_table(
    c: Canvas, invoice: Invoice, left: float, right: float, y: float
) -> float:
    """Draw the fee breakdown table with headers and totals."""
    col_desc = left
    col_fee = left + 55 * mm
    col_gst = left + 90 * mm
    col_bank = left + 115 * mm
    col_total = left + 145 * mm

    fs = 7
    row_h = 10

    # Header row
    c.setFont("Helvetica-Bold", fs)
    c.drawString(col_desc, y, "Fee Description")
    c.drawRightString(col_fee + 28 * mm, y, "Fee")
    c.drawRightString(col_gst + 20 * mm, y, f"GST {invoice.gst_rate:.0f}%")
    c.drawRightString(col_bank + 18 * mm, y, "Bank Charges")
    c.drawRightString(col_total + 20 * mm, y, "Total Amount")
    y -= 2 * mm
    c.setLineWidth(0.3)
    c.line(left, y, right, y)
    y -= row_h

    # Fee item rows
    c.setFont("Helvetica", fs)
    for item in invoice.fee_items:
        c.drawString(col_desc, y, item.description or "")
        c.drawRightString(col_fee + 28 * mm, y, f"{item.fee_amount:,.2f}")
        c.drawRightString(col_gst + 20 * mm, y, f"{item.gst_amount:,.2f}")
        c.drawRightString(col_bank + 18 * mm, y, "0")
        c.drawRightString(col_total + 20 * mm, y, f"{item.total_amount:,.2f}")
        y -= row_h

    # Total row
    c.setLineWidth(0.3)
    c.line(left, y + row_h - 2, right, y + row_h - 2)
    c.setFont("Helvetica-Bold", fs)
    c.drawString(col_desc, y, "TOTAL")
    c.drawRightString(col_fee + 28 * mm, y, f"{invoice.total_fee:,.2f}")
    c.drawRightString(col_gst + 20 * mm, y, f"{invoice.gst_amount:,.2f}")
    c.drawRightString(col_bank + 18 * mm, y, "0")
    c.drawRightString(col_total + 20 * mm, y, f"{invoice.total_amount:,.2f}")
    y -= 2 * mm
    c.line(left, y, right, y)

    return y


def _draw_payment_mode(c: Canvas, invoice: Invoice, left: float, y: float) -> float:
    """Draw the payment mode section with drawn checkbox rectangles."""
    fs = 7
    box_size = 6
    c.setFont("Helvetica-Bold", fs)
    c.drawString(left, y, "PAYMENT MODE:")
    x = left + 30 * mm
    c.setFont("Helvetica", fs)

    modes = ["Cash", "Cheque", "Card", "Direct to Bank"]
    for mode in modes:
        checked = (invoice.payment_mode or "").lower().startswith(mode.lower())

        # Draw checkbox box
        box_y = y - 1  # slight offset to align with text baseline
        c.setLineWidth(0.6)
        c.rect(x, box_y, box_size, box_size, stroke=1, fill=0)

        if checked:
            # Draw a bold tick / checkmark inside the box
            c.setLineWidth(1.2)
            c.line(x + 1, box_y + box_size * 0.45,
                   x + box_size * 0.38, box_y + 1)
            c.line(x + box_size * 0.38, box_y + 1,
                   x + box_size - 1, box_y + box_size - 1)
            c.setLineWidth(0.6)

        # Draw label text after the box
        c.drawString(x + box_size + 2, y, mode)
        x += 28 * mm

    y -= 10
    if invoice.bank_name:
        c.drawString(left, y, f"Drawn on (Bank Name): {invoice.bank_name}")
        y -= 10
    if invoice.cheque_txn_no:
        c.drawString(left, y, f"Cheque/Transaction No.: {invoice.cheque_txn_no}")
        y -= 10

    return y


def _draw_installments(
    c: Canvas, invoice: Invoice, left: float, right: float, y: float
) -> float:
    """Draw the installment / due details table."""
    fs = 6.5
    row_h = 9

    c.setFont("Helvetica-Bold", 7)
    c.drawString(left, y, "DUE INSTALLMENT DETAILS")
    y -= row_h

    col1 = left
    col2 = left + 35 * mm
    col3 = left + 70 * mm
    col4 = left + 105 * mm

    c.setFont("Helvetica-Bold", fs)
    c.drawString(col1, y, "Installment")
    c.drawString(col2, y, "Due Amount")
    c.drawString(col3, y, "Due Date")
    c.drawString(col4, y, "Status")
    y -= 2 * mm
    c.line(left, y, right, y)
    y -= row_h

    c.setFont("Helvetica", fs)
    for inst in invoice.installments:
        c.drawString(col1, y, inst.description or f"#{inst.installment_no}")
        c.drawString(col2, y, f"{inst.due_amount:,.2f}")
        c.drawString(col3, y, format_date(inst.due_date))
        c.drawString(col4, y, inst.status or "pending")
        y -= row_h

    return y


def _draw_refunds(
    c: Canvas, invoice: Invoice, left: float, right: float, y: float
) -> float:
    """Draw the refund details section."""
    fs = 6.5
    row_h = 9

    c.setFont("Helvetica-Bold", 7)
    c.drawString(left, y, "REFUND DETAILS")
    y -= row_h

    col1 = left
    col2 = left + 30 * mm
    col3 = left + 60 * mm
    col4 = left + 95 * mm
    col5 = left + 125 * mm

    c.setFont("Helvetica-Bold", fs)
    c.drawString(col1, y, "Refund Type")
    c.drawString(col2, y, "Refund Date")
    c.drawString(col3, y, "Refund Amount")
    c.drawString(col4, y, "Deductible")
    c.drawString(col5, y, "Refund No.")
    y -= 2 * mm
    c.line(left, y, right, y)
    y -= row_h

    c.setFont("Helvetica", fs)
    for ref in invoice.refunds:
        c.drawString(col1, y, ref.refund_type or "")
        c.drawString(col2, y, format_date(ref.refund_date))
        c.drawString(col3, y, f"{ref.refund_amount:,.2f}")
        c.drawString(col4, y, f"{ref.deductible_amount:,.2f}")
        c.drawString(col5, y, ref.refund_number or "")
        y -= row_h

    return y
