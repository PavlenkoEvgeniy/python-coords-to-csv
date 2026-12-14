"""Centered About and update dialogs."""

from __future__ import annotations

import base64
import tkinter as tk
import webbrowser
from tkinter import ttk

from coords_to_csv import __author__, __email__, __version__
from coords_to_csv.infrastructure.i18n import Translator
from coords_to_csv.infrastructure.icon import load_icon_bytes
from coords_to_csv.infrastructure.update_checker import UpdateInfo
from coords_to_csv.presentation.positioning import center_over_parent


class AboutDialog:
    """A small modal window with version, license and author details."""

    def __init__(self, parent: tk.Wm, translator: Translator) -> None:
        self._translator = translator
        self.window = tk.Toplevel(parent)
        self.window.title(translator("about.title", name=translator("app.title")))
        self.window.resizable(False, False)
        self.window.transient(parent)

        self.window.withdraw()
        self._create_content()
        self.window.deiconify()
        center_over_parent(window=self.window, parent=parent)
        self.window.grab_set()
        self.window.focus_set()

    def _create_content(self) -> None:
        frame = ttk.Frame(self.window, padding="24")
        frame.pack(fill=tk.BOTH, expand=True)

        try:
            photo = tk.PhotoImage(data=base64.b64encode(load_icon_bytes())).subsample(2)
            logo = tk.Label(frame, image=photo, borderwidth=0)
            logo.image = photo  # type: ignore[attr-defined]
            logo.pack(pady=(0, 4))
        except (OSError, tk.TclError):
            pass

        tk.Label(
            frame,
            text=self._translator("app.title"),
            font=("TkDefaultFont", 16, "bold"),
        ).pack(pady=(0, 8))
        ttk.Label(
            frame,
            text=self._translator("about.version", version=__version__),
        ).pack(pady=(0, 14))
        ttk.Separator(frame, orient="horizontal").pack(fill=tk.X, pady=(0, 14))
        ttk.Label(frame, text=self._translator("about.license")).pack(anchor=tk.W, pady=2)
        ttk.Label(frame, text=self._translator("about.copyright")).pack(anchor=tk.W, pady=2)
        ttk.Label(
            frame,
            text=self._translator("about.author", author=__author__),
        ).pack(anchor=tk.W, pady=2)
        ttk.Label(
            frame,
            text=self._translator("about.email", email=__email__),
        ).pack(anchor=tk.W, pady=2)
        ttk.Separator(frame, orient="horizontal").pack(fill=tk.X, pady=14)
        tk.Label(
            frame,
            text=self._translator("about.description"),
            wraplength=380,
            justify=tk.CENTER,
        ).pack(pady=(0, 14))
        ttk.Button(
            frame,
            text=self._translator("about.close"),
            command=self.window.destroy,
        ).pack()


class UpdateDialog:
    """Offer a direct download link for a newer release."""

    def __init__(
        self,
        parent: tk.Wm,
        translator: Translator,
        info: UpdateInfo,
    ) -> None:
        self._translator = translator
        self.info = info
        self.window = tk.Toplevel(parent)
        self.window.title(translator("dialog.update.title"))
        self.window.resizable(False, False)
        self.window.transient(parent)

        self.window.withdraw()
        frame = ttk.Frame(self.window, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(
            frame,
            text=translator(
                "dialog.update.message",
                version=info.version,
                current=__version__,
            ),
            wraplength=420,
            justify=tk.LEFT,
        ).pack(anchor=tk.W)
        ttk.Label(
            frame,
            text=info.download_url,
            foreground="#1b6ec2",
            wraplength=420,
            justify=tk.LEFT,
        ).pack(anchor=tk.W, pady=(10, 16))

        buttons = ttk.Frame(frame)
        buttons.pack(fill=tk.X)
        self.download_button = ttk.Button(
            buttons,
            text=translator("dialog.update.download"),
            command=self._download,
        )
        self.download_button.pack(side=tk.LEFT)
        ttk.Button(
            buttons,
            text=translator("dialog.update.later"),
            command=self.window.destroy,
        ).pack(side=tk.RIGHT)

        self.window.deiconify()
        center_over_parent(window=self.window, parent=parent)
        self.window.bind("<Escape>", lambda _event: self.window.destroy())
        self.window.grab_set()
        self.download_button.focus_set()

    def _download(self) -> None:
        """Open the download in the default browser and close."""
        url = self.info.download_url
        if not url.startswith("https://"):
            url = self.info.release_url
        webbrowser.open(url)
        self.window.destroy()
