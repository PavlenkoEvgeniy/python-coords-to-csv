"""Platform-specific locations for the settings file."""

from __future__ import annotations

import os
import sys
from pathlib import Path

APP_DIR_NAME = "coords-to-csv"
WINDOWS_DIR_NAME = "CoordsToCsv"
MACOS_DIR_NAME = "CoordsToCsv"
CONFIG_DIR_ENV = "COORDS_TO_CSV_CONFIG_DIR"


def config_dir() -> Path:
    """Return the directory that stores user settings."""
    override = os.environ.get(CONFIG_DIR_ENV)
    if override:
        return Path(override)

    if sys.platform == "win32":
        base = os.environ.get("APPDATA")
        root = Path(base) if base else Path.home() / "AppData" / "Roaming"
        return root / WINDOWS_DIR_NAME

    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / MACOS_DIR_NAME

    base = os.environ.get("XDG_CONFIG_HOME")
    root = Path(base) if base else Path.home() / ".config"
    return root / APP_DIR_NAME


def settings_path() -> Path:
    """Return the path of the settings JSON file."""
    return config_dir() / "settings.json"
