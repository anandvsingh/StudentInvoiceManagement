"""
PyInstaller runtime hook — copies bundled user-editable files
(configuration.ini, data/, logs/) next to the .exe on first launch
so they persist between runs and can be edited by the user.
"""

import os
import shutil
import sys


def _copy_if_missing(src: str, dst: str) -> None:
    """Copy *src* to *dst* if *dst* does not already exist."""
    if os.path.exists(dst):
        return
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.isdir(src):
        shutil.copytree(src, dst)
    else:
        shutil.copy2(src, dst)


if getattr(sys, "frozen", False):
    # _MEIPASS is the temp directory where PyInstaller unpacks bundled data
    bundle_dir = sys._MEIPASS  # type: ignore[attr-defined]
    exe_dir = os.path.dirname(sys.executable)

    # configuration.ini — user-editable, lives next to the .exe
    _copy_if_missing(
        os.path.join(bundle_dir, "configuration.ini"),
        os.path.join(exe_dir, "configuration.ini"),
    )

    # data/ directory
    bundled_data = os.path.join(bundle_dir, "data")
    exe_data = os.path.join(exe_dir, "data")
    if os.path.isdir(bundled_data) and not os.path.isdir(exe_data):
        os.makedirs(exe_data, exist_ok=True)

    # logs/ directory
    exe_logs = os.path.join(exe_dir, "logs")
    if not os.path.isdir(exe_logs):
        os.makedirs(exe_logs, exist_ok=True)
