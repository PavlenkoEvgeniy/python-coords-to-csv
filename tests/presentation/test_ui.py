"""Tests for the Tkinter interface."""

from __future__ import annotations

import json
import time
from pathlib import Path

import pytest

tkinter = pytest.importorskip("tkinter")

from coords_to_csv.domain.pattern import DEFAULT_COORDINATE_PATTERN  # noqa: E402
from coords_to_csv.infrastructure.settings_store import (  # noqa: E402
    Settings,
    SettingsStore,
)
from coords_to_csv.infrastructure.update_checker import UpdateInfo  # noqa: E402
from coords_to_csv.presentation import ui as ui_module  # noqa: E402
from coords_to_csv.presentation.ui import App  # noqa: E402

CUSTOM_PATTERN = r"^(\d+)d(\d+(?:\.\d+)?)([NSEW])$"


def wait_until(app: App, predicate, timeout: float = 5.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        app.update()
        if predicate():
            return True
        time.sleep(0.01)
    app.update()
    return bool(predicate())


def create_app(tmp_path: Path, settings: Settings) -> App:
    settings.check_updates = False
    try:
        application = App(
            store=SettingsStore(tmp_path / "settings.json"),
            settings=settings,
        )
    except tkinter.TclError as error:
        pytest.skip(f"Tk is unavailable: {error}")
    application.withdraw()
    return application


class RecordingApp(App):
    """App that records every requested window geometry."""

    def __init__(self, *args, **kwargs) -> None:
        self.geometry_calls: list[str] = []
        super().__init__(*args, **kwargs)

    def geometry(self, spec: str | None = None):
        if spec is not None:
            self.geometry_calls.append(spec)
        return super().geometry(spec)


def create_recording_app(tmp_path: Path, settings: Settings) -> RecordingApp:
    settings.check_updates = False
    try:
        application = RecordingApp(
            store=SettingsStore(tmp_path / "settings.json"),
            settings=settings,
        )
    except tkinter.TclError as error:
        pytest.skip(f"Tk is unavailable: {error}")
    application.withdraw()
    return application


def widget_texts(app: App) -> dict[str, str]:
    texts: dict[str, str] = {}
    for widget, key in app._texts:
        try:
            texts[key] = widget.cget("text")
        except tkinter.TclError:
            continue
    return texts


def test_initial_state(app: App) -> None:
    assert app.title() == "Coordinates TXT → CSV"
    assert app.pattern.get() == DEFAULT_COORDINATE_PATTERN
    assert app.validation.get() == ""
    assert app.delimiter.get() == ";"
    assert app.start_line.get() == "1"
    assert "disabled" not in app.run_button.state()
    assert app.status.get() == "Ready"


def test_invalid_regex_disables_run(app: App) -> None:
    app.pattern.set("(")

    assert "disabled" in app.run_button.state()
    assert app.validation.get().startswith("Invalid regular expression")


def test_wrong_group_count_is_explained(app: App) -> None:
    app.pattern.set(r"(\d+)")

    assert "disabled" in app.run_button.state()
    assert "exactly 3 capture groups" in app.validation.get()


@pytest.mark.parametrize("value", ["0", "-1", "abc", "1.5", ""])
def test_invalid_start_line_disables_run(app: App, value: str) -> None:
    app.start_line.set(value)

    assert "disabled" in app.run_button.state()
    assert "positive whole number" in app.validation.get()


def test_valid_start_line_re_enables_run(app: App) -> None:
    app.start_line.set("3")

    assert "disabled" not in app.run_button.state()
    assert app.validation.get() == ""


def test_run_uses_the_start_line(app: App, tmp_path: Path) -> None:
    source = tmp_path / "points.txt"
    source.write_text(
        "First  1 2.0 N  3 4.0 E\nSecond  23 56.738 S  45 12.345 E\n",
        encoding="utf-8",
    )
    target = tmp_path / "result.csv"
    app.txt_path.set(str(source))
    app.csv_path.set(str(target))
    app.start_line.set("2")

    app.run()

    assert wait_until(
        app,
        lambda: target.exists() and "disabled" not in app.run_button.state(),
    )
    assert [row[0] for row in _read_rows(target)] == ["Second"]
    assert "Start line: 2" in app.log_text.get("1.0", "end")


def test_run_reports_an_invalid_start_line(app: App, tmp_path: Path, monkeypatch) -> None:
    source = tmp_path / "points.txt"
    source.write_text("", encoding="utf-8")
    app.txt_path.set(str(source))
    app.csv_path.set(str(tmp_path / "result.csv"))
    app.start_line.set("0")
    messages: list[str] = []
    monkeypatch.setattr(
        ui_module.messagebox,
        "showerror",
        lambda _title, message: messages.append(message),
    )

    app.run()

    assert messages == ["Start line must be a positive whole number."]


def _read_rows(path: Path, delimiter: str = ";") -> list[list[str]]:
    import csv

    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.reader(handle, delimiter=delimiter))


