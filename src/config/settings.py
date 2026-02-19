"""
Application settings — loads configuration.ini and exposes values as module-level constants.
Uses Python's built-in configparser.
"""

import configparser
import sys
from pathlib import Path


def _resolve_base_dir() -> Path:
    """Return the project root directory.

    When running from source, this is the repo root.
    When running as a PyInstaller bundle, this is the temp _MEIPASS dir
    (assets are bundled there), but user-editable files (configuration.ini,
    data/, logs/) live next to the .exe.
    """
    if getattr(sys, "frozen", False):
        # Running as PyInstaller .exe — user files sit next to the executable
        return Path(sys.executable).parent
    # Running from source
    return Path(__file__).resolve().parent.parent.parent


BASE_DIR = _resolve_base_dir()

# ---------------------------------------------------------------------------
# Load configuration.ini
# ---------------------------------------------------------------------------
_config = configparser.ConfigParser()
_config_path = BASE_DIR / "configuration.ini"

if not _config_path.exists():
    raise FileNotFoundError(
        f"configuration.ini not found at {_config_path}. "
        "Please ensure the file exists in the application directory."
    )

_config.read(str(_config_path), encoding="utf-8")

# ---------------------------------------------------------------------------
# Expose a raw configparser object for modules that need section access
# (e.g. logger.py reads [Logging] section directly)
# ---------------------------------------------------------------------------
raw_config = _config

# ---------------------------------------------------------------------------
# [Institute] section
# ---------------------------------------------------------------------------
INSTITUTE_NAME = _config.get("Institute", "name", fallback="Institute Name")
INSTITUTE_ADDRESS = _config.get("Institute", "address", fallback="")
INSTITUTE_PHONE = _config.get("Institute", "phone", fallback="")
INSTITUTE_WEBSITE = _config.get("Institute", "website", fallback="")
INSTITUTE_GSTIN = _config.get("Institute", "gstin", fallback="")
INSTITUTE_CLIENT_CODE = _config.get("Institute", "client_code", fallback="")

# ---------------------------------------------------------------------------
# [Images] section — resolve paths relative to BASE_DIR
# ---------------------------------------------------------------------------
LOGO_PATH = str(BASE_DIR / _config.get("Images", "logo_path", fallback="assets/logo.png"))
QR_IMAGE_PATH = str(BASE_DIR / _config.get("Images", "qr_image_path", fallback="assets/qr.png"))

# ---------------------------------------------------------------------------
# [Database] section
# ---------------------------------------------------------------------------
DB_PATH = str(BASE_DIR / _config.get("Database", "db_path", fallback="data/invoices.db"))

# ---------------------------------------------------------------------------
# [Logging] section
# ---------------------------------------------------------------------------
LOG_DIR = str(BASE_DIR / _config.get("Logging", "log_dir", fallback="logs"))
LOG_FILE = _config.get("Logging", "log_file", fallback="app.log")
LOG_MAX_BYTES = _config.getint("Logging", "max_bytes", fallback=2_097_152)
LOG_BACKUP_COUNT = _config.getint("Logging", "backup_count", fallback=10)
LOG_RETENTION_DAYS = _config.getint("Logging", "retention_days", fallback=30)
LOG_LEVEL = _config.get("Logging", "log_level", fallback="INFO")
