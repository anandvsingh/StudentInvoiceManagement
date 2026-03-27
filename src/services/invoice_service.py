"""
Invoice service — create, lookup, list, and number generation.
"""

import logging
from datetime import date, datetime
from typing import Any

from sqlalchemy import func

from src.config.constants import GST_RATE, INVOICE_PREFIX
from src.database.connection import get_session
from src.database.models import Installment, Invoice, InvoiceFeeItem

logger = logging.getLogger(__name__)


def generate_invoice_number() -> str:
    """Generate the next sequential invoice number: INV-YYYY-NNNNN."""
    year = datetime.now().year
    prefix = f"{INVOICE_PREFIX}-{year}-"

    with get_session() as session:
        last = (
            session.query(Invoice.invoice_number)
            .filter(Invoice.invoice_number.like(f"{prefix}%"))
            .order_by(Invoice.id.desc())
            .first()
        )

    if last is None:
        seq = 1
    else:
        try:
            seq = int(last[0].split("-")[-1]) + 1
        except (ValueError, IndexError):
            seq = 1

    number = f"{prefix}{seq:05d}"
    logger.debug("Generated invoice number", extra={"invoice_number": number})
    return number


def create_invoice(
    data: dict[str, Any],
    fee_items: list[dict[str, Any]],
    installments: list[dict[str, Any]] | None = None,
    user_id: int | None = None,
    apply_gst: bool = True,
) -> Invoice:
    """Create a new invoice with fee items and optional installments.

    Parameters
    ----------
    data : dict
        Top-level invoice fields (student_name, father_name, center, payment_mode, …).
    fee_items : list[dict]
        Each dict: {"description": str, "fee_amount": float}.
        GST and totals are computed automatically when *apply_gst* is True.
    installments : list[dict] | None
        Each dict: {"description": str, "due_amount": float, "due_date": date}.
    user_id : int | None
        ID of the staff user creating the invoice.
    apply_gst : bool
        If False, GST will be set to 0 for all fee items.

    Returns
    -------
    Invoice (detached from session)
    """
    invoice_number = generate_invoice_number()

    # Compute fee totals
    total_fee = 0.0
    total_gst = 0.0
    orm_fee_items: list[InvoiceFeeItem] = []

    gst_rate_applied = GST_RATE if apply_gst else 0.0

    for item in fee_items:
        fee = float(item["fee_amount"])
        gst = round(fee * gst_rate_applied / 100, 2)
        total = round(fee + gst, 2)
        total_fee += fee
        total_gst += gst
        orm_fee_items.append(
            InvoiceFeeItem(
                description=item["description"],
                fee_amount=fee,
                gst_amount=gst,
                total_amount=total,
            )
        )

    total_amount = round(total_fee + total_gst, 2)

    # Build installments
    orm_installments: list[Installment] = []
    if installments:
        for idx, inst in enumerate(installments, start=1):
            orm_installments.append(
                Installment(
                    installment_no=idx,
                    description=inst.get("description", f"Installment {idx}"),
                    due_amount=float(inst["due_amount"]),
                    due_date=inst["due_date"],
                )
            )

    with get_session() as session:
        invoice = Invoice(
            invoice_number=invoice_number,
            student_name=data["student_name"],
            father_name=data.get("father_name"),
            mother_name=data.get("mother_name"),
            form_number=data.get("form_number"),
            stream_and_course=data.get("stream_and_course"),
            center=data.get("center"),
            academic_session=data.get("academic_session"),
            class_start_date=data.get("class_start_date"),
            course_code=data.get("course_code"),
            total_fee=round(total_fee, 2),
            gst_rate=gst_rate_applied,
            gst_amount=round(total_gst, 2),
            total_amount=total_amount,
            payment_mode=data.get("payment_mode"),
            bank_name=data.get("bank_name"),
            cheque_txn_no=data.get("cheque_txn_no"),
            remarks=data.get("remarks"),
            created_by=user_id,
            fee_items=orm_fee_items,
            installments=orm_installments,
        )
        session.add(invoice)
        session.flush()  # populate invoice.id

        logger.info(
            "Invoice created",
            extra={
                "invoice_number": invoice.invoice_number,
                "student_name": invoice.student_name,
                "total_amount": invoice.total_amount,
                "created_by": user_id,
            },
        )

        session.expunge(invoice)
        return invoice


def get_invoice_by_number(invoice_number: str) -> Invoice | None:
    """Look up an invoice by its number. Returns None if not found.

    The returned object has fee_items, installments, and refunds eagerly loaded.
    """
    from sqlalchemy.orm import joinedload, subqueryload

    with get_session() as session:
        session.expire_on_commit = False
        invoice = (
            session.query(Invoice)
            .options(
                subqueryload(Invoice.fee_items),
                subqueryload(Invoice.installments),
                subqueryload(Invoice.refunds),
                joinedload(Invoice.creator),
            )
            .filter_by(invoice_number=invoice_number)
            .first()
        )
        if invoice is None:
            logger.info(
                "Invoice not found",
                extra={"invoice_number": invoice_number},
            )
            return None

        # Touch all attributes so they're in the identity map before expunge
        _ = invoice.invoice_number, invoice.student_name, invoice.total_amount
        for fi in invoice.fee_items:
            _ = fi.description, fi.fee_amount, fi.gst_amount, fi.total_amount
        for inst in invoice.installments:
            _ = inst.installment_no, inst.description, inst.due_amount, inst.due_date, inst.status
        for ref in invoice.refunds:
            _ = ref.refund_number, ref.refund_type, ref.refund_amount, ref.deductible_amount
            _ = ref.fee_returned, ref.gst_returned, ref.reason, ref.refund_mode, ref.refund_date
        if invoice.creator:
            _ = invoice.creator.username, invoice.creator.full_name

        # Expunge for use outside session
        session.expunge(invoice)

        return invoice


def list_invoices(
    search_text: str | None = None,
    status: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> list[Invoice]:
    """Return invoices matching the given filters. All filters are optional."""
    with get_session() as session:
        q = session.query(Invoice).order_by(Invoice.id.desc())

        if search_text:
            pattern = f"%{search_text}%"
            q = q.filter(
                Invoice.student_name.ilike(pattern)
                | Invoice.invoice_number.ilike(pattern)
            )
        if status:
            q = q.filter_by(status=status)
        if date_from:
            q = q.filter(Invoice.invoice_date >= datetime.combine(date_from, datetime.min.time()))
        if date_to:
            q = q.filter(Invoice.invoice_date <= datetime.combine(date_to, datetime.max.time()))

        results = q.all()

        for inv in results:
            session.expunge(inv)

        logger.info(
            "Invoices listed",
            extra={"count": len(results), "search_text": search_text, "status": status},
        )
        return results


def update_invoice_pdf_path(invoice_number: str, pdf_path: str) -> None:
    """Store the generated PDF path on the invoice record."""
    with get_session() as session:
        invoice = (
            session.query(Invoice)
            .filter_by(invoice_number=invoice_number)
            .first()
        )
        if invoice:
            invoice.pdf_path = pdf_path
            logger.info(
                "Invoice PDF path updated",
                extra={"invoice_number": invoice_number, "pdf_path": pdf_path},
            )
