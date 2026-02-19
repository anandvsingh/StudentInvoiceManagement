# Student Invoice Management System — Implementation Plan

## Technology Stack

| Component         | Library/Tool       | Purpose                                      |
| ----------------- | ------------------ | -------------------------------------------- |
| Language          | Python 3.11+       | Core language                                |
| GUI Framework     | PySide6            | Desktop UI (Qt6, LGPL license)               |
| ORM               | SQLAlchemy 2.x     | Database models & queries                    |
| Database          | SQLite + SQLCipher | Encrypted local storage via `sqlcipher3`     |
| PDF Generation    | ReportLab          | A4 invoice PDF (institute copy + student copy)|
| Password Hashing  | bcrypt             | Secure credential storage                    |
| Logging           | `python-json-logger` + `stdlib logging` | Structured JSON logs (OpenTelemetry-compatible) — file-based, 2 MB rollover, 30-day auto-delete |
| Packaging         | PyInstaller        | Bundle as single Windows `.exe`              |
| Testing           | pytest             | Unit & integration tests                     |

---

## Project Folder Structure

```
StudentInvoiceManagement/
│
├── main.py                         # App entry point
├── requirements.txt                # pip dependencies
├── requirements-dev.txt            # Dev/build dependencies
├── configuration.ini               # Institute branding & path config (editable by user)
├── ImplementationPlan.md           # This file
├── Requirements.md                 # Original requirements
│
├── assets/
│   ├── icon.ico                    # App window icon
│   ├── logo.png                    # Institute logo for PDF header (default)
│   ├── qr.png                      # QR code image for PDF header (default)
│   └── sample.jpeg                 # Reference invoice image
│
├── src/
│   ├── __init__.py
│   │
│   ├── config/
│   │   ├── __init__.py
│   │   ├── settings.py             # Loads configuration.ini, DB path, app name
│   │   └── constants.py            # Roles, GST rate, invoice prefix, etc.
│   │
│   ├── database/
│   │   ├── __init__.py
│   │   ├── connection.py           # Encrypted SQLite engine & session factory
│   │   ├── models.py               # SQLAlchemy ORM models
│   │   └── seed.py                 # Create tables + default admin user
│   │
│   ├── services/
│   │   ├── __init__.py
│   │   ├── auth_service.py         # Login, password hashing, reset
│   │   ├── invoice_service.py      # CRUD for invoices
│   │   ├── refund_service.py       # Create/list refunds
│   │   └── pdf_service.py          # ReportLab PDF generation
│   │
│   ├── ui/
│   │   ├── __init__.py
│   │   ├── main_window.py          # QMainWindow + QStackedWidget nav
│   │   ├── login_screen.py         # Login form
│   │   ├── admin/
│   │   │   ├── __init__.py
│   │   │   ├── dashboard.py        # Transaction list (QTableView)
│   │   │   └── reset_password.py   # Password reset dialog
│   │   ├── staff/
│   │   │   ├── __init__.py
│   │   │   ├── create_invoice.py   # New invoice form
│   │   │   ├── create_refund.py    # Refund by invoice number
│   │   │   └── print_invoice.py    # Search & print existing invoice PDF
│   │   └── widgets/
│   │       ├── __init__.py
│   │       └── invoice_table.py    # Reusable table widget
│   │
│   └── utils/
│       ├── __init__.py
│       ├── encryption.py           # DB encryption key management
│       ├── validators.py           # Input validation helpers
│       ├── formatters.py           # Currency / date formatting
│       └── logger.py               # Structured logging setup (JSON, rollover, auto-delete)
│
├── data/                           # Runtime — DB file created here
│   └── .gitkeep
│
├── logs/                           # Runtime — structured JSON log files
│   └── .gitkeep                    # (app.log, app.log.1, … created at runtime)
│
└── tests/
    ├── __init__.py
    ├── test_auth.py
    ├── test_invoice.py
    ├── test_refund.py
    └── test_pdf.py
```

---

## Data Models

### 1. User

| Column        | Type         | Notes                              |
| ------------- | ------------ | ---------------------------------- |
| id            | Integer PK   | Auto-increment                     |
| username      | String(50)   | Unique, not null                   |
| password_hash | String(255)  | bcrypt hash                        |
| role          | String(10)   | `"admin"` or `"staff"`             |
| full_name     | String(100)  | Display name                       |
| is_active     | Boolean      | Default True                       |
| created_at    | DateTime     | Auto-set on creation               |
| updated_at    | DateTime     | Auto-set on update                 |

