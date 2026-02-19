"""
Application constants — roles, GST rate, invoice/refund prefixes, app metadata.
"""

# Roles
ROLE_ADMIN = "admin"
ROLE_STAFF = "staff"

# GST
GST_RATE = 18.0  # percentage

# Invoice / Refund number prefixes
INVOICE_PREFIX = "INV"
REFUND_PREFIX = "REF"

# App metadata (used in logs and window titles)
APP_NAME = "AEPL Student Invoice Management System"
APP_VERSION = "1.0.0"

# Password policy
MIN_PASSWORD_LENGTH = 8

# Default admin credentials (used only for initial seed)
DEFAULT_ADMIN_USERNAME = "admin"
DEFAULT_ADMIN_PASSWORD = "admin123"
DEFAULT_ADMIN_FULLNAME = "System Administrator"