def test_restore_default_pattern(app: App) -> None:
    app.pattern.set(r"(\d+)")
    app.restore_default_pattern()

    assert app.pattern.get() == DEFAULT_COORDINATE_PATTERN
    assert app.validation.get() == ""
    assert "disabled" not in app.run_button.state()


def test_language_switch_retranslates_and_persists(app: App) -> None:
    app._language_var.set("ru")
    app._on_language_change()

    assert app._language == "ru"
    assert app.title() == "Координаты TXT → CSV"
    assert app.status.get() == "Готов к работе"
    texts = widget_texts(app)
    assert texts["button.run"] == "▶ Запустить"
    assert texts["frame.source"] == "1. Исходный TXT файл"
    assert app._menubar.entrycget(1, "label") == "Справка"
    assert app._help_menu.entrycget(0, "label") == "Проверить обновления…"
    assert app._help_menu.entrycget(3, "label") == "О программе"

    data = json.loads(app._store.path.read_text(encoding="utf-8"))
    assert data["language"] == "ru"

    app._language_var.set("en")
    app._on_language_change()
    assert app.title() == "Coordinates TXT → CSV"
    assert widget_texts(app)["button.run"] == "▶ Run"
    assert app._menubar.entrycget(1, "label") == "Help"


def test_language_switch_ignores_unknown_values(app: App) -> None:
    app._language_var.set("de")
    app._on_language_change()
    assert app._language == "en"

    app._language_var.set("en")
    app._on_language_change()
    assert app._language == "en"


def test_choose_txt_fills_the_output_path(app: App, tmp_path: Path, monkeypatch) -> None:
    source = tmp_path / "points.txt"
    source.write_text("", encoding="utf-8")
    monkeypatch.setattr(
        ui_module.filedialog,
        "askopenfilename",
        lambda **_kwargs: str(source),
    )

    app.choose_txt()

    assert app.txt_path.get() == str(source)
    assert app.csv_path.get() == str(source.with_suffix(".csv"))


def test_choose_txt_keeps_an_existing_output_path(app: App, tmp_path: Path, monkeypatch) -> None:
    source = tmp_path / "points.txt"
    source.write_text("", encoding="utf-8")
    app.csv_path.set("keep.csv")
    monkeypatch.setattr(
        ui_module.filedialog,
        "askopenfilename",
        lambda **_kwargs: str(source),
    )

    app.choose_txt()

    assert app.csv_path.get() == "keep.csv"


def test_choose_txt_cancel_changes_nothing(app: App, monkeypatch) -> None:
    monkeypatch.setattr(ui_module.filedialog, "askopenfilename", lambda **_kwargs: "")

    app.choose_txt()

    assert app.txt_path.get() == ""
    assert app.csv_path.get() == ""


def test_choose_csv(app: App, tmp_path: Path, monkeypatch) -> None:
    target = tmp_path / "result.csv"
    monkeypatch.setattr(
        ui_module.filedialog,
        "asksaveasfilename",
        lambda **_kwargs: str(target),
    )

    app.choose_csv()

    assert app.csv_path.get() == str(target)


def test_choose_csv_cancel_changes_nothing(app: App, monkeypatch) -> None:
    monkeypatch.setattr(ui_module.filedialog, "asksaveasfilename", lambda **_kwargs: "")

    app.choose_csv()

    assert app.csv_path.get() == ""


def test_run_requires_a_source(app: App, monkeypatch) -> None:
    messages: list[str] = []
    monkeypatch.setattr(
        ui_module.messagebox,
        "showwarning",
        lambda _title, message: messages.append(message),
    )

    app.run()

    assert messages == ["Choose a TXT file."]