### 2. Invoice

| Column          | Type         | Notes                                       |
| --------------- | ------------ | ------------------------------------------- |
| id              | Integer PK   | Auto-increment                              |
| invoice_number  | String(20)   | Unique, format `INV-YYYY-NNNNN`             |
| invoice_date    | DateTime     | Defaults to now                             |
| student_name    | String(150)  | Required                                    |
| father_name     | String(150)  |                                             |
| mother_name     | String(150)  |                                             |
| form_number     | String(50)   | Institute form number                       |
| stream_and_course | String(200)| e.g. "JEE (Main) + Advanced"               |
| center          | String(100)  | Branch / city                               |
| academic_session| String(50)   | e.g. "2025-2026"                            |
| class_start_date| Date         |                                             |
| course_code     | String(50)   |                                             |
| total_fee       | Float        | Sum of fee items (before GST)               |
| gst_rate        | Float        | Default 18.0                                |
| gst_amount      | Float        | Computed                                    |
| total_amount    | Float        | fee + GST                                   |
| payment_mode    | String(50)   | Cash / Cheque / Card / Direct to Bank       |
| bank_name       | String(100)  | If cheque/DD                                |
| cheque_txn_no   | String(100)  | Cheque number or transaction reference       |
| status          | String(20)   | `active` / `refunded` / `partial_refund`    |
| remarks         | Text         |                                             |
| pdf_path        | String(500)  | Saved PDF location                          |
| created_by      | FK → User.id |                                             |
| created_at      | DateTime     |                                             |

### 3. InvoiceFeeItem

| Column       | Type        | Notes                                  |
| ------------ | ----------- | -------------------------------------- |
| id           | Integer PK  |                                        |
| invoice_id   | FK → Invoice|                                        |
| description  | String(200) | e.g. "Tuition Fee", "Study Material"   |
| fee_amount   | Float       | Base fee                               |
| gst_amount   | Float       | 18% of fee                             |
| total_amount | Float       | fee + GST                              |

### 4. Installment

| Column          | Type        | Notes                                |
| --------------- | ----------- | ------------------------------------ |
| id              | Integer PK  |                                      |
| invoice_id      | FK → Invoice|                                      |
| installment_no  | Integer     | 1, 2, 3…                            |
| description     | String(100) | e.g. "Lump-sum", "2nd Installment"  |
| due_amount      | Float       |                                      |
| due_date        | Date        |                                      |
| status          | String(20)  | `pending` / `paid` / `overdue`       |

### 5. Refund

| Column        | Type        | Notes                                  |
| ------------- | ----------- | -------------------------------------- |
| id            | Integer PK  |                                        |
| refund_number | String(20)  | Unique, format `REF-YYYY-NNNNN`       |
| invoice_id    | FK → Invoice|                                        |
| refund_date   | DateTime    |                                        |
| refund_type   | String(20)  | `First Refund` / `Last Refund`         |
| refund_amount | Float       |                                        |
| deductible_amount | Float   | Amount deducted from refund            |
| fee_returned  | Float       | Actual amount returned                 |
| gst_returned  | Float       | GST portion returned                   |
| reason        | Text        |                                        |
| refund_mode   | String(50)  | Cash / Online / Cheque                 |
| created_by    | FK → User.id|                                        |
| created_at    | DateTime    |                                        |

### ER Relationships

```
User (1) ──creates──▶ (N) Invoice
User (1) ──creates──▶ (N) Refund
Invoice (1) ──has──▶ (N) InvoiceFeeItem
Invoice (1) ──has──▶ (N) Installment
Invoice (1) ──has──▶ (N) Refund
```

---

## UI Screens & Navigation

