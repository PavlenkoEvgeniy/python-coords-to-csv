"""Infrastructure layer: files, settings, localization and platform paths."""

from coords_to_csv.infrastructure.csv_writer import CsvPointWriter
from coords_to_csv.infrastructure.i18n import (
    FALLBACK_LANGUAGE,
    SUPPORTED_LANGUAGES,
    Translator,
    detect_system_language,
    resolve_language,
)
from coords_to_csv.infrastructure.settings_store import Settings, SettingsStore
from coords_to_csv.infrastructure.text_reader import FileTextReader

__all__ = [
    "FALLBACK_LANGUAGE",
    "SUPPORTED_LANGUAGES",
    "CsvPointWriter",
    "FileTextReader",
    "Settings",
    "SettingsStore",
    "Translator",
    "detect_system_language",
    "resolve_language",
]
