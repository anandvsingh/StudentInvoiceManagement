"""
Staff — Print / View Invoice screen.

Invoice lookup by number → view summary → regenerate / open PDF.
"""

import logging
import os

from PySide6.QtCore import QUrl, Qt
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from src.config.settings import BASE_DIR
from src.database.models import Invoice, User
from src.services.invoice_service import get_invoice_by_number
from src.services.pdf_service import generate_invoice_pdf
from src.utils.formatters import format_currency, format_date

logger = logging.getLogger(__name__)


class PrintInvoiceWidget(QWidget):
    """Staff screen to lookup, view, and print invoice PDFs."""

    def __init__(self, user: User, parent=None) -> None:
        super().__init__(parent)
        self._user = user
        self._invoice: Invoice | None = None
        self._build_ui()

    def set_user(self, user: User) -> None:
        self._user = user

    # ------------------------------------------------------------------
    # UI
    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        # ---- Lookup ----
        lookup_grp = QGroupBox("Invoice Lookup")
        lookup_layout = QHBoxLayout(lookup_grp)
        lookup_layout.addWidget(QLabel("Invoice Number:"))
        self._inv_number_input = QLineEdit()
        self._inv_number_input.setPlaceholderText("e.g. INV-2026-00001")
        self._inv_number_input.setMinimumWidth(220)
        self._inv_number_input.returnPressed.connect(self._on_lookup)
        lookup_layout.addWidget(self._inv_number_input)

        lookup_btn = QPushButton("Search")
        lookup_btn.clicked.connect(self._on_lookup)
        lookup_layout.addWidget(lookup_btn)
        lookup_layout.addStretch()
        layout.addWidget(lookup_grp)

        # ---- Invoice detail (HTML) ----
        self._detail_grp = QGroupBox("Invoice Detail")
        detail_layout = QVBoxLayout(self._detail_grp)
        self._detail_view = QTextEdit()
        self._detail_view.setReadOnly(True)
        self._detail_view.setPlaceholderText("Search for an invoice to view its details here.")
        detail_layout.addWidget(self._detail_view)
        layout.addWidget(self._detail_grp, stretch=1)

        # ---- Action buttons ----
        btn_row = QHBoxLayout()
        btn_row.addStretch()

        self._generate_btn = QPushButton("  Regenerate PDF  ")
        self._generate_btn.setStyleSheet(
            "background-color: #107c10; color: white; border: none; "
            "border-radius: 4px; padding: 10px 20px; font-size: 13px; font-weight: bold;"
        )
        self._generate_btn.setEnabled(False)
        self._generate_btn.clicked.connect(self._on_generate_pdf)
        btn_row.addWidget(self._generate_btn)

        self._open_btn = QPushButton("  Open Existing PDF  ")
        self._open_btn.setStyleSheet(
            "background-color: #0078d4; color: white; border: none; "
            "border-radius: 4px; padding: 10px 20px; font-size: 13px; font-weight: bold;"
        )
        self._open_btn.setEnabled(False)
        self._open_btn.clicked.connect(self._on_open_existing_pdf)
        btn_row.addWidget(self._open_btn)

        clear_btn = QPushButton("Clear")
        clear_btn.clicked.connect(self.clear)
        btn_row.addWidget(clear_btn)

        btn_row.addStretch()
        layout.addLayout(btn_row)

    # ------------------------------------------------------------------
    # Lookup
    # ------------------------------------------------------------------
    def _on_lookup(self) -> None:
        inv_num = self._inv_number_input.text().strip()
        if not inv_num:
            QMessageBox.warning(self, "Validation", "Please enter an invoice number.")
            return

        invoice = get_invoice_by_number(inv_num)
        if invoice is None:
            self._invoice = None
            self._detail_view.setHtml(f"<b style='color:red;'>Invoice '{inv_num}' not found.</b>")
            self._generate_btn.setEnabled(False)
            self._open_btn.setEnabled(False)
            return

        self._invoice = invoice
        self._detail_view.setHtml(self._invoice_to_html(invoice))
        self._generate_btn.setEnabled(True)

        # Check if PDF already exists
        pdf_path = self._pdf_path(invoice)
        self._open_btn.setEnabled(os.path.isfile(pdf_path))

    # ------------------------------------------------------------------
    # PDF Actions
    # ------------------------------------------------------------------
    def _on_generate_pdf(self) -> None:
        if self._invoice is None:
            return

        pdf_path = self._pdf_path(self._invoice)
        try:
            generate_invoice_pdf(self._invoice, pdf_path)
            self._open_btn.setEnabled(True)

            reply = QMessageBox.information(
                self, "PDF Generated",
                f"PDF generated successfully!\n{pdf_path}\n\nOpen it now?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.Yes:
                QDesktopServices.openUrl(QUrl.fromLocalFile(pdf_path))
        except Exception:
            logger.exception("PDF generation failed")
            QMessageBox.critical(self, "Error", "Failed to generate the PDF.")

    def _on_open_existing_pdf(self) -> None:
        if self._invoice is None:
            return
        pdf_path = self._pdf_path(self._invoice)
        if os.path.isfile(pdf_path):
            QDesktopServices.openUrl(QUrl.fromLocalFile(pdf_path))
        else:
            QMessageBox.warning(self, "Not Found", "PDF file not found. Try regenerating it.")
            self._open_btn.setEnabled(False)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _pdf_path(invoice: Invoice) -> str:
        pdf_dir = os.path.join(str(BASE_DIR), "data", "pdfs")
        return os.path.join(pdf_dir, f"{invoice.invoice_number}.pdf")

    @staticmethod
    def _invoice_to_html(inv: Invoice) -> str:
        fee_rows = ""
        for fi in inv.fee_items:
            fee_rows += (
                f"<tr><td>{fi.description}</td>"
                f"<td align='right'>{format_currency(fi.fee_amount)}</td>"
                f"<td align='right'>{format_currency(fi.gst_amount)}</td>"
                f"<td align='right'>{format_currency(fi.total_amount)}</td></tr>"
            )

        inst_rows = ""
        for inst in inv.installments:
            inst_rows += (
                f"<tr><td>{inst.description}</td>"
                f"<td align='right'>{format_currency(inst.due_amount)}</td>"
                f"<td>{format_date(inst.due_date)}</td>"
                f"<td>{inst.status}</td></tr>"
            )

        refund_rows = ""
        for ref in inv.refunds:
            refund_rows += (
                f"<tr><td>{ref.refund_number}</td>"
                f"<td>{ref.refund_type}</td>"
                f"<td align='right'>{format_currency(ref.refund_amount)}</td>"
                f"<td>{format_date(ref.refund_date)}</td></tr>"
            )

        return f"""
        <h3>{inv.invoice_number} — {inv.student_name}</h3>
        <table cellpadding='3'>
            <tr><td><b>Date:</b></td><td>{format_date(inv.invoice_date)}</td>
                <td><b>Status:</b></td><td>{inv.status}</td></tr>
            <tr><td><b>Father:</b></td><td>{inv.father_name or ''}</td>
                <td><b>Mother:</b></td><td>{inv.mother_name or ''}</td></tr>
            <tr><td><b>Form No:</b></td><td>{inv.form_number or ''}</td>
                <td><b>Course Code:</b></td><td>{inv.course_code or ''}</td></tr>
            <tr><td><b>Stream:</b></td><td>{inv.stream_and_course or ''}</td>
                <td><b>Center:</b></td><td>{inv.center or ''}</td></tr>
            <tr><td><b>Session:</b></td><td>{inv.academic_session or ''}</td>
                <td><b>Payment:</b></td><td>{inv.payment_mode or ''}</td></tr>
        </table>
        <hr>
        <h4>Fee Breakdown</h4>
        <table border='1' cellpadding='4' cellspacing='0' width='100%'>
            <tr><th>Description</th><th>Fee</th><th>GST</th><th>Total</th></tr>
            {fee_rows}
            <tr style='font-weight:bold;'>
                <td>TOTAL</td>
                <td align='right'>{format_currency(inv.total_fee)}</td>
                <td align='right'>{format_currency(inv.gst_amount)}</td>
                <td align='right'>{format_currency(inv.total_amount)}</td>
            </tr>
        </table>
        {"<h4>Installments</h4><table border='1' cellpadding='4' cellspacing='0' width='100%'>"
         "<tr><th>Description</th><th>Amount</th><th>Due Date</th><th>Status</th></tr>"
         + inst_rows + "</table>" if inst_rows else ""}
        {"<h4>Refunds</h4><table border='1' cellpadding='4' cellspacing='0' width='100%'>"
         "<tr><th>Refund #</th><th>Type</th><th>Amount</th><th>Date</th></tr>"
         + refund_rows + "</table>" if refund_rows else ""}
        """

    def clear(self) -> None:
        self._invoice = None
        self._inv_number_input.clear()
        self._detail_view.clear()
        self._generate_btn.setEnabled(False)
        self._open_btn.setEnabled(False)
