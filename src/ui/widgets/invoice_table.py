"""
Reusable invoice table widget — QTableView with standard column setup.
"""

import logging
from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtGui import QStandardItem, QStandardItemModel
from PySide6.QtWidgets import QHeaderView, QTableView

from src.database.models import Invoice
from src.utils.formatters import format_currency, format_date

logger = logging.getLogger(__name__)

COLUMNS = [
    "Invoice #",
    "Date",
    "Student Name",
    "Course",
    "Fee",
    "GST",
    "Total",
    "Status",
    "Payment",
]


class InvoiceTableWidget(QTableView):
    """Sortable table that displays a list of invoices."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._model = QStandardItemModel()
        self._model.setHorizontalHeaderLabels(COLUMNS)
        self.setModel(self._model)

        # Appearance
        self.setAlternatingRowColors(True)
        self.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QTableView.SelectionMode.SingleSelection)
        self.setEditTriggers(QTableView.EditTrigger.NoEditTriggers)
        self.setSortingEnabled(True)
        self.verticalHeader().setVisible(False)

        header = self.horizontalHeader()
        header.setStretchLastSection(True)
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)  # Student Name stretches

    def load_invoices(self, invoices: list[Invoice]) -> None:
        """Populate the table with the given invoice list."""
        self._model.removeRows(0, self._model.rowCount())

        for inv in invoices:
            row = [
                QStandardItem(inv.invoice_number or ""),
                QStandardItem(format_date(inv.invoice_date)),
                QStandardItem(inv.student_name or ""),
                QStandardItem(inv.stream_and_course or ""),
                QStandardItem(format_currency(inv.total_fee or 0)),
                QStandardItem(format_currency(inv.gst_amount or 0)),
                QStandardItem(format_currency(inv.total_amount or 0)),
                QStandardItem(inv.status or ""),
                QStandardItem(inv.payment_mode or ""),
            ]
            # Store the invoice number in the first item's data for retrieval
            row[0].setData(inv.invoice_number, Qt.ItemDataRole.UserRole)

            # Colour-code status
            status = (inv.status or "").lower()
            if status == "refunded":
                row[7].setForeground(Qt.GlobalColor.red)
            elif status == "partial_refund":
                row[7].setForeground(Qt.GlobalColor.darkYellow)
            else:
                row[7].setForeground(Qt.GlobalColor.darkGreen)

            self._model.appendRow(row)

        logger.debug("Invoice table loaded", extra={"count": len(invoices)})

    def get_selected_invoice_number(self) -> str | None:
        """Return the invoice_number of the selected row, or None."""
        indexes = self.selectionModel().selectedRows()
        if not indexes:
            return None
        item = self._model.item(indexes[0].row(), 0)
        return item.data(Qt.ItemDataRole.UserRole) if item else None
