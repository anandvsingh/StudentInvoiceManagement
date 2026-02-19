"""
Admin Dashboard — transaction list with search/filter, invoice detail popup, PDF printing.
"""

import logging
import os
from datetime import date

from PySide6.QtCore import QUrl, Qt
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from src.database.models import Invoice, User
from src.services.invoice_service import get_invoice_by_number, list_invoices
from src.services.pdf_service import generate_invoice_pdf
from src.ui.admin.reset_password import ResetPasswordDialog
from src.ui.widgets.invoice_table import InvoiceTableWidget
from src.utils.formatters import format_currency, format_date

logger = logging.getLogger(__name__)


class AdminDashboard(QWidget):
    """Admin screen with transaction list, filters, and invoice detail."""

    def __init__(self, user: User, main_window, parent=None) -> None:
        super().__init__(parent)
        self._user = user
        self._main_window = main_window
        self._build_ui()
        self.refresh()

    def set_user(self, user: User) -> None:
        self._user = user
        self._user_label.setText(f"Logged in as: {user.full_name} ({user.role})")

    # ------------------------------------------------------------------
    # UI
    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        # ---- Top bar ----
        top_bar = QHBoxLayout()
        title = QLabel("Admin Dashboard")
        title.setStyleSheet("font-size: 18px; font-weight: bold;")
        top_bar.addWidget(title)

        top_bar.addStretch()

        self._user_label = QLabel(f"Logged in as: {self._user.full_name} ({self._user.role})")
        top_bar.addWidget(self._user_label)

        reset_btn = QPushButton("Reset Password")
        reset_btn.clicked.connect(self._on_reset_password)
        top_bar.addWidget(reset_btn)

        logout_btn = QPushButton("Logout")
        logout_btn.setStyleSheet("color: red; font-weight: bold;")
        logout_btn.clicked.connect(self._on_logout)
        top_bar.addWidget(logout_btn)

        layout.addLayout(top_bar)

        # ---- Filter bar ----
        filter_group = QGroupBox("Search / Filter")
        filter_layout = QHBoxLayout(filter_group)

        filter_layout.addWidget(QLabel("Search:"))
        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("Student name or invoice number")
        self._search_input.setMinimumWidth(200)
        filter_layout.addWidget(self._search_input)

        filter_layout.addWidget(QLabel("Status:"))
        self._status_combo = QComboBox()
        self._status_combo.addItems(["All", "active", "refunded", "partial_refund"])
        filter_layout.addWidget(self._status_combo)

        filter_layout.addWidget(QLabel("From:"))
        self._date_from = QDateEdit()
        self._date_from.setCalendarPopup(True)
        self._date_from.setDate(date(date.today().year, 1, 1))
        filter_layout.addWidget(self._date_from)

        filter_layout.addWidget(QLabel("To:"))
        self._date_to = QDateEdit()
        self._date_to.setCalendarPopup(True)
        self._date_to.setDate(date.today())
        filter_layout.addWidget(self._date_to)

        search_btn = QPushButton("Search")
        search_btn.clicked.connect(self.refresh)
        filter_layout.addWidget(search_btn)

        layout.addWidget(filter_group)

        # ---- Invoice table ----
        self._table = InvoiceTableWidget()
        self._table.doubleClicked.connect(self._on_row_double_click)
        layout.addWidget(self._table, stretch=1)

        # ---- Status bar ----
        self._status_bar = QLabel("0 records")
        self._status_bar.setStyleSheet("color: #666; padding: 4px;")
        layout.addWidget(self._status_bar)

    # ------------------------------------------------------------------
    # Data
    # ------------------------------------------------------------------
    def refresh(self) -> None:
        """Reload invoices with current filters."""
        search = self._search_input.text().strip() or None
        status = self._status_combo.currentText()
        if status == "All":
            status = None

        date_from = self._date_from.date().toPython()
        date_to = self._date_to.date().toPython()

        invoices = list_invoices(
            search_text=search,
            status=status,
            date_from=date_from,
            date_to=date_to,
        )
        self._table.load_invoices(invoices)
        self._status_bar.setText(f"{len(invoices)} record(s)")

    # ------------------------------------------------------------------
    # Handlers
    # ------------------------------------------------------------------
    def _on_row_double_click(self, index) -> None:
        invoice_number = self._table.get_selected_invoice_number()
        if not invoice_number:
            return
        invoice = get_invoice_by_number(invoice_number)
        if invoice:
            self._show_invoice_detail(invoice)

    def _show_invoice_detail(self, invoice: Invoice) -> None:
        """Show a popup with full invoice details and a Print PDF button."""
        dlg = QDialog(self)
        dlg.setWindowTitle(f"Invoice Detail — {invoice.invoice_number}")
        dlg.setMinimumSize(550, 450)

        layout = QVBoxLayout(dlg)

        # Read-only detail
        detail = QTextEdit()
        detail.setReadOnly(True)
        detail.setHtml(self._invoice_to_html(invoice))
        layout.addWidget(detail)

        # Buttons
        btn_row = QHBoxLayout()

        print_btn = QPushButton("Print / View PDF")
        print_btn.setStyleSheet(
            "background-color: #0078d4; color: white; border: none; "
            "border-radius: 4px; padding: 8px 16px; font-weight: bold;"
        )
        print_btn.clicked.connect(lambda: self._generate_and_open_pdf(invoice))
        btn_row.addWidget(print_btn)

        close_btn = QPushButton("Close")
        close_btn.clicked.connect(dlg.close)
        btn_row.addWidget(close_btn)

        layout.addLayout(btn_row)
        dlg.exec()

    def _generate_and_open_pdf(self, invoice: Invoice) -> None:
        """Generate (or regenerate) the PDF and open it."""
        from src.config.settings import BASE_DIR

        pdf_dir = os.path.join(str(BASE_DIR), "data", "pdfs")
        pdf_path = os.path.join(pdf_dir, f"{invoice.invoice_number}.pdf")

        try:
            generate_invoice_pdf(invoice, pdf_path)
            QDesktopServices.openUrl(QUrl.fromLocalFile(pdf_path))
        except Exception:
            logger.exception("Failed to generate PDF")
            QMessageBox.critical(self, "Error", "Failed to generate the PDF.")

    @staticmethod
    def _invoice_to_html(inv: Invoice) -> str:
        """Convert invoice to an HTML summary for display."""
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

    def _on_reset_password(self) -> None:
        dlg = ResetPasswordDialog(self._user.id, self)
        dlg.exec()

    def _on_logout(self) -> None:
        self._main_window.logout()
