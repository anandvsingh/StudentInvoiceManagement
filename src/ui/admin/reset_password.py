"""
Admin Reset Password dialog.
"""

import logging

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from src.services.auth_service import reset_password

logger = logging.getLogger(__name__)


class ResetPasswordDialog(QDialog):
    """Modal dialog for admin to reset their own password."""

    def __init__(self, user_id: int, parent=None) -> None:
        super().__init__(parent)
        self._user_id = user_id
        self.setWindowTitle("Reset Password")
        self.setMinimumWidth(350)
        self.setModal(True)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        layout.addWidget(QLabel("Current Password:"))
        self._current_pw = QLineEdit()
        self._current_pw.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self._current_pw)

        layout.addWidget(QLabel("New Password:"))
        self._new_pw = QLineEdit()
        self._new_pw.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self._new_pw)

        layout.addWidget(QLabel("Confirm New Password:"))
        self._confirm_pw = QLineEdit()
        self._confirm_pw.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self._confirm_pw)

        self._save_btn = QPushButton("Update Password")
        self._save_btn.setMinimumHeight(34)
        self._save_btn.setStyleSheet(
            "QPushButton { background-color: #0078d4; color: white; border: none; "
            "border-radius: 4px; font-weight: bold; }"
            "QPushButton:hover { background-color: #106ebe; }"
        )
        self._save_btn.clicked.connect(self._on_save)
        layout.addWidget(self._save_btn)

    def _on_save(self) -> None:
        current = self._current_pw.text()
        new = self._new_pw.text()
        confirm = self._confirm_pw.text()

        if not current or not new or not confirm:
            QMessageBox.warning(self, "Validation", "All fields are required.")
            return

        if new != confirm:
            QMessageBox.warning(self, "Validation", "New passwords do not match.")
            return

        try:
            reset_password(self._user_id, current, new)
            QMessageBox.information(self, "Success", "Password updated successfully.")
            logger.info("Admin password reset via UI", extra={"user_id": self._user_id})
            self.accept()
        except (ValueError, PermissionError) as e:
            QMessageBox.warning(self, "Error", str(e))
        except Exception:
            logger.exception("Password reset error")
            QMessageBox.critical(self, "Error", "An unexpected error occurred.")