```
┌──────────────┐
│  Login Screen│
└──────┬───────┘
       │
  ┌────┴────────────────────────────┐
  │ role?                           │
  ▼                                 ▼
┌──────────────────┐    ┌──────────────────────────┐
│  Admin Dashboard │    │  Staff Main (Tab Widget)  │
│  ────────────────│    │  ─────────────────────────│
│  • Transaction   │    │  Tab 1: Create Invoice    │
│    List (table)  │    │  Tab 2: Create Refund     │
│  • View Invoice  │    │  Tab 3: Print Invoice     │
│  • Print PDF     │    │                           │
│  • Reset Password│    │  • Search by Invoice #    │
│  • Logout        │    │  • View & Print PDF       │
└──────────────────┘    │  • Logout                 │
                        └──────────────────────────┘
```

### Screen Details

#### S1 — Login Screen (`login_screen.py`)
- Fields: Username, Password
- Button: "Login"
- On success → navigate to Admin Dashboard or Staff Main based on role
- On failure → show inline error message

#### S2 — Admin Dashboard (`admin/dashboard.py`)
- **Top bar:** App title, logged-in user, "Reset Password" button, "Logout" button
- **Search/Filter bar:** Date range picker, student name search, invoice number search, status dropdown
- **Transaction Table (QTableView):**
  - Columns: Invoice #, Date, Student Name, Course, Amount, GST, Total, Status, Created By
  - Sortable by clicking column headers
  - Double-click row → opens Invoice Detail popup with "Print PDF" button
- **Status bar:** Total records count

#### S3 — Admin Reset Password (`admin/reset_password.py`)
- Modal dialog
- Fields: Current Password, New Password, Confirm New Password
- Validations: current password must match, new passwords must match, minimum 8 chars
- Button: "Update Password"

#### S4 — Staff Create Invoice (`staff/create_invoice.py`)
- **Student Details Section:**
  - Student Name*, Father Name, Mother Name, Form Number
- **Course Details Section:**
  - Stream & Course*, Center*, Academic Session, Course Code, Class Start Date
- **Fee Details Section (dynamic table):**
  - Each row: Description | Fee Amount → GST (auto 18%) → Total (auto)
  - "+ Add Item" / "Remove" buttons
  - Summary row: Grand Total Fee | Grand Total GST | Grand Total Amount
- **Payment Section:**
  - Payment Mode dropdown (Cash / Cheque / Card / Direct to Bank)
  - Bank Name (shown if Cheque/DD), Cheque/Transaction No.
- **Installment Section (optional, collapsible):**
  - "+ Add Installment" button
  - Each row: Installment # (auto) | Description | Amount | Due Date
- **Action Buttons:**
  - "Preview Invoice" → shows PDF preview
  - "Save & Generate PDF" → writes to DB, generates PDF, opens save/print dialog
  - "Clear Form" → resets all fields

#### S5 — Staff Create Refund (`staff/create_refund.py`)
- **Lookup Section:**
  - Invoice Number input + "Search" button
  - On found → display invoice summary (read-only card: student, course, amount, status)
  - On not found → error message
- **Refund Form (enabled only after successful lookup):**
  - Refund Type dropdown (First Refund / Last Refund)
  - Refund Amount, Deductible Amount, Refund Mode
  - Reason (multiline text)
  - Auto-calculated: Fee Returned, GST Returned
- **Action Button:** "Process Refund" → saves to DB, updates invoice status

#### S6 — Staff Print Invoice (`staff/print_invoice.py`)
- **Lookup Section:**
  - Invoice Number input + "Search" button
  - On found → display full invoice details (read-only)
  - On not found → error message
- **Invoice Preview:** Read-only summary of all invoice fields, fee items, installments, refunds
- **Action Buttons:**
  - "View PDF" → opens the previously generated PDF in default viewer
  - "Regenerate PDF" → re-generates the PDF (useful if original file was lost)
  - "Print" → sends PDF directly to the default printer

---

## PDF Layout (A4 — ReportLab)

The A4 page (210mm × 297mm) is split horizontally at the midpoint (~148.5mm):

