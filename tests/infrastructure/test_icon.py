"""Tests for the bundled window icon."""

from __future__ import annotations

import tkinter as tk

import pytest

from coords_to_csv.infrastructure import icon as icon_module


def test_bundled_icon_is_a_png() -> None:
    data = icon_module.load_icon_bytes()
    assert data.startswith(b"\x89PNG\r\n\x1a\n")


def test_applies_the_icon_to_a_window(app) -> None:
    icon_module.apply_window_icon(app)
    assert hasattr(app, "_icon_image")


def test_missing_icon_is_ignored(app, monkeypatch: pytest.MonkeyPatch) -> None:
    def failing_load() -> bytes:
        raise OSError("missing")

    monkeypatch.setattr(icon_module, "load_icon_bytes", failing_load)

    icon_module.apply_window_icon(app)


def test_photoimage_failure_is_ignored(app, monkeypatch: pytest.MonkeyPatch) -> None:
    def failing_photo_image(**_kwargs):
        raise tk.TclError("unsupported")

    monkeypatch.setattr(icon_module.tk, "PhotoImage", failing_photo_image)

    icon_module.apply_window_icon(app)


def test_iconphoto_failure_is_ignored(app) -> None:
    class BadWindow:
        def iconphoto(self, *_args, **_kwargs) -> None:
            raise tk.TclError("unsupported")

    icon_module.apply_window_icon(BadWindow())
