"""
Refund service — create refunds against existing invoices.
"""

import logging
from datetime import datetime
from typing import Any

from src.config.constants import GST_RATE, REFUND_PREFIX
from src.database.connection import get_session
from src.database.models import Invoice, Refund

logger = logging.getLogger(__name__)


def generate_refund_number() -> str:
    """Generate the next sequential refund number: REF-YYYY-NNNNN."""
    year = datetime.now().year
    prefix = f"{REFUND_PREFIX}-{year}-"

    with get_session() as session:
        last = (
            session.query(Refund.refund_number)
            .filter(Refund.refund_number.like(f"{prefix}%"))
            .order_by(Refund.id.desc())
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
    logger.debug("Generated refund number", extra={"refund_number": number})
    return number


def create_refund(
    invoice_id: int,
    data: dict[str, Any],
    user_id: int | None = None,
) -> Refund:
    """Create a refund against an existing invoice.

    Parameters
    ----------
    invoice_id : int
        ID of the invoice being refunded.
    data : dict
        Keys: refund_type, refund_amount, deductible_amount, refund_mode, reason.
    user_id : int | None
        Staff user creating the refund.

    Raises
    ------
    ValueError
        If the invoice doesn't exist, is already fully refunded, or the
        refund amount exceeds the invoice total.
    """
    refund_number = generate_refund_number()

    with get_session() as session:
        invoice = session.query(Invoice).filter_by(id=invoice_id).first()
        if invoice is None:
            raise ValueError("Invoice not found.")
        if invoice.status == "refunded":
            raise ValueError("This invoice has already been fully refunded.")

        refund_amount = float(data["refund_amount"])
        deductible = float(data.get("deductible_amount", 0.0))

        if refund_amount <= 0:
            raise ValueError("Refund amount must be positive.")
        if refund_amount > invoice.total_amount:
            raise ValueError(
                f"Refund amount (₹{refund_amount:,.2f}) exceeds "
                f"invoice total (₹{invoice.total_amount:,.2f})."
            )

        # Compute fee and GST portions of the refund
        fee_returned = round(refund_amount / (1 + GST_RATE / 100), 2)
        gst_returned = round(refund_amount - fee_returned, 2)

        refund = Refund(
            refund_number=refund_number,
            invoice_id=invoice_id,
            refund_type=data.get("refund_type", "First Refund"),
            refund_amount=refund_amount,
            deductible_amount=deductible,
            fee_returned=fee_returned,
            gst_returned=gst_returned,
            reason=data.get("reason"),
            refund_mode=data.get("refund_mode"),
            created_by=user_id,
        )
        session.add(refund)

        # Update invoice status
        # Sum all refunds (including this one) to decide partial vs full
        existing_refund_total = sum(
            r.refund_amount for r in invoice.refunds
        )
        total_refunded = existing_refund_total + refund_amount

        if total_refunded >= invoice.total_amount:
            invoice.status = "refunded"
        else:
            invoice.status = "partial_refund"

        session.flush()

        logger.info(
            "Refund created",
            extra={
                "refund_number": refund.refund_number,
                "invoice_number": invoice.invoice_number,
                "refund_amount": refund_amount,
                "invoice_status": invoice.status,
                "created_by": user_id,
            },
        )

        session.expunge(refund)
        return refund
