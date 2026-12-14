"""Shared pytest fixtures."""

from __future__ import annotations

import contextlib
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from coords_to_csv.domain.pattern import CoordinatePattern  # noqa: E402


@pytest.fixture
def default_pattern() -> CoordinatePattern:
    return CoordinatePattern()


@pytest.fixture
def app(tmp_path, monkeypatch):
    """Create a withdrawn application window, skipping when Tk is unavailable."""
    tkinter = pytest.importorskip("tkinter")
    from tkinter import messagebox

    from coords_to_csv.infrastructure.settings_store import Settings, SettingsStore
    from coords_to_csv.presentation import ui

    monkeypatch.setattr(messagebox, "showinfo", lambda *args, **kwargs: None)
    monkeypatch.setattr(messagebox, "showerror", lambda *args, **kwargs: None)
    monkeypatch.setattr(messagebox, "showwarning", lambda *args, **kwargs: None)

    try:
        application = ui.App(
            store=SettingsStore(tmp_path / "settings.json"),
            settings=Settings(language="en", check_updates=False),
        )
    except tkinter.TclError as error:
        pytest.skip(f"Tk is unavailable: {error}")

    application.withdraw()
    yield application
    with contextlib.suppress(tkinter.TclError):
        application.destroy()
