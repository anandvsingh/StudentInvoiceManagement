"""
Database encryption key management.

Generates a random 256-bit key on first run and stores it in a file next to the
database.  Subsequent runs read the key from disk.

The key is used as the SQLCipher passphrase (hex-encoded).
"""

import logging
import secrets
from pathlib import Path

logger = logging.getLogger(__name__)

_KEY_FILENAME = ".db_key"


def _key_path(db_path: str) -> Path:
    """Return the path to the key file, stored alongside the database."""
    return Path(db_path).parent / _KEY_FILENAME


def get_or_create_key(db_path: str) -> str:
    """Return the hex-encoded encryption key, creating one if it doesn't exist."""
    kp = _key_path(db_path)
    if kp.exists():
        key = kp.read_text(encoding="utf-8").strip()
        logger.info("Encryption key loaded", extra={"key_path": str(kp)})
        return key

    # First run — generate a new 256-bit key
    key = secrets.token_hex(32)  # 64 hex chars = 256 bits
    kp.parent.mkdir(parents=True, exist_ok=True)
    kp.write_text(key, encoding="utf-8")
    logger.info("New encryption key generated", extra={"key_path": str(kp)})
    return key
