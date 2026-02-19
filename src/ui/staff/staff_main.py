"""
Staff Main — QTabWidget container for the three staff screens:
  Tab 1: Create Invoice
  Tab 2: Create Refund
  Tab 3: Print Invoice
Plus a top bar with user info and Logout button.
"""

import logging

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from src.database.models import User
from src.ui.staff.create_invoice import CreateInvoiceWidget
from src.ui.staff.create_refund import CreateRefundWidget
from src.ui.staff.print_invoice import PrintInvoiceWidget

logger = logging.getLogger(__name__)


class StaffMain(QWidget):
    """Staff-facing container with tabbed navigation."""

    def __init__(self, user: User, main_window, parent=None) -> None:
        super().__init__(parent)
        self._user = user
        self._main_window = main_window
        self._build_ui()

    def set_user(self, user: User) -> None:
        self._user = user
        self._user_label.setText(f"Logged in as: {user.full_name} ({user.role})")
        self._create_invoice.set_user(user)
        self._create_refund.set_user(user)
        self._print_invoice.set_user(user)

    # ------------------------------------------------------------------
    # UI
    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        # ---- Top bar ----
        top_bar = QHBoxLayout()
        title = QLabel("Staff Portal")
        title.setStyleSheet("font-size: 18px; font-weight: bold;")
        top_bar.addWidget(title)

        top_bar.addStretch()

        self._user_label = QLabel(f"Logged in as: {self._user.full_name} ({self._user.role})")
        top_bar.addWidget(self._user_label)

        logout_btn = QPushButton("Logout")
        logout_btn.setStyleSheet("color: red; font-weight: bold;")
        logout_btn.clicked.connect(self._on_logout)
        top_bar.addWidget(logout_btn)

        layout.addLayout(top_bar)

        # ---- Tabs ----
        tabs = QTabWidget()
        tabs.setTabPosition(QTabWidget.TabPosition.North)

        self._create_invoice = CreateInvoiceWidget(user=self._user)
        tabs.addTab(self._create_invoice, "📝 Create Invoice")

        self._create_refund = CreateRefundWidget(user=self._user)
        tabs.addTab(self._create_refund, "💰 Create Refund")

        self._print_invoice = PrintInvoiceWidget(user=self._user)
        tabs.addTab(self._print_invoice, "🖨️ Print Invoice")

        layout.addWidget(tabs)

    # ------------------------------------------------------------------
    # Handlers
    # ------------------------------------------------------------------
    def _on_logout(self) -> None:
        self._main_window.logout()