```
┌─────────────────────────────────────────────┐ ← Top of page
│                                             │
│            ★ INSTITUTE COPY ★               │
│                                             │
│  [Logo†] Institute Name & Address†  [QR†]   │
│  † = loaded from configuration.ini           │
│  ─────────────────────────────────────────  │
│  Form No: ______    Invoice No: ______      │
│  Student: ______    Father: ______          │
│  Mother: ______     Stream & Course: ______ │
│  Center: ______     Academic Session: ______|
│  ─────────────────────────────────────────  │
│  FEE ACKNOWLEDGEMENT                       │
│  ┌──────────────┬────────┬───────┬───────┐  │
│  │ Description  │  Fee   │ GST18%│ Total │  │
│  ├──────────────┼────────┼───────┼───────┤  │
│  │ Lump-sum     │ 109830 │  5798 │ 32202 │  │
│  │ ...          │  ...   │  ...  │  ...  │  │
│  ├──────────────┼────────┼───────┼───────┤  │
│  │ TOTAL        │        │       │129650 │  │
│  └──────────────┴────────┴───────┴───────┘  │
│  Payment Mode: Cash ☑  Cheque ☐  Card ☐    │
│  ─────────────────────────────────────────  │
│  INSTALLMENT DETAILS / DUE DETAILS         │
│  REFUND DETAILS                            │
│  ─────────────────────────────────────────  │
│  Signature          Date          Stamp     │
│                                             │
├─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ┤ ← Dashed cut line at midpoint
│                                             │
│            ★ STUDENT COPY ★                 │
│                                             │
│       (Same layout repeated below)          │
│                                             │
└─────────────────────────────────────────────┘ ← Bottom of page
```

Each half contains identical data; only the header label differs.

---

## Implementation Phases

### Phase 1 — Project Scaffolding & Database Layer
**Files to create:**
- `requirements.txt`, `requirements-dev.txt`
- `main.py` (minimal entry point)
- `configuration.ini` — user-editable institute branding & paths (see below)
- `src/config/settings.py` — reads `configuration.ini` via `configparser`, exposes all values as Python constants
- `src/config/constants.py` — `ROLE_ADMIN`, `ROLE_STAFF`, `GST_RATE`, invoice prefix
- `src/utils/logger.py` — Structured logging initializer (see Logging Architecture below)

**`configuration.ini` contents:**
```ini
[Institute]
name = Allen Career Institute Pvt. Ltd.
address = SANKALP, CP-6, Indra Vihar, Kota 324005 (Raj.)
phone = +91-744-2757575
website = www.allen.ac.in
gstin = 08AAVCA8210G1ZJ
client_code = AC811REIJN

[Images]
logo_path = assets/logo.png
qr_image_path = assets/qr.png

[Database]
db_path = data/invoices.db

[Logging]
log_dir = logs
log_file = app.log
max_bytes = 2097152           ; 2 MB per file
backup_count = 10             ; keep up to 10 rotated files
retention_days = 30           ; auto-delete logs older than 30 days
log_level = INFO              ; DEBUG, INFO, WARNING, ERROR, CRITICAL
```
- `src/database/connection.py` — `create_engine` with SQLCipher, `SessionLocal` factory
- `src/database/models.py` — All 5 ORM models (User, Invoice, InvoiceFeeItem, Installment, Refund)
- `src/database/seed.py` — `init_db()`: create all tables, seed default admin (`admin` / `admin123`)
- `src/utils/encryption.py` — Generate & store encryption key on first run

**Verification:** Run `seed.py` → encrypted `.db` file appears in `data/`, tables exist, default admin user is queryable.

---

### Phase 2 — Authentication Service
**Files to create:**
- `src/services/auth_service.py`

**Functions:**
- `authenticate(username, password) → User | None` — lookup user, verify bcrypt hash
- `hash_password(plain) → str` — generate bcrypt hash
- `reset_password(user_id, current_pw, new_pw) → bool` — admin only, verify current, update hash
- `is_admin(user) → bool` / `is_staff(user) → bool`

**Verification:** Unit test `tests/test_auth.py` — login success, login failure, password reset for admin, password reset blocked for staff.

---

### Phase 3 — Invoice & Refund Services
**Files to create:**
- `src/services/invoice_service.py`
- `src/services/refund_service.py`
- `src/utils/validators.py`
- `src/utils/formatters.py`

**Invoice Service functions:**
- `create_invoice(data_dict, fee_items, installments, user_id) → Invoice`
- `get_invoice_by_number(invoice_number) → Invoice | None`
- `list_invoices(filters) → list[Invoice]` — supports date range, student name, status
- `generate_invoice_number() → str` — next sequential `INV-YYYY-NNNNN`

