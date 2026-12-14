"""Tkinter interface."""

from __future__ import annotations

import contextlib
import queue
import sys
import threading
import tkinter as tk
from collections.abc import Callable
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from coords_to_csv import __version__
from coords_to_csv.application.convert import ConvertTxtToCsv
from coords_to_csv.domain.pattern import (
    DEFAULT_COORDINATE_PATTERN,
    CoordinatePattern,
    PatternError,
)
from coords_to_csv.infrastructure.csv_writer import CsvPointWriter
from coords_to_csv.infrastructure.i18n import (
    SUPPORTED_LANGUAGES,
    Translator,
    resolve_language,
)
from coords_to_csv.infrastructure.icon import apply_window_icon
from coords_to_csv.infrastructure.settings_store import (
    GEOMETRY_RE,
    Settings,
    SettingsStore,
)
from coords_to_csv.infrastructure.text_reader import FileTextReader
from coords_to_csv.infrastructure.update_checker import UpdateInfo, check_for_update
from coords_to_csv.presentation.dialogs import AboutDialog, UpdateDialog
from coords_to_csv.presentation.messages import format_pattern_error, format_skipped

DEFAULT_GEOMETRY = "900x700"
MINIMUM_SIZE = (720, 560)


class App(tk.Tk):
    """The main application window."""

    def __init__(
        self,
        *,
        store: SettingsStore | None = None,
        settings: Settings | None = None,
    ) -> None:
        super().__init__()
        self._store = store or SettingsStore()
        self._settings = settings if settings is not None else self._store.load()
        self._language_explicit = self._settings.language in SUPPORTED_LANGUAGES
        self._language = resolve_language(self._settings.language)
        self._translator = Translator(self._language)
        self._status_key = "status.ready"
        self._status_values: dict[str, object] = {}
        self._texts: list[tuple[tk.Widget, str]] = []
        self._save_after_id: str | None = None
        self._poll_after_id: str | None = None
        self._update_check_after_id: str | None = None
        self._update_check_running = False
        self._messages: queue.Queue[Callable[[], None]] = queue.Queue()

        self.txt_path = tk.StringVar()
        self.csv_path = tk.StringVar()
        self.delimiter = tk.StringVar(value=self._settings.delimiter)
        self.start_line = tk.StringVar(value=str(self._settings.start_line))
        self.check_updates_var = tk.BooleanVar(value=self._settings.check_updates)
        self.pattern = tk.StringVar(
            value=self._settings.coordinate_pattern or DEFAULT_COORDINATE_PATTERN
        )
        self.validation = tk.StringVar()
        self.status = tk.StringVar()
        self._language_var = tk.StringVar(value=self._language)

        self._build_ui()
        self._apply_geometry()
        self._retranslate()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.bind("<Configure>", self._on_configure)
        self._update_check_after_id = self.after(2500, self._maybe_check_updates)
        apply_window_icon(self)

    # ------------------------------------------------------------------ UI

    def _register_text(self, widget: tk.Widget, key: str) -> tk.Widget:
        self._texts.append((widget, key))
        return widget

    def _build_ui(self) -> None:
        pad = {"padx": 8, "pady": 4}

        menubar = tk.Menu(self, tearoff=0)
        language_menu = tk.Menu(menubar, tearoff=0)
        language_menu.add_radiobutton(
            label="",
            variable=self._language_var,
            value="en",
            command=self._on_language_change,
        )
        language_menu.add_radiobutton(
            label="",
            variable=self._language_var,
            value="ru",
            command=self._on_language_change,
        )
        menubar.add_cascade(label="", menu=language_menu)

        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="", command=self.check_updates_now)
        help_menu.add_checkbutton(label="", variable=self.check_updates_var)
        help_menu.add_separator()
        help_menu.add_command(label="", command=self.show_about)
        menubar.add_cascade(label="", menu=help_menu)

        self.config(menu=menubar)
        self._menubar = menubar
        self._language_menu = language_menu
        self._help_menu = help_menu

        source_frame = ttk.LabelFrame(self, text="")
        source_frame.pack(fill="x", **pad)
        self._register_text(source_frame, "frame.source")
        ttk.Entry(source_frame, textvariable=self.txt_path).pack(
            side="left", fill="x", expand=True, padx=(8, 4), pady=8
        )
        self._register_text(
            ttk.Button(source_frame, command=self.choose_txt),
            "button.browse",
        ).pack(side="right", padx=(0, 8), pady=8)

        output_frame = ttk.LabelFrame(self, text="")
        output_frame.pack(fill="x", **pad)
        self._register_text(output_frame, "frame.output")
        ttk.Entry(output_frame, textvariable=self.csv_path).pack(
            side="left", fill="x", expand=True, padx=(8, 4), pady=8
        )
        self._register_text(
            ttk.Button(output_frame, command=self.choose_csv),
            "button.browse",
        ).pack(side="right", padx=(0, 8), pady=8)

        options_frame = ttk.LabelFrame(self, text="")
        options_frame.pack(fill="x", **pad)
        self._register_text(options_frame, "frame.options")
        options_frame.columnconfigure(1, weight=1)

        self._register_text(ttk.Label(options_frame), "label.delimiter").grid(
            row=0, column=0, sticky="w", padx=8, pady=6
        )
        ttk.Combobox(
            options_frame,
            textvariable=self.delimiter,
            width=6,
            state="readonly",
            values=[";", ",", "\t"],
        ).grid(row=0, column=1, sticky="w", padx=4, pady=6)

        self._register_text(ttk.Label(options_frame), "label.start_line").grid(
            row=1, column=0, sticky="w", padx=8, pady=(0, 6)
        )
        ttk.Spinbox(
            options_frame,
            from_=1,
            to=1_000_000,
            width=8,
            textvariable=self.start_line,
        ).grid(row=1, column=1, sticky="w", padx=4, pady=(0, 6))

        self._register_text(ttk.Label(options_frame), "label.pattern").grid(
            row=2, column=0, sticky="w", padx=8, pady=(0, 6)
        )
        ttk.Entry(options_frame, textvariable=self.pattern).grid(
            row=2, column=1, sticky="ew", padx=4, pady=(0, 6)
        )
        self._register_text(
            ttk.Button(options_frame, command=self.restore_default_pattern),
            "button.restore_default",
        ).grid(row=2, column=2, sticky="e", padx=(4, 8), pady=(0, 6))

        ttk.Label(options_frame, textvariable=self.validation, foreground="#b00020").grid(
            row=3, column=0, columnspan=3, sticky="w", padx=8
        )
        self._register_text(ttk.Label(options_frame, foreground="gray"), "label.pattern_hint").grid(
            row=4, column=0, columnspan=3, sticky="w", padx=8, pady=(2, 2)
        )
        self._register_text(ttk.Label(options_frame, foreground="gray"), "label.columns_hint").grid(
            row=5, column=0, columnspan=3, sticky="w", padx=8, pady=(0, 6)
        )
        self._register_text(
            ttk.Button(options_frame, command=self.reset_settings),
            "button.reset_settings",
        ).grid(row=6, column=0, columnspan=3, sticky="w", padx=8, pady=(0, 6))

        run_frame = ttk.Frame(self)
        run_frame.pack(fill="x", **pad)
        self.run_button = self._register_text(
            ttk.Button(run_frame, command=self.run),
            "button.run",
        )
        self.run_button.pack(side="left", padx=8, pady=6)
        self._register_text(
            ttk.Button(run_frame, command=self.clear_log),
            "button.clear_log",
        ).pack(side="left", padx=4)

        log_frame = ttk.LabelFrame(self, text="")
        log_frame.pack(fill="both", expand=True, **pad)
        self._register_text(log_frame, "frame.log")
        self.log_text = tk.Text(log_frame, wrap="word", height=12)
        self.log_text.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=8)
        scrollbar = ttk.Scrollbar(log_frame, orient="vertical", command=self.log_text.yview)
        scrollbar.pack(side="right", fill="y", padx=(0, 8), pady=8)
        self.log_text.configure(yscrollcommand=scrollbar.set)

        ttk.Label(
            self,
            textvariable=self.status,
            anchor="w",
            relief="sunken",
        ).pack(fill="x", side="bottom")

        self.pattern.trace_add("write", self._on_pattern_changed)
        self.start_line.trace_add("write", self._on_start_line_changed)
        self.delimiter.trace_add("write", self._schedule_save)
        self.check_updates_var.trace_add("write", self._schedule_save)

    def _apply_geometry(self) -> None:
        geometry = self._settings.window_geometry
        self.geometry(geometry if GEOMETRY_RE.fullmatch(geometry) else DEFAULT_GEOMETRY)
        self.minsize(*MINIMUM_SIZE)

    def _retranslate(self) -> None:
        translate = self._translator
        self.title(translate("app.title"))
        for widget, key in self._texts:
            with contextlib.suppress(tk.TclError):
                widget.configure(text=translate(key))
        self._menubar.entryconfigure(0, label=translate("app.language_menu"))
        self._menubar.entryconfigure(1, label=translate("menu.help"))
        self._language_menu.entryconfigure(0, label=translate("language.en"))
        self._language_menu.entryconfigure(1, label=translate("language.ru"))
        self._help_menu.entryconfigure(0, label=translate("menu.help.check_updates"))
        self._help_menu.entryconfigure(1, label=translate("menu.help.check_updates_auto"))
        self._help_menu.entryconfigure(3, label=translate("menu.help.about"))
        self._set_status(self._status_key, **self._status_values)
        self._validate_inputs()

    def _set_status(self, key: str, **values: object) -> None:
        self._status_key = key
        self._status_values = values
        self.status.set(self._translator(key, **values))

    def _on_language_change(self) -> None:
        language = self._language_var.get()
        if language not in SUPPORTED_LANGUAGES:
            return
        if language == self._language:
            self._language_explicit = True
            self._save_settings()
            return
        self._language = language
        self._language_explicit = True
        self._translator = Translator(language)
        self._settings.language = language
        self._retranslate()
        self._save_settings()

    def _on_pattern_changed(self, *_args: object) -> None:
        self._validate_inputs()
        self._schedule_save()

    def _on_start_line_changed(self, *_args: object) -> None:
        self._validate_inputs()
        self._schedule_save()

    def _on_configure(self, event: tk.Event) -> None:
        if event.widget is self:
            self._schedule_save()

    def _schedule_save(self, *_args: object) -> None:
        if self._save_after_id is not None:
            with contextlib.suppress(tk.TclError):
                self.after_cancel(self._save_after_id)
        self._save_after_id = self.after(500, self._autosave)

    def _autosave(self) -> None:
        self._save_after_id = None
        self._save_settings()

    def reset_settings(self) -> None:
        """Restore every setting to its default value and save it."""
        self._settings = Settings()
        self._language_explicit = False
        self._language = resolve_language(self._settings.language)
        self._translator = Translator(self._language)
        self._language_var.set(self._language)
        self.delimiter.set(self._settings.delimiter)
        self.start_line.set(str(self._settings.start_line))
        self.check_updates_var.set(self._settings.check_updates)
        self.pattern.set(DEFAULT_COORDINATE_PATTERN)
        self._apply_geometry()
        if self._update_check_after_id is not None:
            with contextlib.suppress(tk.TclError):
                self.after_cancel(self._update_check_after_id)
        self._update_check_after_id = self.after(2500, self._maybe_check_updates)
        self._retranslate()
        self._save_settings()
        self._set_status("status.settings_reset")

    # ------------------------------------------------------------- dialogs

    def show_about(self) -> None:
        """Show the About dialog centered over the main window."""
        AboutDialog(self, self._translator)

    def _maybe_check_updates(self) -> None:
        """Run the automatic update check when the option is enabled."""
        self._update_check_after_id = None
        if self.check_updates_var.get():
            self._start_update_check(manual=False)

    def check_updates_now(self) -> None:
        """Run an update check requested from the menu."""
        self._start_update_check(manual=True)

    def _start_update_check(self, manual: bool) -> None:
        if self._update_check_running:
            return
        if not manual and not self.check_updates_var.get():
            return
        self._update_check_running = True
        if manual:
            self._set_status("status.checking_updates")
        self._ensure_polling()
        threading.Thread(
            target=self._update_worker,
            args=(manual,),
            daemon=True,
        ).start()

    def _update_worker(self, manual: bool) -> None:
        try:
            info = check_for_update()
        except Exception as error:  # noqa: BLE001 - network failures are reported
            detail = str(error)
            self._messages.put(lambda detail=detail: self._on_update_result(manual, None, detail))
            return
        self._messages.put(lambda: self._on_update_result(manual, info, None))

    def _on_update_result(
        self,
        manual: bool,
        info: UpdateInfo | None,
        error: str | None,
    ) -> None:
        self._update_check_running = False
        if manual and self._status_key == "status.checking_updates":
            self._set_status("status.ready")

        if error:
            if manual:
                messagebox.showwarning(
                    self._translator("dialog.update_failed.title"),
                    self._translator("dialog.update_failed.message", error=error),
                )
            return

        if info is not None:
            UpdateDialog(self, self._translator, info)
        elif manual:
            messagebox.showinfo(
                self._translator("dialog.update_latest.title"),
                self._translator(
                    "dialog.update_latest.message",
                    version=__version__,
                ),
            )

    def _start_line_value(self) -> int | None:
        try:
            value = int(self.start_line.get().strip())
        except (TypeError, ValueError):
            return None
        return value if value >= 1 else None

    def _validate_inputs(self) -> bool:
        pattern_error: str | None = None
        try:
            CoordinatePattern(self.pattern.get())
        except PatternError as error:
            pattern_error = format_pattern_error(self._translator, error)

        if pattern_error is not None:
            self.validation.set(pattern_error)
        elif self._start_line_value() is None:
            self.validation.set(self._translator("error.invalid_start_line"))
        else:
            self.validation.set("")

        valid = pattern_error is None and self._start_line_value() is not None
        self.run_button.state(["!disabled"] if valid else ["disabled"])
        return valid

    def restore_default_pattern(self) -> None:
        self.pattern.set(DEFAULT_COORDINATE_PATTERN)

    # -------------------------------------------------------------- dialogs

    def choose_txt(self) -> None:
        path = filedialog.askopenfilename(
            title=self._translator("dialog.choose_txt_title"),
            filetypes=[
                (self._translator("filetype.text"), "*.txt"),
                (self._translator("filetype.all"), "*.*"),
            ],
        )
        if path:
            self.txt_path.set(path)
            if not self.csv_path.get():
                self.csv_path.set(str(Path(path).with_suffix(".csv")))

    def choose_csv(self) -> None:
        path = filedialog.asksaveasfilename(
            title=self._translator("dialog.choose_csv_title"),
            defaultextension=".csv",
            filetypes=[
                (self._translator("filetype.csv"), "*.csv"),
                (self._translator("filetype.all"), "*.*"),
            ],
        )
        if path:
            self.csv_path.set(path)

    def _warning(self, key: str, **values: object) -> None:
        messagebox.showwarning(
            self._translator("dialog.warning"),
            self._translator(key, **values),
        )

    def _error(self, key: str, **values: object) -> None:
        messagebox.showerror(
            self._translator("dialog.error"),
            self._translator(key, **values),
        )

    # ----------------------------------------------------------- conversion

    def run(self) -> None:
        source = self.txt_path.get().strip()
        target = self.csv_path.get().strip()

        if not source:
            self._warning("message.choose_txt")
            return
        if not Path(source).is_file():
            self._error("message.txt_missing", path=source)
            return
        if not target:
            self._warning("message.choose_csv")
            return

        start_line = self._start_line_value()
        if start_line is None:
            messagebox.showerror(
                self._translator("dialog.error"),
                self._translator("error.invalid_start_line"),
            )
            return

        try:
            pattern = CoordinatePattern(self.pattern.get())
        except PatternError as error:
            messagebox.showerror(
                self._translator("dialog.error"),
                format_pattern_error(self._translator, error),
            )
            return

        delimiter = self.delimiter.get() or ";"
        self.run_button.state(["disabled"])
        self._set_status("status.processing")
        self.log("=" * 60)
        self.log(self._translator("log.source", path=source))
        self.log(self._translator("log.output", path=target))
        self.log(self._translator("log.delimiter", delimiter=repr(delimiter)))
        self.log(self._translator("log.start_line", line=start_line))
        self._ensure_polling()

        thread = threading.Thread(
            target=self._worker,
            args=(source, target, delimiter, pattern, start_line),
            daemon=True,
        )
        thread.start()

    def _worker(
        self,
        source: str,
        target: str,
        delimiter: str,
        pattern: CoordinatePattern,
        start_line: int,
    ) -> None:
        translator = self._translator
        try:
            result = ConvertTxtToCsv(FileTextReader(), CsvPointWriter()).convert(
                Path(source),
                Path(target),
                pattern,
                delimiter,
                start_line,
            )
            self._post_message(translator("log.encoding", encoding=result.encoding))
            self._post_message(translator("log.parsed", count=result.parsed.point_count))
            for skipped in result.parsed.skipped:
                self._post_message(format_skipped(translator, skipped))
            if not result.parsed.points:
                self._post_message(translator("log.no_points"))
                self._finish("status.no_data", ok=False)
                return
            self._finish("status.done", ok=True, count=result.parsed.point_count)
        except Exception as error:  # noqa: BLE001 - surface any failure in the UI
            self._post_message(translator("log.error", detail=error))
            self._finish("status.error", ok=False)

    def _post_message(self, message: str) -> None:
        self._messages.put(lambda text=message: self.log(text))

    def _ensure_polling(self) -> None:
        if self._poll_after_id is None:
            self._poll_after_id = self.after(50, self._poll_messages)

    def _poll_messages(self) -> None:
        self._poll_after_id = None
        try:
            while True:
                callback = self._messages.get_nowait()
                callback()
        except queue.Empty:
            pass
        self._ensure_polling()

    def _finish(self, key: str, *, ok: bool, **values: object) -> None:
        self._messages.put(lambda: self._apply_finish(key, ok, dict(values)))

    def _apply_finish(self, key: str, ok: bool, values: dict[str, object]) -> None:
        self.run_button.state(["!disabled"])
        self._set_status(key, **values)
        message = self._translator(key, **values)
        if ok:
            messagebox.showinfo(self._translator("dialog.done"), message)
        else:
            messagebox.showerror(self._translator("dialog.error"), message)

    # ------------------------------------------------------------- logging

    def log(self, message: str) -> None:
        """Append a line to the log pane."""
        self.log_text.insert("end", message + "\n")
        self.log_text.see("end")

    def clear_log(self) -> None:
        """Clear the log pane."""
        self.log_text.delete("1.0", "end")

    # ------------------------------------------------------------ settings

    def _current_settings(self) -> Settings:
        pattern = self.pattern.get().strip() or DEFAULT_COORDINATE_PATTERN
        current_geometry = self.geometry()
        geometry = (
            current_geometry
            if GEOMETRY_RE.fullmatch(current_geometry)
            else self._settings.window_geometry
        )
        return Settings(
            language=self._language if self._language_explicit else None,
            delimiter=self.delimiter.get() or ";",
            coordinate_pattern=None if pattern == DEFAULT_COORDINATE_PATTERN else pattern,
            start_line=self._start_line_value() or 1,
            check_updates=bool(self.check_updates_var.get()),
            window_geometry=geometry,
        )

    def _save_settings(self) -> None:
        with contextlib.suppress(OSError):
            self._store.save(self._current_settings())

    def _on_close(self) -> None:
        for after_id in (
            self._save_after_id,
            self._poll_after_id,
            self._update_check_after_id,
        ):
            if after_id is not None:
                with contextlib.suppress(tk.TclError):
                    self.after_cancel(after_id)
        self._save_after_id = None
        self._poll_after_id = None
        self._update_check_after_id = None
        self._save_settings()
        self.destroy()


def run_gui() -> int:
    """Open the main window and run the Tk event loop."""
    try:
        app = App()
    except tk.TclError as error:
        print(error, file=sys.stderr)
        return 1
    app.mainloop()
    return 0
