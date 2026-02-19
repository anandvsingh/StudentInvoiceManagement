"""
Login screen — username/password form with authentication.
"""

import logging

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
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

        # Fixed-width card container
        card_widget = QWidget()
        card_widget.setFixedWidth(400)
        card_widget.setStyleSheet(
            "QWidget#loginCard { background-color: #ffffff; border: 1px solid #d0d0d0; "
            "border-radius: 8px; padding: 32px; }"
        )
        card_widget.setObjectName("loginCard")

        card = QVBoxLayout(card_widget)
        card.setSpacing(14)
        card.setContentsMargins(32, 32, 32, 32)

        # Title
        title = QLabel("AEPL Student Invoice\nManagement System")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #1a1a1a; margin-bottom: 4px;")
        card.addWidget(title)

        subtitle = QLabel("Please log in to continue")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet("color: #666; margin-bottom: 12px; font-size: 12px;")
        card.addWidget(subtitle)

        # Username
        uname_label = QLabel("Username")
        uname_label.setStyleSheet("font-weight: bold; color: #333; font-size: 13px;")
        card.addWidget(uname_label)
        self._username = QLineEdit()
        self._username.setPlaceholderText("Enter username")
        self._username.setMinimumHeight(34)
        self._username.setStyleSheet(
            "QLineEdit { border: 1px solid #b0b0b0; border-radius: 4px; padding: 6px 10px; "
            "font-size: 14px; color: #1a1a1a; background-color: #ffffff; }"
            "QLineEdit:focus { border: 2px solid #0078d4; }"
        )
        card.addWidget(self._username)

        # Password
        pw_label = QLabel("Password")
        pw_label.setStyleSheet("font-weight: bold; color: #333; font-size: 13px;")
        card.addWidget(pw_label)
        self._password = QLineEdit()
        self._password.setPlaceholderText("Enter password")
        self._password.setEchoMode(QLineEdit.EchoMode.Password)
        self._password.setMinimumHeight(34)
        self._password.setStyleSheet(
            "QLineEdit { border: 1px solid #b0b0b0; border-radius: 4px; padding: 6px 10px; "
            "font-size: 14px; color: #1a1a1a; background-color: #ffffff; }"
            "QLineEdit:focus { border: 2px solid #0078d4; }"
        )
        card.addWidget(self._password)

        # Error label (hidden by default)
        self._error_label = QLabel("")
        self._error_label.setStyleSheet("color: red; font-size: 12px;")
        self._error_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._error_label.hide()
        card.addWidget(self._error_label)

        # Login button
        self._login_btn = QPushButton("Login")
        self._login_btn.setMinimumHeight(38)
        self._login_btn.setCursor(Qt.CursorShape.PointingHandCursor)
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

        outer.addWidget(card_widget, alignment=Qt.AlignmentFlag.AlignCenter)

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