**Refund Service functions:**
- `create_refund(invoice_id, refund_data, user_id) → Refund`
- `generate_refund_number() → str`

**Validators:** required field check, positive number check, date format check
**Formatters:** `format_currency(amount) → "₹1,29,650.00"`, `format_date(dt) → "26/Mar/2025"`

**Verification:** Unit tests `tests/test_invoice.py`, `tests/test_refund.py`.

---

### Phase 4 — PDF Generation Service
**Files to create:**
- `src/services/pdf_service.py`

**Function:**
- `generate_invoice_pdf(invoice: Invoice, output_path: str) → str`

**Implementation steps:**
1. Create ReportLab `Canvas` with A4 pagesize
2. Load institute branding from `configuration.ini` via `settings.py`:
   - Institute name, address, phone, website, GSTIN, client code
   - Logo image path (`[Images] logo_path`)
   - QR image path (`[Images] qr_image_path`)
3. Define `draw_invoice_half(canvas, invoice, config, y_offset, copy_label)` helper
4. Call it twice: once for top half (y_offset = A4_height/2, label = "INSTITUTE COPY") and once for bottom half (y_offset = 0, label = "STUDENT COPY")
5. Draw dashed horizontal line at midpoint
6. Inside each half: header block (logo from config, name/address from config, QR from config), student details, fee table, payment mode, installment table, refund table, signature line
7. Save canvas

**Verification:** Unit test `tests/test_pdf.py` — generate sample PDF, verify file exists, verify page count = 1.

---

### Phase 5 — UI: Login Screen & Main Window Shell
**Files to create:**
- `src/ui/main_window.py`
- `src/ui/login_screen.py`

**main_window.py:**
- `QMainWindow` with `QStackedWidget` as central widget
- Methods: `show_login()`, `show_admin_dashboard()`, `show_staff_main()`
- Store current logged-in user reference

**login_screen.py:**
- `QWidget` with username/password fields, login button
- On submit → call `auth_service.authenticate()`
- On success → emit signal with user object → main window navigates
- On failure → show red error label

**Verification:** Run app, see login screen, login with default admin credentials → blank dashboard placeholder.

---

### Phase 6 — UI: Admin Dashboard
**Files to create:**
- `src/ui/admin/dashboard.py`
- `src/ui/admin/reset_password.py`
- `src/ui/widgets/invoice_table.py`

**dashboard.py:**
- Top bar with title, user info, "Reset Password" + "Logout" buttons
- Filter section: date pickers, search input, status combo box, "Search" button
- `QTableView` backed by `QStandardItemModel` populated from `invoice_service.list_invoices()`
- Double-click handler → show invoice detail dialog with "Print PDF" button
- Status bar with record count

**reset_password.py:**
- `QDialog` with current/new/confirm password fields
- Calls `auth_service.reset_password()`

**invoice_table.py:**
- Reusable `QTableView` subclass with standard column setup and sorting

**Verification:** Login as admin → see transaction list (empty initially), reset password works.

---

### Phase 7 — UI: Staff Create Invoice
**Files to create:**
- `src/ui/staff/create_invoice.py`

**Layout (scrollable form):**
- Student details group box: 4 fields in 2-column grid
- Course details group box: 6 fields in 2-column grid
- Fee items group box: dynamic table with add/remove + auto-GST + totals row
- Payment group box: mode dropdown + conditional bank fields
- Installments group box (collapsible): dynamic table with add/remove
- Bottom bar: "Preview" / "Save & Generate PDF" / "Clear" buttons

**Key behaviors:**
- Fee item row: when user types Fee Amount → GST = fee × 0.18 → Total = fee + GST (auto-filled)
- Grand totals update in real-time
- "Save & Generate PDF" → validate → `invoice_service.create_invoice()` → `pdf_service.generate_invoice_pdf()` → show file save dialog / open PDF

**Verification:** Login as staff → create invoice → PDF file generated → verify content.

---

### Phase 8 — UI: Staff Create Refund
**Files to create:**
- `src/ui/staff/create_refund.py`

**Layout:**
- Invoice number search bar at top
- Invoice summary card (read-only, hidden until search)
- Refund form (disabled until search): type, amount, deductible, mode, reason
- "Process Refund" button

