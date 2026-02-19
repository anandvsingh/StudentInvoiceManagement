"""
Integration tests — verifies the complete flow from DB to services to PDF.
Run: python -m pytest tests/ -v
"""

import os
import sys
import tempfile
from datetime import date

import pytest

# Ensure project root is on sys.path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def _use_temp_db(monkeypatch, tmp_path):
    """Redirect the database to a temporary file for test isolation."""
    temp_db = str(tmp_path / "test.db")
    monkeypatch.setattr("src.config.settings.DB_PATH", temp_db)

    # Also disable encryption for test speed
    monkeypatch.setattr(
        "src.database.connection._engine", None
    )

    from src.database.seed import init_db
    init_db()
    yield

    # Cleanup: reset engine singleton
    import src.database.connection as conn_mod
    conn_mod._engine = None


# ---------------------------------------------------------------------------
# Auth Tests
# ---------------------------------------------------------------------------

class TestAuthService:
    def test_authenticate_success(self):
        from src.services.auth_service import authenticate
        user = authenticate("admin", "admin123")
        assert user is not None
        assert user.username == "admin"
        assert user.role == "admin"

    def test_authenticate_failure(self):
        from src.services.auth_service import authenticate
        user = authenticate("admin", "wrong")
        assert user is None

    def test_authenticate_unknown_user(self):
        from src.services.auth_service import authenticate
        user = authenticate("nonexistent", "any")
        assert user is None

    def test_staff_user_exists(self):
        from src.services.auth_service import authenticate
        user = authenticate("staff", "staff123")
        assert user is not None
        assert user.role == "staff"


# ---------------------------------------------------------------------------
# Invoice Tests
# ---------------------------------------------------------------------------

class TestInvoiceService:
    def test_create_invoice(self):
        from src.services.invoice_service import create_invoice, get_invoice_by_number

        data = {
            "student_name": "Test Student",
            "father_name": "Test Father",
            "center": "Kota",
            "payment_mode": "Cash",
        }
        fee_items = [
            {"description": "Tuition Fee", "fee_amount": 100000},
            {"description": "Lab Fee", "fee_amount": 5000},
        ]
        installments = [
            {"description": "Inst 1", "due_amount": 50000, "due_date": date(2026, 3, 1)},
            {"description": "Inst 2", "due_amount": 67900, "due_date": date(2026, 6, 1)},
        ]

        invoice = create_invoice(data, fee_items, installments)
        assert invoice is not None
        assert invoice.invoice_number.startswith("INV-")
        assert invoice.student_name == "Test Student"
        assert invoice.total_fee == 105000.0
        assert invoice.gst_amount == 18900.0  # 18% of 105000
        assert invoice.total_amount == 123900.0
        assert len(invoice.fee_items) == 2
        assert len(invoice.installments) == 2

        # Verify retrieval
        fetched = get_invoice_by_number(invoice.invoice_number)
        assert fetched is not None
        assert fetched.student_name == "Test Student"
        assert len(fetched.fee_items) == 2

    def test_list_invoices(self):
        from src.services.invoice_service import create_invoice, list_invoices

        create_invoice(
            {"student_name": "Alpha Student", "payment_mode": "Cash"},
            [{"description": "Fee", "fee_amount": 10000}],
        )
        create_invoice(
            {"student_name": "Beta Student", "payment_mode": "Cheque"},
            [{"description": "Fee", "fee_amount": 20000}],
        )

        all_inv = list_invoices()
        assert len(all_inv) >= 2

        # Filter by search text
        result = list_invoices(search_text="Alpha")
        assert any(i.student_name == "Alpha Student" for i in result)


# ---------------------------------------------------------------------------
# Refund Tests
# ---------------------------------------------------------------------------

class TestRefundService:
    def test_create_refund(self):
        from src.services.invoice_service import create_invoice, get_invoice_by_number
        from src.services.refund_service import create_refund

        invoice = create_invoice(
            {"student_name": "Refund Student", "payment_mode": "Cash"},
            [{"description": "Fee", "fee_amount": 50000}],
        )

        refund = create_refund(
            invoice_id=invoice.id,
            data={
                "refund_type": "First Refund",
                "refund_amount": 20000,
                "refund_mode": "Cash",
                "reason": "Course change",
            },
        )
        assert refund is not None
        assert refund.refund_number.startswith("REF-")
        assert refund.refund_amount == 20000

        # Invoice status should now be partial_refund
        updated = get_invoice_by_number(invoice.invoice_number)
        assert updated.status == "partial_refund"

    def test_full_refund(self):
        from src.services.invoice_service import create_invoice, get_invoice_by_number
        from src.services.refund_service import create_refund

        invoice = create_invoice(
            {"student_name": "Full Refund Student", "payment_mode": "UPI"},
            [{"description": "Fee", "fee_amount": 10000}],
        )

        # Refund the entire total_amount
        create_refund(
            invoice_id=invoice.id,
            data={
                "refund_type": "Last Refund",
                "refund_amount": invoice.total_amount,
                "refund_mode": "Online / NEFT / RTGS",
            },
        )

        updated = get_invoice_by_number(invoice.invoice_number)
        assert updated.status == "refunded"

    def test_refund_exceeds_total(self):
        from src.services.invoice_service import create_invoice
        from src.services.refund_service import create_refund

        invoice = create_invoice(
            {"student_name": "Over Refund Student", "payment_mode": "Cash"},
            [{"description": "Fee", "fee_amount": 5000}],
        )

        with pytest.raises(ValueError, match="exceeds"):
            create_refund(
                invoice_id=invoice.id,
                data={"refund_amount": 999999, "refund_mode": "Cash"},
            )


# ---------------------------------------------------------------------------
# PDF Tests
# ---------------------------------------------------------------------------

class TestPDFService:
    def test_generate_pdf(self, tmp_path):
        from src.services.invoice_service import create_invoice, get_invoice_by_number
        from src.services.pdf_service import generate_invoice_pdf

        invoice = create_invoice(
            {
                "student_name": "PDF Student",
                "father_name": "PDF Father",
                "center": "Delhi",
                "payment_mode": "Online / NEFT / RTGS",
                "academic_session": "2025-26",
            },
            [
                {"description": "Tuition", "fee_amount": 80000},
                {"description": "Hostel", "fee_amount": 40000},
            ],
            [
                {"description": "Inst 1", "due_amount": 70000, "due_date": date(2026, 4, 1)},
            ],
        )

        # Re-fetch with eager loading so all relationships (including refunds) are available
        invoice = get_invoice_by_number(invoice.invoice_number)

        pdf_path = str(tmp_path / "test.pdf")
        result = generate_invoice_pdf(invoice, pdf_path)
        assert os.path.isfile(result)
        assert os.path.getsize(result) > 500  # Reasonable PDF size


# ---------------------------------------------------------------------------
# Formatter Tests
# ---------------------------------------------------------------------------

class TestFormatters:
    def test_format_currency(self):
        from src.utils.formatters import format_currency
        assert format_currency(129650) == "₹1,29,650.00"
        assert format_currency(1000) == "₹1,000.00"
        assert format_currency(100) == "₹100.00"
        assert format_currency(0) == "₹0.00"

    def test_format_date(self):
        from src.utils.formatters import format_date
        assert format_date(date(2026, 1, 15)) == "15/Jan/2026"
        assert format_date(None) == ""
