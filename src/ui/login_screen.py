"""
Login screen — username/password form with authentication.
"""

import logging

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from src.database.models import User
from src.services.auth_service import authenticate

logger = logging.getLogger(__name__)


class LoginScreen(QWidget):
    """Login form that emits *login_success* with the authenticated User."""

    login_success = Signal(object)  # emits User

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._build_ui()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Card-like container
        card = QVBoxLayout()
        card.setSpacing(12)

        # Title
        title = QLabel("Student Invoice Management")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 20px; font-weight: bold; margin-bottom: 10px;")
        card.addWidget(title)

        subtitle = QLabel("Please log in to continue")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet("color: #666; margin-bottom: 16px;")
        card.addWidget(subtitle)

        # Username
        card.addWidget(QLabel("Username"))
        self._username = QLineEdit()
        self._username.setPlaceholderText("Enter username")
        self._username.setMinimumWidth(300)
        card.addWidget(self._username)

        # Password
        card.addWidget(QLabel("Password"))
        self._password = QLineEdit()
        self._password.setPlaceholderText("Enter password")
        self._password.setEchoMode(QLineEdit.EchoMode.Password)
        card.addWidget(self._password)

        # Error label (hidden by default)
        self._error_label = QLabel("")
        self._error_label.setStyleSheet("color: red; font-size: 12px;")
        self._error_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._error_label.hide()
        card.addWidget(self._error_label)

        # Login button
        self._login_btn = QPushButton("Login")
        self._login_btn.setMinimumHeight(36)
        self._login_btn.setStyleSheet(
            "QPushButton { background-color: #0078d4; color: white; border: none; "
            "border-radius: 4px; font-size: 14px; font-weight: bold; }"
            "QPushButton:hover { background-color: #106ebe; }"
            "QPushButton:pressed { background-color: #005a9e; }"
        )
        self._login_btn.clicked.connect(self._on_login)
        card.addWidget(self._login_btn)

        # Press Enter to login
        self._password.returnPressed.connect(self._on_login)
        self._username.returnPressed.connect(lambda: self._password.setFocus())

        outer.addLayout(card)

    # ------------------------------------------------------------------
    # Handlers
    # ------------------------------------------------------------------
    def _on_login(self) -> None:
        username = self._username.text().strip()
        password = self._password.text()

        if not username or not password:
            self._show_error("Please enter both username and password.")
            return

        user = authenticate(username, password)
        if user is None:
            self._show_error("Invalid username or password.")
            return

        logger.info("UI: Login successful", extra={"username": user.username, "role": user.role})
        self._error_label.hide()
        self.login_success.emit(user)

    def _show_error(self, msg: str) -> None:
        self._error_label.setText(msg)
        self._error_label.show()

    # ------------------------------------------------------------------
    # Public helpers
    # ------------------------------------------------------------------
    def clear(self) -> None:
        """Reset the form fields."""
        self._username.clear()
        self._password.clear()
        self._error_label.hide()
        self._username.setFocus()
