"""
Database initialisation & seeding.

- Creates all tables if they don't exist.
- Seeds a default admin user on first run.
"""

import logging

import bcrypt

from src.config.constants import (
    DEFAULT_ADMIN_FULLNAME,
    DEFAULT_ADMIN_PASSWORD,
    DEFAULT_ADMIN_USERNAME,
    ROLE_ADMIN,
    ROLE_STAFF,
)
from src.database.connection import get_engine, get_session
from src.database.models import Base, User

logger = logging.getLogger(__name__)


def init_db() -> None:
    """Create all tables and seed the default admin user."""
    engine = get_engine()

    # Create tables
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created / verified")

    # Seed default admin if not present
    with get_session() as session:
        existing = (
            session.query(User)
            .filter_by(username=DEFAULT_ADMIN_USERNAME)
            .first()
        )
        if existing is None:
            hashed = bcrypt.hashpw(
                DEFAULT_ADMIN_PASSWORD.encode("utf-8"),
                bcrypt.gensalt(),
            ).decode("utf-8")

            admin = User(
                username=DEFAULT_ADMIN_USERNAME,
                password_hash=hashed,
                role=ROLE_ADMIN,
                full_name=DEFAULT_ADMIN_FULLNAME,
            )
            session.add(admin)
            logger.info(
                "Default admin user seeded",
                extra={"username": DEFAULT_ADMIN_USERNAME},
            )
        else:
            logger.info("Default admin user already exists — skipping seed")

        # Seed default staff user if not present
        staff_existing = (
            session.query(User)
            .filter_by(username="staff")
            .first()
        )
        if staff_existing is None:
            hashed = bcrypt.hashpw(
                "staff123".encode("utf-8"),
                bcrypt.gensalt(),
            ).decode("utf-8")

            staff = User(
                username="staff",
                password_hash=hashed,
                role=ROLE_STAFF,
                full_name="Default Staff User",
            )
            session.add(staff)
            logger.info("Default staff user seeded", extra={"username": "staff"})
        else:
            logger.info("Default staff user already exists — skipping seed")
