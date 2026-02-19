"""
SQLAlchemy ORM models — User, Invoice, InvoiceFeeItem, Installment, Refund.
"""

from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    """Base class for all ORM models."""
    pass


# ---------------------------------------------------------------------------
# User
# ---------------------------------------------------------------------------
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(10), nullable=False)  # "admin" | "staff"
    full_name = Column(String(100), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # relationships
    invoices = relationship("Invoice", back_populates="creator", foreign_keys="Invoice.created_by")
    refunds = relationship("Refund", back_populates="creator", foreign_keys="Refund.created_by")

    def __repr__(self) -> str:
        return f"<User id={self.id} username={self.username!r} role={self.role!r}>"


# ---------------------------------------------------------------------------
# Invoice
# ---------------------------------------------------------------------------
class Invoice(Base):
    __tablename__ = "invoices"

    id = Column(Integer, primary_key=True, autoincrement=True)
    invoice_number = Column(String(20), unique=True, nullable=False, index=True)
    invoice_date = Column(DateTime, default=datetime.utcnow)

    # Student details
    student_name = Column(String(150), nullable=False)
    father_name = Column(String(150))
    mother_name = Column(String(150))
    form_number = Column(String(50))

    # Course details
    stream_and_course = Column(String(200))
    center = Column(String(100))
    academic_session = Column(String(50))
    class_start_date = Column(Date)
    course_code = Column(String(50))

    # Financial summary
    total_fee = Column(Float, nullable=False, default=0.0)
    gst_rate = Column(Float, default=18.0)
    gst_amount = Column(Float, default=0.0)
    total_amount = Column(Float, nullable=False, default=0.0)

    # Payment
    payment_mode = Column(String(50))
    bank_name = Column(String(100))
    cheque_txn_no = Column(String(100))

    # Status & metadata
    status = Column(String(20), default="active")  # active | refunded | partial_refund
    remarks = Column(Text)
    pdf_path = Column(String(500))

    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    creator = relationship("User", back_populates="invoices", foreign_keys=[created_by])
    fee_items = relationship(
        "InvoiceFeeItem", back_populates="invoice", cascade="all, delete-orphan"
    )
    installments = relationship(
        "Installment", back_populates="invoice", cascade="all, delete-orphan"
    )
    refunds = relationship("Refund", back_populates="invoice")

    def __repr__(self) -> str:
        return f"<Invoice {self.invoice_number} student={self.student_name!r} total={self.total_amount}>"


# ---------------------------------------------------------------------------
# InvoiceFeeItem
# ---------------------------------------------------------------------------
class InvoiceFeeItem(Base):
    __tablename__ = "invoice_fee_items"

    id = Column(Integer, primary_key=True, autoincrement=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False)
    description = Column(String(200), nullable=False)
    fee_amount = Column(Float, nullable=False, default=0.0)
    gst_amount = Column(Float, default=0.0)
    total_amount = Column(Float, nullable=False, default=0.0)

    invoice = relationship("Invoice", back_populates="fee_items")

    def __repr__(self) -> str:
        return f"<FeeItem {self.description!r} total={self.total_amount}>"


# ---------------------------------------------------------------------------
# Installment
# ---------------------------------------------------------------------------
class Installment(Base):
    __tablename__ = "installments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False)
    installment_no = Column(Integer, nullable=False)
    description = Column(String(100))
    due_amount = Column(Float, nullable=False)
    due_date = Column(Date, nullable=False)
    status = Column(String(20), default="pending")  # pending | paid | overdue

    invoice = relationship("Invoice", back_populates="installments")

    def __repr__(self) -> str:
        return f"<Installment #{self.installment_no} amount={self.due_amount} due={self.due_date}>"


# ---------------------------------------------------------------------------
# Refund
# ---------------------------------------------------------------------------
class Refund(Base):
    __tablename__ = "refunds"

    id = Column(Integer, primary_key=True, autoincrement=True)
    refund_number = Column(String(20), unique=True, nullable=False, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False)
    refund_date = Column(DateTime, default=datetime.utcnow)
    refund_type = Column(String(20))  # "First Refund" | "Last Refund"
    refund_amount = Column(Float, nullable=False)
    deductible_amount = Column(Float, default=0.0)
    fee_returned = Column(Float, default=0.0)
    gst_returned = Column(Float, default=0.0)
    reason = Column(Text)
    refund_mode = Column(String(50))
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.utcnow)

    invoice = relationship("Invoice", back_populates="refunds")
    creator = relationship("User", back_populates="refunds", foreign_keys=[created_by])

    def __repr__(self) -> str:
        return f"<Refund {self.refund_number} invoice={self.invoice_id} amount={self.refund_amount}>"
