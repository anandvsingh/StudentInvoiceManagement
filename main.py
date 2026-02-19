"""
Student Invoice Management System — Application entry point.

Initialises logging, database, and launches the PySide6 GUI.
"""

import logging
import sys

from src.config import settings
from src.database.seed import init_db
from src.utils.logger import setup_logging

logger = logging.getLogger(__name__)


def main() -> None:
    # 1. Initialise structured logging
    setup_logging(
        log_dir=settings.LOG_DIR,
        log_file=settings.LOG_FILE,
        max_bytes=settings.LOG_MAX_BYTES,
        backup_count=settings.LOG_BACKUP_COUNT,
        retention_days=settings.LOG_RETENTION_DAYS,
        log_level=settings.LOG_LEVEL,
    )
    logger.info("Application starting", extra={"version": "1.0.0"})

    # 2. Initialise database (create tables + seed default admin)
    try:
        init_db()
        logger.info("Database initialised successfully")
    except Exception:
        logger.exception("Failed to initialise database")
        sys.exit(1)

    # 3. Launch PySide6 GUI
    try:
        import os

        from PySide6.QtWidgets import QApplication

        from src.ui.main_window import MainWindow

        app = QApplication(sys.argv)
        app.setApplicationName("AEPL Student Invoice Management System")
        app.setApplicationVersion("1.0.0")

        # Load QSS stylesheet
        if getattr(sys, "frozen", False):
            qss_path = os.path.join(sys._MEIPASS, "src", "ui", "style.qss")
        else:
            qss_path = os.path.join(os.path.dirname(__file__), "src", "ui", "style.qss")
        if os.path.isfile(qss_path):
            with open(qss_path, "r", encoding="utf-8") as f:
                app.setStyleSheet(f.read())
            logger.info("QSS stylesheet loaded")

        window = MainWindow()
        window.show()

        logger.info("GUI launched")
        sys.exit(app.exec())

    except Exception:
        logger.exception("Fatal error in GUI")
        sys.exit(1)


if __name__ == "__main__":
    main()
