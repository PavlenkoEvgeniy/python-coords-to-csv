"""Tests for the About and update dialogs."""

from __future__ import annotations

import pytest

from coords_to_csv import __version__
from coords_to_csv.infrastructure.i18n import Translator
from coords_to_csv.infrastructure.update_checker import UpdateInfo
from coords_to_csv.presentation import dialogs


def test_about_dialog_content(app) -> None:
    dialog = dialogs.AboutDialog(app, Translator("en"))
    try:
        assert dialog.window.title() == "About Coordinates TXT → CSV"
        assert dialog.window.winfo_exists()
        labels = [
            child.cget("text")
            for child in dialog.window.winfo_children()[0].winfo_children()
            if child.winfo_class() in {"TLabel", "Label", "TButton"}
        ]
        assert f"Version {__version__}" in labels
        assert "License: MIT" in labels
        assert "Close" in labels
    finally:
        dialog.window.destroy()


def test_about_dialog_survives_a_missing_icon(app, monkeypatch) -> None:
    def failing_load() -> bytes:
        raise OSError("missing icon")

    monkeypatch.setattr(dialogs, "load_icon_bytes", failing_load)

    dialog = dialogs.AboutDialog(app, Translator("ru"))
    try:
        assert dialog.window.title() == "О программе Координаты TXT → CSV"
    finally:
        dialog.window.destroy()


def test_update_dialog_offers_the_download(app, monkeypatch) -> None:
    opened: list[str] = []
    monkeypatch.setattr(dialogs.webbrowser, "open", lambda url: opened.append(url))
    info = UpdateInfo(
        "1.0.1",
        "https://example.com/CoordsToCsv-1.0.1.dmg",
        "https://github.com/example/releases/tag/v1.0.1",
    )

    dialog = dialogs.UpdateDialog(app, Translator("en"), info)
    assert dialog.window.title() == "Update Available"
    assert dialog.download_button.cget("text") == "Download"

    dialog._download()

    assert opened == ["https://example.com/CoordsToCsv-1.0.1.dmg"]


def test_update_dialog_falls_back_to_the_release_page(app, monkeypatch) -> None:
    opened: list[str] = []
    monkeypatch.setattr(dialogs.webbrowser, "open", lambda url: opened.append(url))
    info = UpdateInfo(
        "1.0.1",
        "http://insecure.example.com/file.dmg",
        "https://github.com/example/releases/tag/v1.0.1",
    )

    dialog = dialogs.UpdateDialog(app, Translator("en"), info)
    dialog._download()

    assert opened == ["https://github.com/example/releases/tag/v1.0.1"]


def test_update_dialog_can_be_dismissed(app) -> None:
    info = UpdateInfo("1.0.1", "https://example.com/a.dmg", "https://example.com")
    dialog = dialogs.UpdateDialog(app, Translator("en"), info)

    dialog.window.destroy()

    assert not dialog.window.winfo_exists()


def test_about_dialog_requires_a_parent(app) -> None:
    with pytest.raises(TypeError):
        dialogs.AboutDialog(app)  # type: ignore[call-arg]
