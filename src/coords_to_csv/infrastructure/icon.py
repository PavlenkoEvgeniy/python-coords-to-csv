"""Apply the bundled application icon to a Tk window."""

from __future__ import annotations

import base64
import tkinter as tk
from importlib import resources
from typing import Any


def load_icon_bytes() -> bytes:
    """Read the bundled PNG icon."""
    with resources.files("coords_to_csv").joinpath("icon.png").open("rb") as handle:
        return handle.read()


def apply_window_icon(window: Any) -> None:
    """Set the window icon, silently doing nothing when Tk cannot use it.

    The icon is cosmetic; a missing or unsupported PNG must never prevent the
    application from starting.
    """
    try:
        encoded = base64.b64encode(load_icon_bytes())
        image = tk.PhotoImage(data=encoded)
    except (OSError, tk.TclError):
        return
    try:
        window.iconphoto(True, image)
    except tk.TclError:
        return
    window._icon_image = image  # type: ignore[attr-defined]  # keep the image alive
