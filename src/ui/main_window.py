"""
Main application window — QMainWindow with QStackedWidget for screen navigation.
"""

import logging

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QMainWindow, QStackedWidget, QVBoxLayout, QWidget

from src.config.constants import ROLE_ADMIN
from src.database.models import User
from src.ui.login_screen import LoginScreen

logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    """Top-level window. Screens are swapped via a QStackedWidget."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("AEPL Student Invoice Management System")
        self.setMinimumSize(1024, 700)

        self._current_user: User | None = None

        # Central stacked widget
        self._stack = QStackedWidget()
        self.setCentralWidget(self._stack)

        # --- Screen 0: Login ---
        self._login_screen = LoginScreen()
        self._login_screen.login_success.connect(self._on_login_success)
        self._stack.addWidget(self._login_screen)

        # --- Screen 1: Admin Dashboard (placeholder until Phase 6) ---
        self._admin_dashboard: QWidget | None = None

        # --- Screen 2: Staff Main (placeholder until Phase 7) ---
        self._staff_main: QWidget | None = None

        # Start at login
        self.show_login()
        logger.info("MainWindow initialised")

    # ------------------------------------------------------------------
    # Navigation
    # ------------------------------------------------------------------
    def show_login(self) -> None:
        """Show the login screen and reset state."""
        self._current_user = None
        self._login_screen.clear()
        self._stack.setCurrentWidget(self._login_screen)

    def _on_login_success(self, user: User) -> None:
        """Route to the correct dashboard based on user role."""
        self._current_user = user
        if user.role == ROLE_ADMIN:
            self._show_admin_dashboard()
        else:
            self._show_staff_main()

    def _show_admin_dashboard(self) -> None:
        """Show the admin dashboard (lazy-loaded)."""
        if self._admin_dashboard is None:
            try:
                from src.ui.admin.dashboard import AdminDashboard
                self._admin_dashboard = AdminDashboard(
                    user=self._current_user, main_window=self
                )
                self._stack.addWidget(self._admin_dashboard)
            except ImportError:
                # Phase 6 not yet implemented — show placeholder
                self._admin_dashboard = self._placeholder("Admin Dashboard — coming in Phase 6")
                self._stack.addWidget(self._admin_dashboard)
        else:
            # Refresh data if dashboard has a refresh method
            if hasattr(self._admin_dashboard, "refresh"):
                self._admin_dashboard.refresh()
            if hasattr(self._admin_dashboard, "set_user"):
                self._admin_dashboard.set_user(self._current_user)

        self._stack.setCurrentWidget(self._admin_dashboard)
        logger.info("Navigated to Admin Dashboard", extra={"user": self._current_user.username})

    def _show_staff_main(self) -> None:
        """Show the staff main tabs (lazy-loaded)."""
        if self._staff_main is None:
            try:
                from src.ui.staff.staff_main import StaffMain
                self._staff_main = StaffMain(
                    user=self._current_user, main_window=self
                )
                self._stack.addWidget(self._staff_main)
            except ImportError:
                # Phase 7 not yet implemented — show placeholder
                self._staff_main = self._placeholder("Staff Main — coming in Phase 7")
                self._stack.addWidget(self._staff_main)
        else:
            if hasattr(self._staff_main, "set_user"):
                self._staff_main.set_user(self._current_user)

        self._stack.setCurrentWidget(self._staff_main)
        logger.info("Navigated to Staff Main", extra={"user": self._current_user.username})

    def logout(self) -> None:
        """Return to login screen."""
        logger.info("User logged out", extra={"user": getattr(self._current_user, "username", "?")})
        self.show_login()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _placeholder(text: str) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        label = QLabel(text)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setStyleSheet("font-size: 16px; color: #888;")
        layout.addWidget(label)
        return w
