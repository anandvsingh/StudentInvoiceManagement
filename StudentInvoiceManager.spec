# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec file for Student Invoice Management System.

Build command:
    pyinstaller StudentInvoiceManager.spec --clean
"""

import os
import sys

block_cipher = None

# Project root
ROOT = os.path.abspath(".")

a = Analysis(
    ["main.py"],
    pathex=[ROOT],
    binaries=[],
    datas=[
        # Include configuration.ini alongside the exe
        ("configuration.ini", "."),
        # QSS stylesheet
        ("src/ui/style.qss", "src/ui"),
        # Data directory (gitkeep placeholder — actual DB created at runtime)
        ("data/.gitkeep", "data"),
        # Logs directory placeholder
        ("logs/.gitkeep", "logs"),
    ],
    hiddenimports=[
        "src.config",
        "src.config.settings",
        "src.config.constants",
        "src.utils",
        "src.utils.logger",
        "src.utils.encryption",
        "src.utils.validators",
        "src.utils.formatters",
        "src.database",
        "src.database.models",
        "src.database.connection",
        "src.database.seed",
        "src.services",
        "src.services.auth_service",
        "src.services.invoice_service",
        "src.services.refund_service",
        "src.services.pdf_service",
        "src.ui",
        "src.ui.login_screen",
        "src.ui.main_window",
        "src.ui.admin",
        "src.ui.admin.dashboard",
        "src.ui.admin.reset_password",
        "src.ui.staff",
        "src.ui.staff.staff_main",
        "src.ui.staff.create_invoice",
        "src.ui.staff.create_refund",
        "src.ui.staff.print_invoice",
        "src.ui.widgets",
        "src.ui.widgets.invoice_table",
        # SQLAlchemy dialects
        "sqlalchemy.dialects.sqlite",
        # ReportLab
        "reportlab.graphics",
        "reportlab.lib",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=["runtime_hook.py"],
    excludes=[
        "tkinter",
        "matplotlib",
        "numpy",
        "scipy",
        "pandas",
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="StudentInvoiceManager",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,  # No console window — pure GUI
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="StudentInvoiceManager",
)
