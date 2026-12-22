"""Settings. The host is a constant on purpose: this API must never leave the PC."""

from __future__ import annotations

import os
from pathlib import Path

HOST = "127.0.0.1"
PORT = 8765
REVIEW_THRESHOLD = 0.80

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def data_dir() -> Path:
    """Database and originals live here, outside the code folder.

    Windows: %LOCALAPPDATA%\\DocIntel. DOCINTEL_DATA_DIR overrides it.
    """
    override = os.environ.get("DOCINTEL_DATA_DIR")
    if override:
        folder = Path(override)
    elif os.environ.get("LOCALAPPDATA"):
        folder = Path(os.environ["LOCALAPPDATA"]) / "DocIntel"
    else:
        folder = Path.home() / ".docintel"

    folder = folder.resolve()
    if folder.is_relative_to(PROJECT_ROOT):
        raise RuntimeError(f"The data folder must be outside the code folder: {folder}")
    return folder