def test_run_reports_a_missing_source(app: App, tmp_path: Path, monkeypatch) -> None:
    messages: list[str] = []
    app.txt_path.set(str(tmp_path / "missing.txt"))
    monkeypatch.setattr(
        ui_module.messagebox,
        "showerror",
        lambda _title, message: messages.append(message),
    )

    app.run()

    assert messages and "not found" in messages[0]


def test_run_requires_a_target(app: App, tmp_path: Path, monkeypatch) -> None:
    source = tmp_path / "points.txt"
    source.write_text("", encoding="utf-8")
    messages: list[str] = []
    app.txt_path.set(str(source))
    monkeypatch.setattr(
        ui_module.messagebox,
        "showwarning",
        lambda _title, message: messages.append(message),
    )

    app.run()

    assert messages == ["Choose where to save the CSV."]


def test_run_reports_an_invalid_pattern(app: App, tmp_path: Path, monkeypatch) -> None:
    source = tmp_path / "points.txt"
    source.write_text("", encoding="utf-8")
    app.txt_path.set(str(source))
    app.csv_path.set(str(tmp_path / "result.csv"))
    app.pattern.set("(")
    messages: list[str] = []
    monkeypatch.setattr(
        ui_module.messagebox,
        "showerror",
        lambda _title, message: messages.append(message),
    )

    app.run()

    assert messages and "Invalid regular expression" in messages[0]


def test_run_writes_a_csv(app: App, tmp_path: Path) -> None:
    source = tmp_path / "points.txt"
    source.write_text("Point A  23 56.738 S  45 12.345 E\n", encoding="utf-8")
    target = tmp_path / "result.csv"
    app.txt_path.set(str(source))
    app.csv_path.set(str(target))

    app.run()

    assert wait_until(
        app,
        lambda: target.exists() and "disabled" not in app.run_button.state(),
    )
    assert app.status.get() == "Points written: 1"
    log = app.log_text.get("1.0", "end")
    assert "Detected encoding" in log
    assert "Points parsed: 1" in log
    assert target.read_text(encoding="utf-8-sig").startswith("Point A;23;56.738")


def test_run_without_points_reports_an_error(app: App, tmp_path: Path, monkeypatch) -> None:
    source = tmp_path / "points.txt"
    source.write_text("just prose\n", encoding="utf-8")
    target = tmp_path / "result.csv"
    app.txt_path.set(str(source))
    app.csv_path.set(str(target))
    errors: list[str] = []
    monkeypatch.setattr(
        ui_module.messagebox,
        "showerror",
        lambda _title, message: errors.append(message),
    )

    app.run()

    assert wait_until(
        app,
        lambda: app.status.get() == "No data to write" and "disabled" not in app.run_button.state(),
    )
    assert not target.exists()
    assert errors == ["No data to write"]
    assert "No points found" in app.log_text.get("1.0", "end")


def test_run_reports_worker_failures(app: App, tmp_path: Path, monkeypatch) -> None:
    source = tmp_path / "points.txt"
    source.write_text("", encoding="utf-8")
    app.txt_path.set(str(source))
    app.csv_path.set(str(tmp_path / "result.csv"))

    class FailingService:
        def __init__(self, *_args, **_kwargs) -> None:
            pass

        def convert(self, *_args, **_kwargs):
            raise RuntimeError("boom")

    monkeypatch.setattr(ui_module, "ConvertTxtToCsv", FailingService)

    app.run()

    assert wait_until(
        app,
        lambda: (
            app.status.get() == "Processing failed" and "disabled" not in app.run_button.state()
        ),
    )
    assert "ERROR: boom" in app.log_text.get("1.0", "end")


def test_log_and_clear(app: App) -> None:
    app.log("one")
    app.log("two")
    assert "one\ntwo" in app.log_text.get("1.0", "end")

    app.clear_log()

    assert app.log_text.get("1.0", "end").strip() == ""


def test_close_saves_settings(app: App) -> None:
    app.delimiter.set(",")
    app.pattern.set(CUSTOM_PATTERN)
    app.start_line.set("3")
    app._language_var.set("ru")
    app._on_language_change()

    app._on_close()

    data = json.loads(app._store.path.read_text(encoding="utf-8"))
    assert data["language"] == "ru"
    assert data["delimiter"] == ","
    assert data["coordinate_pattern"] == CUSTOM_PATTERN
    assert data["start_line"] == 3


def test_default_pattern_is_saved_as_none(app: App) -> None:
    assert app._current_settings().coordinate_pattern is None