**Key behaviors:**
- Search → `invoice_service.get_invoice_by_number()` → populate summary card
- If invoice already fully refunded → show warning, block refund
- Process → `refund_service.create_refund()` → success message → clear form

**Verification:** Create an invoice first, then refund it, verify invoice status changes.

---

### Phase 9 — UI: Staff Print Invoice
**Files to create:**
- `src/ui/staff/print_invoice.py`

**Layout:**
- Invoice Number input + "Search" button at top
- Invoice detail panel (read-only, hidden until search): all invoice fields, fee items, installments, refunds
- Action buttons at bottom: "View PDF" / "Regenerate PDF" / "Print"

**Key behaviors:**
- Search → `invoice_service.get_invoice_by_number()` → populate detail panel
- "View PDF" → if `invoice.pdf_path` exists, open in system default PDF viewer via `QDesktopServices.openUrl()`
- "Regenerate PDF" → call `pdf_service.generate_invoice_pdf()` again → update `pdf_path` in DB → open file
- "Print" → open system print dialog via `QPrinter` / `QPrintDialog` to send PDF to default printer
- If invoice not found → show error message, disable action buttons

**Verification:** Create an invoice via Staff Create Invoice → switch to Print Invoice tab → search by invoice number → view, regenerate, and print the PDF.

---

### Phase 10 — Integration Testing & Polish
- End-to-end flow: login → create invoice → print invoice → view in admin list → refund → verify status
- Test encrypted DB: verify `.db` file is not readable with standard SQLite tools
- PDF: print the generated PDF, verify layout matches the sample
- UI polish: add QSS stylesheet (`src/ui/styles/theme.qss`), consistent spacing, tab order
- Error handling: wrap all DB operations in try/except, show user-friendly error dialogs
- Edge cases: duplicate invoice numbers, refund amount > invoice amount, empty fields

---

### Phase 11 — Packaging as Windows `.exe`
- Create PyInstaller `.spec` file with:
  - `--onefile` — single `.exe`
  - `--windowed` — no console window
  - `--icon=assets/icon.ico`
  - `--add-data assets;assets` — bundle static assets
  - Hidden imports for PySide6, sqlcipher3, reportlab
- Build: `pyinstaller StudentInvoiceManager.spec`
- Test: run the `.exe` on a clean Windows machine (no Python installed)
- Verify: DB created in app directory, PDF generation works, all screens functional

---

## Default Credentials

| Username | Password  | Role  |
| -------- | --------- | ----- |
| admin    | admin123  | Admin |

> Staff users are created by directly inserting into the DB (or a future admin "Manage Users" screen).

---

## Dependencies

### `requirements.txt`
```
PySide6>=6.6.0
SQLAlchemy>=2.0.0
sqlcipher3>=0.5.0
reportlab>=4.1.0
bcrypt>=4.1.0
python-json-logger>=3.0.0
```

### `requirements-dev.txt`
```
pyinstaller>=6.0.0
pytest>=8.0.0
```

---

## Logging Architecture

