"""
Authentication service — login, password hashing, password reset.
"""

import logging

import bcrypt

from src.config.constants import MIN_PASSWORD_LENGTH, ROLE_ADMIN
from src.database.connection import get_session
from src.database.models import User

logger = logging.getLogger(__name__)


def hash_password(plain: str) -> str:
    """Return a bcrypt hash of *plain*."""
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def _verify_password(plain: str, hashed: str) -> bool:
    """Check *plain* against a bcrypt *hashed* value."""
    return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))


def authenticate(username: str, password: str) -> User | None:
    """Validate credentials and return the User, or None on failure.

    The returned User is *detached* (session closed), so access its
    attributes immediately or merge it into a new session.
    """
    with get_session() as session:
        user = (
            session.query(User)
            .filter_by(username=username, is_active=True)
            .first()
        )
        if user is None:
            logger.warning("Login failed — unknown user", extra={"username": username})
            return None

        if not _verify_password(password, user.password_hash):
            logger.warning(
                "Login failed — wrong password",
                extra={"username": username, "user_id": user.id},
            )
            return None

        # Eagerly read attributes before session closes
        _ = user.id, user.username, user.role, user.full_name, user.is_active
        logger.info(
            "Login successful",
            extra={"username": user.username, "role": user.role, "user_id": user.id},
        )

        # Expunge so the object can be used outside the session
        session.expunge(user)
        return user


def reset_password(user_id: int, current_password: str, new_password: str) -> bool:
    """Reset password for an **admin** user.

    Returns True on success.  Raises ValueError on policy violations.
    """
    if len(new_password) < MIN_PASSWORD_LENGTH:
        raise ValueError(
            f"New password must be at least {MIN_PASSWORD_LENGTH} characters."
        )

    with get_session() as session:
        user = session.query(User).filter_by(id=user_id).first()
        if user is None:
            raise ValueError("User not found.")

        if user.role != ROLE_ADMIN:
            logger.warning(
                "Password reset blocked — not an admin",
                extra={"user_id": user_id, "role": user.role},
            )
            raise PermissionError("Only admin users can reset their password.")

        if not _verify_password(current_password, user.password_hash):
            logger.warning(
                "Password reset failed — wrong current password",
                extra={"user_id": user_id},
            )
            raise ValueError("Current password is incorrect.")

        user.password_hash = hash_password(new_password)
        logger.info("Password reset successful", extra={"user_id": user_id})
        return True


def is_admin(user: User) -> bool:
    """Check if *user* has the admin role."""
    return user.role == ROLE_ADMIN


def is_staff(user: User) -> bool:
    """Check if *user* has the staff role."""
    return user.role != ROLE_ADMIN
