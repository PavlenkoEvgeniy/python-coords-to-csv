"""Tests for language detection and translation catalogs."""

from __future__ import annotations

import locale

import pytest

from coords_to_csv.infrastructure import i18n
from coords_to_csv.infrastructure.i18n import (
    LOCALE_ENV_VARS,
    Translator,
    detect_system_language,
    load_catalog,
    resolve_language,
)


def clear_locale_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in LOCALE_ENV_VARS:
        monkeypatch.delenv(name, raising=False)


def test_catalogs_have_the_same_keys() -> None:
    english = load_catalog("en")
    russian = load_catalog("ru")
    assert set(english) == set(russian)


def test_catalogs_have_no_empty_values() -> None:
    for language in ("en", "ru"):
        for key, value in load_catalog(language).items():
            assert value.strip(), f"empty translation for {key!r} in {language!r}"


def test_russian_translation() -> None:
    translator = Translator("ru")
    assert translator.language == "ru"
    assert translator("button.run") == "▶ Запустить"
    assert translator("status.done", count=3) == "Готово: записано точек: 3"


def test_unsupported_language_falls_back_to_english() -> None:
    translator = Translator("de")
    assert translator.language == "en"
    assert translator("button.run") == "▶ Run"


def test_missing_translation_falls_back_to_english(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    translator = Translator("ru")
    monkeypatch.setattr(translator, "_catalog", {})
    assert translator("app.title") == "Coordinates TXT → CSV"


def test_unknown_key_is_returned_as_is(monkeypatch: pytest.MonkeyPatch) -> None:
    translator = Translator("en")
    monkeypatch.setattr(translator, "_catalog", {})
    monkeypatch.setattr(translator, "_fallback", {})
    assert translator("missing.key") == "missing.key"


def test_formatting_failure_returns_the_template(monkeypatch: pytest.MonkeyPatch) -> None:
    translator = Translator("en")
    monkeypatch.setitem(translator._catalog, "test.bad", "{missing}")
    assert translator("test.bad", other=1) == "{missing}"


def test_catalog_must_be_an_object(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / "bad.json"
    path.write_text("[]", encoding="utf-8")
    monkeypatch.setattr(i18n, "_catalog_path", lambda _language: path)

    with pytest.raises(ValueError):
        load_catalog("en")


def test_catalog_values_must_be_strings(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / "bad.json"
    path.write_text('{"key": 1}', encoding="utf-8")
    monkeypatch.setattr(i18n, "_catalog_path", lambda _language: path)

    with pytest.raises(ValueError):
        load_catalog("en")


def test_detects_russian_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    clear_locale_environment(monkeypatch)
    monkeypatch.setenv("LANG", "ru_RU.UTF-8")
    assert detect_system_language() == "ru"


def test_environment_priority(monkeypatch: pytest.MonkeyPatch) -> None:
    clear_locale_environment(monkeypatch)
    monkeypatch.setenv("LC_ALL", "C")
    monkeypatch.setenv("LANG", "ru_RU.UTF-8")
    assert detect_system_language() == "en"


def test_detects_language_from_locale(monkeypatch: pytest.MonkeyPatch) -> None:
    clear_locale_environment(monkeypatch)
    monkeypatch.setattr(i18n.locale, "getlocale", lambda: ("ru_RU", "UTF-8"))
    assert detect_system_language() == "ru"


def test_locale_without_a_language_falls_back_to_english(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    clear_locale_environment(monkeypatch)
    monkeypatch.setattr(i18n.locale, "getlocale", lambda: (None, None))
    assert detect_system_language() == "en"


def test_locale_error_falls_back_to_english(monkeypatch: pytest.MonkeyPatch) -> None:
    clear_locale_environment(monkeypatch)

    def failing_locale():
        raise locale.Error("no locale")

    monkeypatch.setattr(i18n.locale, "getlocale", failing_locale)
    assert detect_system_language() == "en"


def test_resolve_explicit_language() -> None:
    assert resolve_language("ru") == "ru"
    assert resolve_language("en") == "en"


def test_resolve_unknown_language_uses_the_system(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(i18n, "detect_system_language", lambda: "ru")
    assert resolve_language("de") == "ru"
    assert resolve_language(None) == "ru"


def test_resolve_auto_uses_the_system(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(i18n, "detect_system_language", lambda: "en")
    assert resolve_language("auto") == "en"
