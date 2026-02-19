"""
Staff — Create Refund screen.

Invoice lookup by number → displays invoice summary → refund form →
process button that calls refund_service.
"""

import logging

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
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

from src.database.models import Invoice, User
from src.services.invoice_service import get_invoice_by_number
from src.services.refund_service import create_refund
from src.utils.formatters import format_currency, format_date

logger = logging.getLogger(__name__)

REFUND_TYPES = ["First Refund", "Last Refund"]
REFUND_MODES = ["Cash", "Cheque", "Online / NEFT / RTGS", "Demand Draft", "UPI"]


class CreateRefundWidget(QWidget):
    """Refund creation form for staff users."""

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

        # ---- Invoice summary ----
        self._summary_grp = QGroupBox("Invoice Summary")
        summary_layout = QVBoxLayout(self._summary_grp)
        self._summary_label = QLabel("No invoice loaded.")
        self._summary_label.setWordWrap(True)
        self._summary_label.setTextFormat(Qt.TextFormat.RichText)
        summary_layout.addWidget(self._summary_label)
        layout.addWidget(self._summary_grp)

        # ---- Refund form ----
        refund_grp = QGroupBox("Refund Details")
        rf = QFormLayout(refund_grp)

        self._refund_type = QComboBox()
        self._refund_type.addItems(REFUND_TYPES)
        rf.addRow("Refund Type:", self._refund_type)

        self._refund_amount = QLineEdit()
        self._refund_amount.setPlaceholderText("0.00")
        rf.addRow("Refund Amount (₹):", self._refund_amount)

        self._deductible_amount = QLineEdit()
        self._deductible_amount.setPlaceholderText("0.00")
        rf.addRow("Deductible Amount (₹):", self._deductible_amount)

        self._refund_mode = QComboBox()
        self._refund_mode.addItems(REFUND_MODES)
        rf.addRow("Refund Mode:", self._refund_mode)

        self._reason = QTextEdit()
        self._reason.setMaximumHeight(60)
        rf.addRow("Reason:", self._reason)

        layout.addWidget(refund_grp)

        # ---- Buttons ----
        btn_row = QHBoxLayout()
        btn_row.addStretch()

        self._process_btn = QPushButton("  Process Refund  ")
        self._process_btn.setStyleSheet(
            "background-color: #d83b01; color: white; border: none; "
            "border-radius: 4px; padding: 10px 24px; font-size: 14px; font-weight: bold;"
        )
        self._process_btn.setEnabled(False)
        self._process_btn.clicked.connect(self._on_process)
        btn_row.addWidget(self._process_btn)

        clear_btn = QPushButton("Clear")
        clear_btn.clicked.connect(self.clear_form)
        btn_row.addWidget(clear_btn)

        btn_row.addStretch()
        layout.addLayout(btn_row)

        layout.addStretch()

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
            self._summary_label.setText(f"<b style='color:red;'>Invoice '{inv_num}' not found.</b>")
            self._process_btn.setEnabled(False)
            return

        self._invoice = invoice

        # Compute already-refunded total
        refunded = sum(r.refund_amount for r in invoice.refunds)

        html = (
            f"<b>{invoice.invoice_number}</b> — {invoice.student_name}<br>"
            f"Date: {format_date(invoice.invoice_date)}&nbsp;&nbsp;"
            f"Status: <b>{invoice.status}</b><br>"
            f"Total Amount: {format_currency(invoice.total_amount)}&nbsp;&nbsp;"
            f"Already Refunded: {format_currency(refunded)}&nbsp;&nbsp;"
            f"Remaining: {format_currency(invoice.total_amount - refunded)}"
        )
        self._summary_label.setText(html)

        is_refundable = invoice.status != "refunded"
        self._process_btn.setEnabled(is_refundable)
        if not is_refundable:
            QMessageBox.information(self, "Info", "This invoice has already been fully refunded.")

    # ------------------------------------------------------------------
    # Process
    # ------------------------------------------------------------------
    def _on_process(self) -> None:
        if self._invoice is None:
            return

        amt_text = self._refund_amount.text().strip()
        try:
            refund_amt = float(amt_text)
        except ValueError:
            QMessageBox.warning(self, "Validation", "Please enter a valid refund amount.")
            self._refund_amount.setFocus()
            return

        if refund_amt <= 0:
            QMessageBox.warning(self, "Validation", "Refund amount must be positive.")
            return

        ded_text = self._deductible_amount.text().strip()
        try:
            deductible = float(ded_text) if ded_text else 0.0
        except ValueError:
            deductible = 0.0

        # Confirm
        reply = QMessageBox.question(
            self, "Confirm Refund",
            f"Process refund of {format_currency(refund_amt)} against "
            f"{self._invoice.invoice_number}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        data = {
            "refund_type": self._refund_type.currentText(),
            "refund_amount": refund_amt,
            "deductible_amount": deductible,
            "refund_mode": self._refund_mode.currentText(),
            "reason": self._reason.toPlainText().strip() or None,
        }

        try:
            refund = create_refund(
                invoice_id=self._invoice.id,
                data=data,
                user_id=self._user.id,
            )
        except ValueError as ve:
            QMessageBox.warning(self, "Refund Error", str(ve))
            return
        except Exception:
            logger.exception("Failed to process refund")
            QMessageBox.critical(self, "Error", "An unexpected error occurred.")
            return

        QMessageBox.information(
            self, "Refund Processed",
            f"Refund {refund.refund_number} created successfully!\n"
            f"Amount: {format_currency(refund.refund_amount)}",
        )
        self.clear_form()

    # ------------------------------------------------------------------
    # Clear
    # ------------------------------------------------------------------
    def clear_form(self) -> None:
        self._invoice = None
        self._inv_number_input.clear()
        self._summary_label.setText("No invoice loaded.")
        self._refund_amount.clear()
        self._deductible_amount.clear()
        self._refund_type.setCurrentIndex(0)
        self._refund_mode.setCurrentIndex(0)
        self._reason.clear()
        self._process_btn.setEnabled(False)
