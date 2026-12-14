"""Tests for the JSON settings store and platform paths."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from coords_to_csv.infrastructure import paths
from coords_to_csv.infrastructure import settings_store as settings_module
from coords_to_csv.infrastructure.settings_store import Settings, SettingsStore


def test_missing_file_yields_defaults(tmp_path: Path) -> None:
    store = SettingsStore(tmp_path / "settings.json")
    settings = store.load()

    assert settings == Settings()


def test_round_trip(tmp_path: Path) -> None:
    store = SettingsStore(tmp_path / "nested" / "settings.json")
    original = Settings(
        language="ru",
        delimiter=",",
        coordinate_pattern=r"(\d)(\d)(N)",
        start_line=5,
        check_updates=False,
        window_geometry="800x600+10+20",
    )

    store.save(original)

    assert store.load() == original


def test_saved_file_is_utf8_json(tmp_path: Path) -> None:
    store = SettingsStore(tmp_path / "settings.json")
    store.save(Settings(language="ru", delimiter=","))

    data = json.loads((tmp_path / "settings.json").read_text(encoding="utf-8"))

    assert data["language"] == "ru"
    assert data["delimiter"] == ","
    assert data["start_line"] == 1
    assert data["check_updates"] is True
    assert data["version"] == 1


def test_corrupt_json_yields_defaults(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"
    path.write_text("{not json", encoding="utf-8")

    assert SettingsStore(path).load() == Settings()


def test_invalid_utf8_yields_defaults(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"
    path.write_bytes(b"\xff\xfe\x00")

    assert SettingsStore(path).load() == Settings()


def test_non_object_json_yields_defaults(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"
    path.write_text("[]", encoding="utf-8")

    assert SettingsStore(path).load() == Settings()


def test_invalid_fields_fall_back_individually() -> None:
    settings = Settings.from_mapping(
        {
            "language": "de",
            "delimiter": "|",
            "coordinate_pattern": "",
            "start_line": 0,
            "check_updates": "yes",
            "window_geometry": "not-geometry",
        }
    )

    assert settings.language is None
    assert settings.delimiter == ";"
    assert settings.coordinate_pattern is None
    assert settings.start_line == 1
    assert settings.check_updates is True
    assert settings.window_geometry == ""


def test_non_string_pattern_is_rejected() -> None:
    settings = Settings.from_mapping({"coordinate_pattern": 123})
    assert settings.coordinate_pattern is None


@pytest.mark.parametrize("start_line", [0, -5, "3", 2.5, True, None])
def test_invalid_start_line_falls_back_to_one(start_line) -> None:
    settings = Settings.from_mapping({"start_line": start_line})
    assert settings.start_line == 1


def test_valid_fields_are_kept() -> None:
    settings = Settings.from_mapping(
        {
            "language": "en",
            "delimiter": "\t",
            "coordinate_pattern": r"(\d)(\d)(N)",
            "start_line": 7,
            "check_updates": False,
            "window_geometry": "900x700",
        }
    )

    assert settings.language == "en"
    assert settings.delimiter == "\t"
    assert settings.coordinate_pattern == r"(\d)(\d)(N)"
    assert settings.start_line == 7
    assert settings.check_updates is False
    assert settings.window_geometry == "900x700"


def test_save_failure_removes_the_temporary_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = SettingsStore(tmp_path / "settings.json")

    def failing_replace(source: str, destination: Path) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(settings_module.os, "replace", failing_replace)

    with pytest.raises(OSError):
        store.save(Settings())

    assert list(tmp_path.glob(".settings-*")) == []


def test_save_failure_ignores_unlink_errors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = SettingsStore(tmp_path / "settings.json")

    def failing_replace(source: str, destination: Path) -> None:
        raise OSError("disk full")

    def failing_unlink(path: str) -> None:
        raise OSError("locked")

    monkeypatch.setattr(settings_module.os, "replace", failing_replace)
    monkeypatch.setattr(settings_module.os, "unlink", failing_unlink)

    with pytest.raises(OSError):
        store.save(Settings())


def test_settings_path_uses_config_dir(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv(paths.CONFIG_DIR_ENV, str(tmp_path / "custom"))
    assert paths.settings_path() == tmp_path / "custom" / "settings.json"


def test_linux_config_dir(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv(paths.CONFIG_DIR_ENV, raising=False)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    monkeypatch.setattr(paths.sys, "platform", "linux")

    assert paths.config_dir() == tmp_path / "xdg" / "coords-to-csv"


def test_linux_config_dir_default(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv(paths.CONFIG_DIR_ENV, raising=False)
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    monkeypatch.setattr(paths.sys, "platform", "linux")
    monkeypatch.setattr(paths.Path, "home", lambda: tmp_path)

    assert paths.config_dir() == tmp_path / ".config" / "coords-to-csv"


def test_macos_config_dir(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv(paths.CONFIG_DIR_ENV, raising=False)
    monkeypatch.setattr(paths.sys, "platform", "darwin")
    monkeypatch.setattr(paths.Path, "home", lambda: tmp_path)

    assert paths.config_dir() == (tmp_path / "Library" / "Application Support" / "CoordsToCsv")


def test_windows_config_dir(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv(paths.CONFIG_DIR_ENV, raising=False)
    monkeypatch.setattr(paths.sys, "platform", "win32")
    monkeypatch.setenv("APPDATA", str(tmp_path / "roaming"))

    assert paths.config_dir() == tmp_path / "roaming" / "CoordsToCsv"


def test_windows_config_dir_without_appdata(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.delenv(paths.CONFIG_DIR_ENV, raising=False)
    monkeypatch.delenv("APPDATA", raising=False)
    monkeypatch.setattr(paths.sys, "platform", "win32")
    monkeypatch.setattr(paths.Path, "home", lambda: tmp_path)

    assert paths.config_dir() == (tmp_path / "AppData" / "Roaming" / "CoordsToCsv")
