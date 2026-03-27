"""
Staff — Create Invoice screen.

Scrollable form with student details, course details, dynamic fee table with
auto-GST calculation, payment section, installment section, and
'Save & Generate PDF' button.
"""

import logging
import os
from datetime import date

from PySide6.QtCore import QDate, Qt
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from src.config.constants import GST_RATE
from src.config.settings import BASE_DIR
from src.database.models import User
from src.services.invoice_service import create_invoice, get_invoice_by_number
from src.services.pdf_service import generate_invoice_pdf
from src.utils.formatters import format_currency

logger = logging.getLogger(__name__)

PAYMENT_MODES = ["Cash", "Cheque", "Online / NEFT / RTGS", "Demand Draft", "UPI"]


class CreateInvoiceWidget(QWidget):
    """Scrollable invoice-creation form for staff users."""

    def __init__(self, user: User, parent=None) -> None:
        super().__init__(parent)
        self._user = user
        self._build_ui()

    def set_user(self, user: User) -> None:
        self._user = user

    # ------------------------------------------------------------------
    # UI Construction
    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        container = QWidget()
        layout = QVBoxLayout(container)

        # ---- Student Details ----
        student_grp = QGroupBox("Student Details")
        sf = QFormLayout(student_grp)
        self._student_name = QLineEdit()
        self._father_name = QLineEdit()
        self._mother_name = QLineEdit()
        self._form_number = QLineEdit()
        sf.addRow("Student Name *:", self._student_name)
        sf.addRow("Father's Name:", self._father_name)
        sf.addRow("Mother's Name:", self._mother_name)
        sf.addRow("Form / Reg No:", self._form_number)
        layout.addWidget(student_grp)

        # ---- Course Details ----
        course_grp = QGroupBox("Course Details")
        cf = QFormLayout(course_grp)
        self._stream_course = QLineEdit()
        self._course_code = QLineEdit()
        self._center = QLineEdit()
        self._academic_session = QLineEdit()
        self._class_start_date = QDateEdit()
        self._class_start_date.setCalendarPopup(True)
        self._class_start_date.setDate(QDate.currentDate())
        cf.addRow("Stream & Course:", self._stream_course)
        cf.addRow("Course Code:", self._course_code)
        cf.addRow("Center:", self._center)
        cf.addRow("Academic Session:", self._academic_session)
        cf.addRow("Class Start Date:", self._class_start_date)
        layout.addWidget(course_grp)

        # ---- Fee Items (dynamic table) ----
        fee_grp = QGroupBox("Fee Breakdown")
        fee_layout = QVBoxLayout(fee_grp)

        fee_btn_row = QHBoxLayout()
        add_fee_btn = QPushButton("+ Add Fee Item")
        add_fee_btn.clicked.connect(self._add_fee_row)
        remove_fee_btn = QPushButton("− Remove Selected")
        remove_fee_btn.clicked.connect(self._remove_fee_row)
        fee_btn_row.addWidget(add_fee_btn)
        fee_btn_row.addWidget(remove_fee_btn)
        fee_btn_row.addStretch()

        self._apply_gst_cb = QCheckBox(f"Apply GST ({GST_RATE}%)")
        self._apply_gst_cb.setChecked(True)
        self._apply_gst_cb.stateChanged.connect(self._recalc_fee_row)
        fee_btn_row.addWidget(self._apply_gst_cb)

        fee_layout.addLayout(fee_btn_row)

        self._fee_table = QTableWidget(0, 4)
        self._fee_table.setHorizontalHeaderLabels(["Description", "Fee (₹)", "GST (₹)", "Total (₹)"])
        header = self._fee_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for col in (1, 2, 3):
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        self._fee_table.setMinimumHeight(120)
        fee_layout.addWidget(self._fee_table)

        self._fee_summary = QLabel("Total: ₹0.00  |  GST: ₹0.00  |  Grand Total: ₹0.00")
        self._fee_summary.setStyleSheet("font-weight: bold; padding: 4px;")
        fee_layout.addWidget(self._fee_summary)

        layout.addWidget(fee_grp)

        # Add one default fee row
        self._add_fee_row()

        # ---- Payment ----
        pay_grp = QGroupBox("Payment Details")
        pf = QFormLayout(pay_grp)
        self._payment_mode = QComboBox()
        self._payment_mode.addItems(PAYMENT_MODES)
        self._bank_name = QLineEdit()
        self._cheque_txn = QLineEdit()
        pf.addRow("Payment Mode:", self._payment_mode)
        pf.addRow("Bank Name:", self._bank_name)
        pf.addRow("Cheque / Txn No:", self._cheque_txn)
        layout.addWidget(pay_grp)

        # ---- Installments (dynamic table) ----
        inst_grp = QGroupBox("Installments (optional)")
        inst_layout = QVBoxLayout(inst_grp)

        inst_btn_row = QHBoxLayout()
        add_inst_btn = QPushButton("+ Add Installment")
        add_inst_btn.clicked.connect(self._add_inst_row)
        remove_inst_btn = QPushButton("− Remove Selected")
        remove_inst_btn.clicked.connect(self._remove_inst_row)
        inst_btn_row.addWidget(add_inst_btn)
        inst_btn_row.addWidget(remove_inst_btn)
        inst_btn_row.addStretch()
        inst_layout.addLayout(inst_btn_row)

        self._inst_table = QTableWidget(0, 3)
        self._inst_table.setHorizontalHeaderLabels(["Description", "Amount (₹)", "Due Date"])
        inst_header = self._inst_table.horizontalHeader()
        inst_header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for col in (1, 2):
            inst_header.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        self._inst_table.setMinimumHeight(100)
        inst_layout.addWidget(self._inst_table)

        layout.addWidget(inst_grp)

        # ---- Remarks ----
        remarks_grp = QGroupBox("Remarks")
        remarks_layout = QVBoxLayout(remarks_grp)
        self._remarks = QTextEdit()
        self._remarks.setMaximumHeight(60)
        remarks_layout.addWidget(self._remarks)
        layout.addWidget(remarks_grp)

        # ---- Save button ----
        btn_row = QHBoxLayout()
        btn_row.addStretch()

        self._save_btn = QPushButton("  Save & Generate PDF  ")
        self._save_btn.setStyleSheet(
            "background-color: #0078d4; color: white; border: none; "
            "border-radius: 4px; padding: 10px 24px; font-size: 14px; font-weight: bold;"
        )
        self._save_btn.clicked.connect(self._on_save)
        btn_row.addWidget(self._save_btn)

        clear_btn = QPushButton("Clear Form")
        clear_btn.clicked.connect(self.clear_form)
        btn_row.addWidget(clear_btn)

        btn_row.addStretch()
        layout.addLayout(btn_row)

        layout.addStretch()
        scroll.setWidget(container)
        outer.addWidget(scroll)

    # ------------------------------------------------------------------
    # Fee table helpers
    # ------------------------------------------------------------------
    def _add_fee_row(self) -> None:
        row = self._fee_table.rowCount()
        self._fee_table.insertRow(row)

        desc = QLineEdit()
        desc.setPlaceholderText("e.g. Tuition Fee")
        self._fee_table.setCellWidget(row, 0, desc)

        fee_input = QLineEdit()
        fee_input.setPlaceholderText("0.00")
        fee_input.textChanged.connect(self._recalc_fee_row)
        self._fee_table.setCellWidget(row, 1, fee_input)

        gst_label = QLabel("0.00")
        gst_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self._fee_table.setCellWidget(row, 2, gst_label)

        total_label = QLabel("0.00")
        total_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self._fee_table.setCellWidget(row, 3, total_label)

    def _remove_fee_row(self) -> None:
        row = self._fee_table.currentRow()
        if row >= 0:
            self._fee_table.removeRow(row)
            self._update_fee_summary()

    def _recalc_fee_row(self) -> None:
        """Recalculate GST and total for each fee row, then update summary."""
        apply_gst = self._apply_gst_cb.isChecked()
        for row in range(self._fee_table.rowCount()):
            fee_widget = self._fee_table.cellWidget(row, 1)
            gst_widget = self._fee_table.cellWidget(row, 2)
            total_widget = self._fee_table.cellWidget(row, 3)
            if not fee_widget:
                continue

            try:
                fee = float(fee_widget.text())
            except ValueError:
                fee = 0.0

            gst = round(fee * GST_RATE / 100, 2) if apply_gst else 0.0
            total = round(fee + gst, 2)

            gst_widget.setText(f"{gst:,.2f}")
            total_widget.setText(f"{total:,.2f}")

        self._update_fee_summary()

    def _update_fee_summary(self) -> None:
        apply_gst = self._apply_gst_cb.isChecked()
        total_fee = 0.0
        total_gst = 0.0
        for row in range(self._fee_table.rowCount()):
            fee_widget = self._fee_table.cellWidget(row, 1)
            if not fee_widget:
                continue
            try:
                fee = float(fee_widget.text())
            except (ValueError, AttributeError):
                fee = 0.0
            gst = round(fee * GST_RATE / 100, 2) if apply_gst else 0.0
            total_fee += fee
            total_gst += gst

        grand = round(total_fee + total_gst, 2)
        gst_label = f"GST ({GST_RATE}%)" if apply_gst else "GST (N/A)"
        self._fee_summary.setText(
            f"Total Fee: {format_currency(total_fee)}  |  "
            f"{gst_label}: {format_currency(total_gst)}  |  "
            f"Grand Total: {format_currency(grand)}"
        )

    # ------------------------------------------------------------------
    # Installment table helpers
    # ------------------------------------------------------------------
    def _add_inst_row(self) -> None:
        row = self._inst_table.rowCount()
        self._inst_table.insertRow(row)

        desc = QLineEdit()
        desc.setPlaceholderText(f"Installment {row + 1}")
        self._inst_table.setCellWidget(row, 0, desc)

        amt = QLineEdit()
        amt.setPlaceholderText("0.00")
        self._inst_table.setCellWidget(row, 1, amt)

        due = QDateEdit()
        due.setCalendarPopup(True)
        due.setDate(QDate.currentDate())
        self._inst_table.setCellWidget(row, 2, due)

    def _remove_inst_row(self) -> None:
        row = self._inst_table.currentRow()
        if row >= 0:
            self._inst_table.removeRow(row)

    # ------------------------------------------------------------------
    # Save
    # ------------------------------------------------------------------
    def _on_save(self) -> None:
        """Validate, create invoice, generate PDF, and show success message."""
        # --- Validate ---
        student_name = self._student_name.text().strip()
        if not student_name:
            QMessageBox.warning(self, "Validation", "Student Name is required.")
            self._student_name.setFocus()
            return

        # Collect fee items
        fee_items: list[dict] = []
        for row in range(self._fee_table.rowCount()):
            desc_w = self._fee_table.cellWidget(row, 0)
            fee_w = self._fee_table.cellWidget(row, 1)
            if not desc_w or not fee_w:
                continue
            desc_text = desc_w.text().strip()
            try:
                fee_val = float(fee_w.text())
            except (ValueError, AttributeError):
                fee_val = 0.0
            if desc_text and fee_val > 0:
                fee_items.append({"description": desc_text, "fee_amount": fee_val})

        if not fee_items:
            QMessageBox.warning(self, "Validation", "At least one fee item with a positive amount is required.")
            return

        # Collect installments
        installments: list[dict] = []
        for row in range(self._inst_table.rowCount()):
            desc_w = self._inst_table.cellWidget(row, 0)
            amt_w = self._inst_table.cellWidget(row, 1)
            due_w = self._inst_table.cellWidget(row, 2)
            if not desc_w or not amt_w or not due_w:
                continue
            desc_text = desc_w.text().strip() or f"Installment {row + 1}"
            try:
                amt_val = float(amt_w.text())
            except (ValueError, AttributeError):
                amt_val = 0.0
            if amt_val > 0:
                installments.append({
                    "description": desc_text,
                    "due_amount": amt_val,
                    "due_date": due_w.date().toPython(),
                })

        data = {
            "student_name": student_name,
            "father_name": self._father_name.text().strip() or None,
            "mother_name": self._mother_name.text().strip() or None,
            "form_number": self._form_number.text().strip() or None,
            "stream_and_course": self._stream_course.text().strip() or None,
            "course_code": self._course_code.text().strip() or None,
            "center": self._center.text().strip() or None,
            "academic_session": self._academic_session.text().strip() or None,
            "class_start_date": self._class_start_date.date().toPython(),
            "payment_mode": self._payment_mode.currentText(),
            "bank_name": self._bank_name.text().strip() or None,
            "cheque_txn_no": self._cheque_txn.text().strip() or None,
            "remarks": self._remarks.toPlainText().strip() or None,
        }

        try:
            invoice = create_invoice(
                data=data,
                fee_items=fee_items,
                installments=installments or None,
                user_id=self._user.id,
                apply_gst=self._apply_gst_cb.isChecked(),
            )
        except Exception as exc:
            logger.exception("Failed to create invoice")
            QMessageBox.critical(self, "Error", f"Failed to save invoice:\n{exc}")
            return

        # Re-fetch with eager loading so refunds relationship is accessible
        invoice = get_invoice_by_number(invoice.invoice_number)

        # Generate PDF
        pdf_dir = os.path.join(str(BASE_DIR), "data", "pdfs")
        pdf_path = os.path.join(pdf_dir, f"{invoice.invoice_number}.pdf")
        try:
            generate_invoice_pdf(invoice, pdf_path)
        except Exception:
            logger.exception("PDF generation failed")
            QMessageBox.warning(
                self, "Warning",
                f"Invoice {invoice.invoice_number} saved, but PDF generation failed."
            )
            return

        reply = QMessageBox.information(
            self, "Invoice Created",
            f"Invoice {invoice.invoice_number} created successfully!\n"
            f"Total: {format_currency(invoice.total_amount)}\n\n"
            "Open the PDF now?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            from PySide6.QtCore import QUrl
            QDesktopServices.openUrl(QUrl.fromLocalFile(pdf_path))

        self.clear_form()

    # ------------------------------------------------------------------
    # Clear
    # ------------------------------------------------------------------
    def clear_form(self) -> None:
        """Reset all form fields."""
        self._student_name.clear()
        self._father_name.clear()
        self._mother_name.clear()
        self._form_number.clear()
        self._stream_course.clear()
        self._course_code.clear()
        self._center.clear()
        self._academic_session.clear()
        self._class_start_date.setDate(QDate.currentDate())

        # Reset fee table to one empty row
        self._apply_gst_cb.setChecked(True)
        self._fee_table.setRowCount(0)
        self._add_fee_row()
        self._update_fee_summary()

        # Clear installments
        self._inst_table.setRowCount(0)

        self._payment_mode.setCurrentIndex(0)
        self._bank_name.clear()
        self._cheque_txn.clear()
        self._remarks.clear()
