"""
Encrypted SQLite connection via SQLCipher.

Provides:
- ``get_engine()``  — singleton SQLAlchemy engine
- ``get_session()`` — context-manager that yields a scoped Session
"""

import logging
from contextlib import contextmanager
from pathlib import Path
from typing import Generator

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from src.config.settings import DB_PATH
from src.utils.encryption import get_or_create_key

logger = logging.getLogger(__name__)

_engine: Engine | None = None
_SessionFactory: sessionmaker | None = None


def get_engine() -> Engine:
    """Return (or create) the singleton encrypted SQLAlchemy engine."""
    global _engine
    if _engine is not None:
        return _engine

    # Ensure the data directory exists
    db_dir = Path(DB_PATH).parent
    db_dir.mkdir(parents=True, exist_ok=True)

    key = get_or_create_key(DB_PATH)

    # sqlcipher3 registers itself as the "sqlite" DBAPI when imported,
    # so we use the standard sqlite:/// URL scheme.
    try:
        import sqlcipher3  # noqa: F401 — side-effect: registers DBAPI

        _engine = create_engine(
            f"sqlite:///{DB_PATH}",
            module=sqlcipher3.dbapi2,
            echo=False,
        )

        @event.listens_for(_engine, "connect")
        def _set_cipher_key(dbapi_conn, connection_record):
            cursor = dbapi_conn.cursor()
            cursor.execute(f"PRAGMA key='{key}'")
            cursor.close()

        logger.info(
            "Database engine created (SQLCipher)",
            extra={"db_path": DB_PATH},
        )

    except ImportError:
        # Fallback: plain SQLite (for development on machines without sqlcipher3)
        logger.warning(
            "sqlcipher3 not available — using UNENCRYPTED SQLite. "
            "Install sqlcipher3 for production use.",
            extra={"db_path": DB_PATH},
        )
        _engine = create_engine(f"sqlite:///{DB_PATH}", echo=False)

    return _engine


def _get_session_factory() -> sessionmaker:
    global _SessionFactory
    if _SessionFactory is None:
        _SessionFactory = sessionmaker(bind=get_engine())
    return _SessionFactory


@contextmanager
def get_session() -> Generator[Session, None, None]:
    """Yield a SQLAlchemy Session; auto-commits on success, rolls back on error."""
    session = _get_session_factory()()
    try:
        yield session
        session.commit()
        logger.debug("DB session committed")
    except Exception:
        session.rollback()
        logger.exception("DB session rolled back due to error")
        raise
    finally:
        session.close()