### Overview
All application logs use **structured JSON logging** following the [OpenTelemetry Semantic Conventions for Logs](https://opentelemetry.io/docs/specs/semconv/general/logs/), making them queryable in modern log analysis tools (Loki, Seq, ELK, etc.).

### Library: `python-json-logger`
Builds on Python's built-in `logging` module — zero proprietary lock-in. The `pythonjsonlogger.json.JsonFormatter` emits each log line as a single JSON object.

### Log Format (each line)
```json
{
  "timestamp": "2026-02-19T14:32:05.123Z",
  "severity": "INFO",
  "body": "Invoice created successfully",
  "attributes": {
    "service.name": "StudentInvoiceManager",
    "service.version": "1.0.0",
    "module": "invoice_service",
    "func_name": "create_invoice",
    "lineno": 47,
    "user_id": 3,
    "username": "staff01",
    "invoice_number": "INV-2026-00042",
    "amount": 129650.00
  }
}
```

Field mapping to OpenTelemetry Log Data Model:
| OTel Field          | JSON Key          | Source                          |
| ------------------- | ----------------- | ------------------------------- |
| Timestamp           | `timestamp`       | `logging.Formatter` `asctime`   |
| SeverityText        | `severity`        | `logging.levelname`             |
| Body                | `body`            | `logging.message`               |
| Resource            | `service.name/version` | From `constants.py`        |
| Attributes          | `attributes.*`    | Extra fields passed via `logger.info("msg", extra={...})` |

### File Rotation: `RotatingFileHandler`
- **Max file size:** 2 MB (`max_bytes = 2097152`)
- **Backup count:** 10 (keeps `app.log`, `app.log.1` … `app.log.10`)
- Configured via `[Logging]` section in `configuration.ini`

### Auto-Deletion of Old Logs (30-day retention)
On every app startup, `logger.py` runs a cleanup function:
```python
def _cleanup_old_logs(log_dir: str, retention_days: int):
    """Delete log files older than retention_days."""
    cutoff = datetime.now() - timedelta(days=retention_days)
    for log_file in Path(log_dir).glob("app.log*"):
        if log_file.stat().st_mtime < cutoff.timestamp():
            log_file.unlink()
```

### `src/utils/logger.py` — Initializer
```python
import logging
from logging.handlers import RotatingFileHandler
from pythonjsonlogger.json import JsonFormatter

def setup_logging(config):
    """Initialize structured JSON file logging from configuration.ini values."""
    log_dir  = config.get("Logging", "log_dir", fallback="logs")
    log_file = config.get("Logging", "log_file", fallback="app.log")
    max_bytes    = config.getint("Logging", "max_bytes", fallback=2_097_152)
    backup_count = config.getint("Logging", "backup_count", fallback=10)
    retention    = config.getint("Logging", "retention_days", fallback=30)
    level        = config.get("Logging", "log_level", fallback="INFO")

    Path(log_dir).mkdir(exist_ok=True)
    _cleanup_old_logs(log_dir, retention)

    handler = RotatingFileHandler(
        filename=Path(log_dir) / log_file,
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding="utf-8",
    )

    formatter = JsonFormatter(
        fmt="%(asctime)s %(levelname)s %(name)s %(module)s "
            "%(funcName)s %(lineno)d %(message)s",
        rename_fields={
            "asctime": "timestamp",
            "levelname": "severity",
            "message": "body",
        },
        datefmt="%Y-%m-%dT%H:%M:%S.%fZ",
    )
    handler.setFormatter(formatter)

    root = logging.getLogger()
    root.setLevel(level)
    root.addHandler(handler)
```

### Usage in Application Code
```python
import logging
logger = logging.getLogger(__name__)

# Basic log
logger.info("User logged in", extra={"username": user.username, "role": user.role})

# With business context
logger.info("Invoice created", extra={
    "invoice_number": invoice.invoice_number,
    "student_name": invoice.student_name,
    "amount": invoice.total_amount,
    "created_by": user.id,
})

# Error with exception traceback
try:
    ...
except Exception:
    logger.exception("Failed to generate PDF", extra={"invoice_id": invoice.id})
```

### Where to Log
| Layer               | What to log                                              |
| ------------------- | -------------------------------------------------------- |
| `auth_service`      | Login success/failure, password reset attempts           |
| `invoice_service`   | Invoice created, looked up, listed (with filter params)  |
| `refund_service`    | Refund created, invoice status changed                   |
| `pdf_service`       | PDF generated (path, size), generation errors            |
| `connection.py`     | DB connection opened/closed, encryption key loaded       |
| `main.py`           | App startup, shutdown, config loaded                     |
| UI screens          | Navigation events, form validation failures              |

---

## Execution Order Summary

| Phase | What                           | Key Output                          |
| ----- | ------------------------------ | ----------------------------------- |
| 1     | Scaffolding + DB + logging     | Encrypted DB, structured JSON logs  |
| 2     | Auth service                   | Login / password reset working      |
| 3     | Invoice & Refund services      | CRUD business logic                 |
| 4     | PDF generation                 | A4 dual-copy invoice PDF            |
| 5     | Login screen + main window     | App launches, login works           |
| 6     | Admin dashboard + reset pw     | Transaction list, password reset    |
| 7     | Staff create invoice           | Full invoice form → DB + PDF        |
| 8     | Staff create refund            | Refund flow → DB update             |
| 9     | Staff print invoice            | Search, view & print existing PDF   |
| 10    | Integration test + polish      | End-to-end tested, styled           |
| 11    | Package as `.exe`              | Standalone Windows executable       |
