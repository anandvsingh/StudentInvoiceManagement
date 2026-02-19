"""
Structured JSON logging setup — OpenTelemetry-compatible.

- File-based with RotatingFileHandler (2 MB rollover by default)
- Auto-deletes log files older than retention_days on startup
- JSON format: { timestamp, severity, body, module, funcName, lineno, ... }
"""

import logging
from datetime import datetime, timedelta
from logging.handlers import RotatingFileHandler
from pathlib import Path

from pythonjsonlogger.json import JsonFormatter

from src.config.constants import APP_NAME, APP_VERSION

logger = logging.getLogger(__name__)


def _cleanup_old_logs(log_dir: str, retention_days: int) -> None:
    """Delete log files older than *retention_days*."""
    cutoff = datetime.now() - timedelta(days=retention_days)
    log_path = Path(log_dir)
    if not log_path.exists():
        return
    for log_file in log_path.glob("*.log*"):
        try:
            if log_file.stat().st_mtime < cutoff.timestamp():
                log_file.unlink()
        except OSError:
            pass  # file in use or already deleted


def setup_logging(
    log_dir: str,
    log_file: str,
    max_bytes: int,
    backup_count: int,
    retention_days: int,
    log_level: str,
) -> None:
    """Initialise structured JSON file logging.

    Parameters are typically sourced from ``configuration.ini`` via
    ``src.config.settings``.
    """
    log_dir_path = Path(log_dir)
    log_dir_path.mkdir(parents=True, exist_ok=True)

    # Purge stale log files before adding the handler
    _cleanup_old_logs(log_dir, retention_days)

    # Rotating file handler
    handler = RotatingFileHandler(
        filename=str(log_dir_path / log_file),
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding="utf-8",
    )

    # JSON formatter following OTel semantic conventions
    formatter = JsonFormatter(
        fmt=(
            "%(asctime)s %(levelname)s %(name)s %(module)s "
            "%(funcName)s %(lineno)d %(message)s"
        ),
        rename_fields={
            "asctime": "timestamp",
            "levelname": "severity",
            "message": "body",
        },
        datefmt="%Y-%m-%dT%H:%M:%S",
        static_fields={
            "service.name": APP_NAME,
            "service.version": APP_VERSION,
        },
    )
    handler.setFormatter(formatter)

    # Configure root logger
    root = logging.getLogger()
    root.setLevel(log_level.upper())
    root.addHandler(handler)

    # Also log to stderr during development (won't show in --windowed exe)
    console = logging.StreamHandler()
    console.setLevel(log_level.upper())
    console_fmt = logging.Formatter(
        "%(asctime)s [%(levelname)-8s] %(name)s — %(message)s",
        datefmt="%H:%M:%S",
    )
    console.setFormatter(console_fmt)
    root.addHandler(console)

    logging.getLogger(__name__).info(
        "Logging initialised",
        extra={"log_dir": log_dir, "log_level": log_level},
    )