def test_automatic_language_is_saved_as_none(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(ui_module, "resolve_language", lambda _language: "en")
    application = create_app(tmp_path, Settings())
    try:
        assert application._current_settings().language is None
    finally:
        application.destroy()


def test_autosaves_changed_settings(app: App) -> None:
    app.delimiter.set(",")
    app.pattern.set(CUSTOM_PATTERN)
    app.start_line.set("4")

    def saved() -> bool:
        if not app._store.path.exists():
            return False
        data = json.loads(app._store.path.read_text(encoding="utf-8"))
        return (
            data["delimiter"] == ","
            and data["coordinate_pattern"] == CUSTOM_PATTERN
            and data["start_line"] == 4
        )

    assert wait_until(app, saved)


def test_reset_settings_restores_defaults(app: App, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ui_module, "resolve_language", lambda _language: "en")
    app.delimiter.set(",")
    app.pattern.set(CUSTOM_PATTERN)
    app.start_line.set("5")
    app._language_var.set("ru")
    app._on_language_change()

    app.reset_settings()

    assert app.delimiter.get() == ";"
    assert app.pattern.get() == DEFAULT_COORDINATE_PATTERN
    assert app.start_line.get() == "1"
    assert app._language == "en"
    assert app.status.get() == "Settings reset to defaults"

    data = json.loads(app._store.path.read_text(encoding="utf-8"))
    assert data["delimiter"] == ";"
    assert data["coordinate_pattern"] is None
    assert data["start_line"] == 1
    assert data["language"] is None


def test_custom_pattern_is_saved(app: App) -> None:
    app.pattern.set(CUSTOM_PATTERN)
    assert app._current_settings().coordinate_pattern == CUSTOM_PATTERN


def test_invalid_geometry_falls_back_to_the_stored_one(app: App, monkeypatch) -> None:
    monkeypatch.setattr(app, "geometry", lambda *_args: "bogus")

    assert app._current_settings().window_geometry == app._settings.window_geometry


def test_settings_save_errors_are_ignored(app: App, monkeypatch) -> None:
    def failing_save(_settings) -> None:
        raise OSError("read-only")

    monkeypatch.setattr(app._store, "save", failing_save)

    app._save_settings()


def test_retranslate_survives_broken_widgets(app: App) -> None:
    class BrokenWidget:
        def configure(self, **_kwargs) -> None:
            raise tkinter.TclError("broken")

    app._texts.append((BrokenWidget(), "frame.source"))  # type: ignore[arg-type]

    app._retranslate()


def test_restores_saved_geometry(tmp_path: Path) -> None:
    application = create_recording_app(
        tmp_path,
        Settings(language="en", window_geometry="800x600+10+20"),
    )
    try:
        assert "800x600+10+20" in application.geometry_calls
    finally:
        application.destroy()


def test_invalid_geometry_uses_the_default(tmp_path: Path) -> None:
    application = create_recording_app(
        tmp_path,
        Settings(language="en", window_geometry="not-a-geometry"),
    )
    try:
        assert application.geometry_calls[-1] == "900x700"
        assert "not-a-geometry" not in application.geometry_calls
    finally:
        application.destroy()


def test_show_about_opens_the_dialog(app: App, monkeypatch) -> None:
    calls: list[tuple[object, object]] = []
    monkeypatch.setattr(
        ui_module,
        "AboutDialog",
        lambda parent, translator: calls.append((parent, translator)),
    )

    app.show_about()

    assert calls == [(app, app._translator)]


def test_check_updates_now_starts_a_manual_check(app: App, monkeypatch) -> None:
    calls: list[bool] = []
    monkeypatch.setattr(app, "_start_update_check", lambda manual: calls.append(manual))

    app.check_updates_now()

    assert calls == [True]


def test_automatic_update_check_respects_the_setting(app: App, monkeypatch) -> None:
    calls: list[bool] = []
    monkeypatch.setattr(app, "_start_update_check", lambda manual: calls.append(manual))

    app.check_updates_var.set(False)
    app._maybe_check_updates()
    assert calls == []

    app.check_updates_var.set(True)
    app._maybe_check_updates()
    assert calls == [False]


def test_update_result_opens_the_download_dialog(app: App, monkeypatch) -> None:
    calls: list[tuple[object, object]] = []
    monkeypatch.setattr(
        ui_module,
        "UpdateDialog",
        lambda parent, translator, info: calls.append((parent, info)),
    )
    info = UpdateInfo(
        "1.0.1",
        "https://example.com/CoordsToCsv-1.0.1.dmg",
        "https://github.com/PavlenkoEvgeniy/python-coords-to-csv/releases/tag/v1.0.1",
    )
    app._update_check_running = True

    app._on_update_result(False, info, None)

    assert calls == [(app, info)]
    assert app._update_check_running is False


def test_update_result_reports_the_latest_version(app: App, monkeypatch) -> None:
    calls: list[tuple[str, str]] = []
    monkeypatch.setattr(
        ui_module.messagebox,
        "showinfo",
        lambda title, message: calls.append((title, message)),
    )
    app._update_check_running = True
    app._set_status("status.checking_updates")

    app._on_update_result(True, None, None)

    assert app.status.get() == "Ready"
    assert calls and "latest version" in calls[0][1]


def test_update_result_reports_errors_for_manual_checks(app: App, monkeypatch) -> None:
    calls: list[tuple[str, str]] = []
    monkeypatch.setattr(
        ui_module.messagebox,
        "showwarning",
        lambda title, message: calls.append((title, message)),
    )
    app._update_check_running = True

    app._on_update_result(True, None, "boom")

    assert app._update_check_running is False
    assert calls and "boom" in calls[0][1]


def test_update_result_is_quiet_for_automatic_checks(app: App, monkeypatch) -> None:
    calls: list[tuple[object, ...]] = []
    monkeypatch.setattr(
        ui_module.messagebox,
        "showwarning",
        lambda *args: calls.append(args),
    )
    monkeypatch.setattr(
        ui_module.messagebox,
        "showinfo",
        lambda *args: calls.append(args),
    )
    app._update_check_running = True

    app._on_update_result(False, None, "boom")

    assert calls == []
    assert app._update_check_running is False


def test_background_update_check_uses_the_message_queue(app: App, monkeypatch) -> None:
    monkeypatch.setattr(ui_module, "check_for_update", lambda: None)

    app.check_updates_now()

    assert wait_until(
        app,
        lambda: app.status.get() == "Ready" and not app._update_check_running,
    )


def test_background_update_check_reports_network_errors(app: App, monkeypatch) -> None:
    def failing_check():
        raise OSError("offline")

    monkeypatch.setattr(ui_module, "check_for_update", failing_check)

    app.check_updates_now()

    assert wait_until(
        app,
        lambda: app.status.get() == "Ready" and not app._update_check_running,
    )


def test_update_check_is_not_started_twice(app: App, monkeypatch) -> None:
    started: list[object] = []
    monkeypatch.setattr(
        ui_module.threading,
        "Thread",
        lambda **kwargs: started.append(kwargs),
    )
    app._update_check_running = True

    app._start_update_check(manual=True)

    assert started == []


def test_automatic_update_check_can_be_disabled(app: App, monkeypatch) -> None:
    started: list[object] = []
    monkeypatch.setattr(
        ui_module.threading,
        "Thread",
        lambda **kwargs: started.append(kwargs),
    )
    app.check_updates_var.set(False)

    app._start_update_check(manual=False)

    assert started == []
    assert app._update_check_running is False


def test_close_saves_the_update_preference(app: App) -> None:
    app.check_updates_var.set(False)

    app._on_close()

    data = json.loads(app._store.path.read_text(encoding="utf-8"))
    assert data["check_updates"] is False


def test_reset_restores_the_update_preference(app: App, monkeypatch) -> None:
    monkeypatch.setattr(ui_module, "resolve_language", lambda _language: "en")
    app.check_updates_var.set(False)

    app.reset_settings()

    assert app.check_updates_var.get() is True


def test_run_gui_enters_the_main_loop(monkeypatch) -> None:
    calls: list[str] = []

    class FakeApp:
        def mainloop(self) -> None:
            calls.append("mainloop")

    monkeypatch.setattr(ui_module, "App", FakeApp)

    assert ui_module.run_gui() == 0
    assert calls == ["mainloop"]


def test_run_gui_reports_tk_failures(monkeypatch) -> None:
    class FailingApp:
        def __init__(self) -> None:
            raise tkinter.TclError("no display")

    monkeypatch.setattr(ui_module, "App", FailingApp)

    assert ui_module.run_gui() == 1
