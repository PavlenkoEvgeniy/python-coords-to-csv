"""Interface language detection and JSON translation catalogs."""

from __future__ import annotations

import json
import locale
import os
from importlib import resources
from typing import Any

SUPPORTED_LANGUAGES = ("en", "ru")
FALLBACK_LANGUAGE = "en"
LOCALE_ENV_VARS = ("LC_ALL", "LC_MESSAGES", "LANG")


def _catalog_path(language: str) -> Any:
    return resources.files("coords_to_csv").joinpath("locales", f"{language}.json")


def load_catalog(language: str) -> dict[str, str]:
    """Load one translation catalog from package data."""
    with _catalog_path(language).open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"translation catalog {language!r} is not an object")
    catalog: dict[str, str] = {}
    for key, value in data.items():
        if not isinstance(value, str):
            raise ValueError(f"translation {key!r} in {language!r} is not a string")
        catalog[str(key)] = value
    return catalog


def detect_system_language() -> str:
    """Choose the interface language from the operating-system locale."""
    for name in LOCALE_ENV_VARS:
        value = os.environ.get(name)
        if value:
            return "ru" if value.lower().startswith("ru") else FALLBACK_LANGUAGE

    try:
        tag = locale.getlocale()[0] or ""
    except (locale.Error, TypeError, ValueError):
        tag = ""
    return "ru" if tag.lower().startswith("ru") else FALLBACK_LANGUAGE


def resolve_language(configured: str | None) -> str:
    """Resolve a stored language preference to a supported language."""
    if configured in SUPPORTED_LANGUAGES:
        return str(configured)
    return detect_system_language()


class Translator:
    """Look up translated strings, falling back to English."""

    def __init__(self, language: str) -> None:
        self.language = language if language in SUPPORTED_LANGUAGES else FALLBACK_LANGUAGE
        self._catalog = load_catalog(self.language)
        self._fallback = (
            self._catalog if self.language == FALLBACK_LANGUAGE else load_catalog(FALLBACK_LANGUAGE)
        )

    def t(self, key: str, **values: object) -> str:
        """Translate ``key`` and format placeholders with ``values``."""
        template = self._catalog.get(key)
        if template is None:
            template = self._fallback.get(key, key)
        if not values:
            return template
        try:
            return template.format(**values)
        except (IndexError, KeyError, ValueError):
            return template

    def __call__(self, key: str, **values: object) -> str:
        return self.t(key, **values)
