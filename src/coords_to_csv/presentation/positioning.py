"""Window positioning helpers for dialogs."""

from __future__ import annotations

import tkinter as tk


def centered_origin(
    container_size: tuple[int, int],
    window_size: tuple[int, int],
) -> tuple[int, int]:
    """Compute the origin that centers a window inside a container."""
    return (
        (container_size[0] - window_size[0]) // 2,
        (container_size[1] - window_size[1]) // 2,
    )


def center_over_parent(
    *,
    window: tk.Wm,
    parent: tk.Wm,
    width: int | None = None,
    height: int | None = None,
) -> None:
    """Position a dialog centered over its parent window.

    The keyword-only arguments make it impossible to swap the dialog and its
    parent by accident and move the main window instead of the dialog.
    """
    window.update_idletasks()
    dialog_width = width if width is not None else window.winfo_reqwidth()
    dialog_height = height if height is not None else window.winfo_reqheight()
    offset_x, offset_y = centered_origin(
        (parent.winfo_width(), parent.winfo_height()),
        (dialog_width, dialog_height),
    )
    x = parent.winfo_rootx() + offset_x
    y = parent.winfo_rooty() + offset_y
    window.geometry(f"{dialog_width}x{dialog_height}+{max(x, 0)}+{max(y, 0)}")
    window.update()
