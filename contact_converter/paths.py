"""Resolve file paths for normal Python runs and frozen standalone .app builds."""

from __future__ import annotations

import sys
from pathlib import Path


def package_dir() -> Path:
    """
    Folder containing this package's code and bundled assets.

    When built with PyInstaller, assets live inside the .app bundle (_MEIPASS).
    """
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS) / "contact_converter"
    return Path(__file__).resolve().parent


def static_dir() -> Path:
    """HTML/CSS/JS for the local web UI."""
    return package_dir() / "static"


def staging_dir() -> Path:
    """
    Writable folder for drag-and-dropped files (local web app only).

    Stored in Application Support — not inside the .app bundle (which is read-only).
    """
    base = Path.home() / "Library" / "Application Support" / "Contact Converter"
    base.mkdir(parents=True, exist_ok=True)
    folder = base / "staging"
    folder.mkdir(exist_ok=True)
    return folder
