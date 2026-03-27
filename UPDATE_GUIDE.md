# AEPL Student Invoice Management System — Update Guide

## How to Update Without Losing Data

When a new version of the application is released, follow these steps to update
safely while preserving all your invoices, PDFs, settings, and user accounts.

---

### Important Files to Preserve

| File / Folder | Contains | Lose it? |
|---|---|---|
| `data/invoices.db` | All invoices, users, refunds, fee items, installments | **All data lost** |
| `data/.db_key` | Encryption key for the database | **Database unreadable** |
| `data/pdfs/` | All generated invoice PDFs | **PDFs lost** |
| `configuration.ini` | Institute name, address, logo path, DB path, logging settings | **Custom branding lost** |
| `assets/logo.jpeg` | Institute banner image used in PDF headers | **PDF header image lost** |
| `logs/` | Application log files | Low impact (can regenerate) |

---

### Step-by-Step Update Instructions

#### Step 1 — Stop the Application

Close the running AEPL Student Invoice Management System completely. Make sure
no instance is running in the background (check the system tray / Task Manager).

#### Step 2 — Back Up Your Data

Before doing anything, copy these critical files/folders to a safe location
(e.g., Desktop or an external drive):

```
📁 Backup/
├── data/
│   ├── invoices.db          ← your database (ALL invoice/user data)
│   ├── .db_key              ← encryption key (REQUIRED to read the DB)
│   └── pdfs/                ← all generated PDF invoices
│       ├── INV-2026-00001.pdf
│       ├── INV-2026-00002.pdf
│       └── ...
├── configuration.ini        ← your institute branding & settings
└── assets/
    └── logo.jpeg            ← your institute banner image
```

**PowerShell command to create a backup:**

```powershell
# Run from the application folder
$backupDir = "$HOME\Desktop\AEPL_Backup_$(Get-Date -Format 'yyyyMMdd_HHmmss')"
New-Item -ItemType Directory -Path $backupDir -Force

Copy-Item -Path "data"              -Destination "$backupDir\data" -Recurse
Copy-Item -Path "configuration.ini" -Destination "$backupDir\configuration.ini"
Copy-Item -Path "assets"            -Destination "$backupDir\assets" -Recurse

Write-Host "Backup saved to: $backupDir" -ForegroundColor Green
```

#### Step 3 — Verify the Backup

Open the backup folder and confirm these files exist and are not empty:

- [ ] `data/invoices.db` — should be several KB or more
- [ ] `data/.db_key` — should be a small text file with a hex string
- [ ] `data/pdfs/` — should contain your PDF files (if any were generated)
- [ ] `configuration.ini` — should contain your institute details
- [ ] `assets/logo.jpeg` — should be your banner image

> ⚠️ **Do NOT proceed to Step 4 until you have verified the backup.**

#### Step 4 — Copy the New Version

Replace the application files with the new version. How you do this depends on
your setup:

**Option A — Running from source (Python):**

```powershell
# If you received a ZIP of the new source code:
# 1. Extract the ZIP to a temporary folder
# 2. Copy all NEW source files OVER the existing folder, EXCEPT:
#    - Do NOT overwrite data/
#    - Do NOT overwrite data/.db_key
#    - Do NOT overwrite configuration.ini (unless you want to reset settings)
#    - Do NOT overwrite assets/logo.jpeg (unless a new logo is provided)

# Or if using Git:
git stash          # stash any local changes
git pull origin master
git stash pop      # restore local changes if any
```

**Option B — Running the packaged .exe:**

1. Rename your current application folder (e.g., `StudentInvoiceManager_OLD`)
2. Copy the new `.exe` / application folder to the original location
3. Proceed to Step 5 to restore your data

#### Step 5 — Restore Your Data

Copy your backed-up data files into the new version's folder:

```powershell
# Adjust $backupDir to your actual backup path
$backupDir = "$HOME\Desktop\AEPL_Backup_XXXXXXXX_XXXXXX"
$appDir    = "D:\Learning\StudentInvoicemanagement"

# Restore database and encryption key
Copy-Item -Path "$backupDir\data\invoices.db" -Destination "$appDir\data\invoices.db" -Force
Copy-Item -Path "$backupDir\data\.db_key"     -Destination "$appDir\data\.db_key"     -Force

# Restore generated PDFs
Copy-Item -Path "$backupDir\data\pdfs\*"      -Destination "$appDir\data\pdfs\"       -Force

# Restore institute branding (only if you customised these)
Copy-Item -Path "$backupDir\configuration.ini" -Destination "$appDir\configuration.ini" -Force
Copy-Item -Path "$backupDir\assets\logo.jpeg"  -Destination "$appDir\assets\logo.jpeg"  -Force

Write-Host "Data restored successfully." -ForegroundColor Green
```

#### Step 6 — Launch and Verify

1. Start the application:
   ```powershell
   cd D:\Learning\StudentInvoicemanagement
   .\.venv\Scripts\python.exe main.py
   ```
   Or double-click the `.exe` if using the packaged version.

2. **Verify the following:**
   - [ ] Login works with your existing credentials (admin/staff)
   - [ ] Admin Dashboard shows all your previous invoices
   - [ ] Opening an invoice shows the correct student and fee details
   - [ ] PDF generation still works (try printing an existing invoice)
   - [ ] The PDF header shows your correct institute banner

#### Step 7 — Clean Up

Once you've confirmed everything works:

- Keep the backup folder for at least a few days as a safety net
- Delete the old version folder (if you renamed it in Step 4B)

---

### Troubleshooting

| Problem | Cause | Fix |
|---|---|---|
| "Database file not found" | `data/invoices.db` not copied | Copy it from your backup |
| "Failed to decrypt database" | `.db_key` missing or wrong | Copy `.db_key` from your backup — it **must** match the DB |
| Login fails (wrong password) | New version seeded a fresh DB | You overwrote the DB — restore from backup |
| PDF header shows wrong logo | `assets/logo.jpeg` not restored | Copy your logo from backup |
| Settings reverted to defaults | `configuration.ini` overwritten | Copy your config from backup |
| "Module not found" error | New dependencies not installed | Run: `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` |

---

### Key Reminders

1. **`invoices.db` and `.db_key` are a pair** — you need BOTH. The database is
   encrypted; without the matching key file, the data is unrecoverable.
2. **Never share `.db_key`** — it is the master key to all your invoice data.
3. **Back up regularly** — not just during updates. Consider scheduling a weekly
   backup of the `data/` folder.
