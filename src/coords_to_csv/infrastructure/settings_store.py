"""Load and save user settings as an atomically written JSON file."""

from __future__ import annotations

import contextlib
import json
import os
import re
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from coords_to_csv.infrastructure.paths import settings_path

SETTINGS_VERSION = 1
ALLOWED_DELIMITERS = (";", ",", "\t")
ALLOWED_LANGUAGES = ("en", "ru")
GEOMETRY_RE = re.compile(r"^\d{1,5}x\d{1,5}(?:[+-]\d{1,5}[+-]\d{1,5})?$")


@dataclass(slots=True)
class Settings:
    """User-controlled state that survives restarts."""

    language: str | None = None
    delimiter: str = ";"
    coordinate_pattern: str | None = None
    start_line: int = 1
    check_updates: bool = True
    window_geometry: str = ""
    version: int = SETTINGS_VERSION

    @classmethod
    def from_mapping(cls, data: Any) -> Settings:
        """Build settings from decoded JSON, ignoring invalid fields."""
        if not isinstance(data, dict):
            return cls()
        language = data.get("language")
        if language not in ALLOWED_LANGUAGES:
            language = None
        delimiter = data.get("delimiter")
        if delimiter not in ALLOWED_DELIMITERS:
            delimiter = ";"
        pattern = data.get("coordinate_pattern")
        if not isinstance(pattern, str) or not pattern:
            pattern = None
        start_line = data.get("start_line")
        if not isinstance(start_line, int) or isinstance(start_line, bool) or start_line < 1:
            start_line = 1
        check_updates = data.get("check_updates")
        if not isinstance(check_updates, bool):
            check_updates = True
        geometry = data.get("window_geometry")
        if not isinstance(geometry, str) or not GEOMETRY_RE.fullmatch(geometry):
            geometry = ""
        return cls(
            language=language,
            delimiter=delimiter,
            coordinate_pattern=pattern,
            start_line=start_line,
            check_updates=check_updates,
            window_geometry=geometry,
        )

    def to_mapping(self) -> dict[str, Any]:
        """Serializable representation."""
        return {
            "version": self.version,
            "language": self.language,
            "delimiter": self.delimiter,
            "coordinate_pattern": self.coordinate_pattern,
            "start_line": self.start_line,
            "check_updates": self.check_updates,
            "window_geometry": self.window_geometry,
        }


@dataclass
class SettingsStore:
    """A JSON-backed settings store.

    A missing, unreadable or corrupt file yields default settings instead of
    raising; writing replaces the file atomically.
    """

    path: Path = field(default_factory=settings_path)

    def load(self) -> Settings:
        """Read settings, falling back to defaults on any problem."""
        try:
            raw = self.path.read_text(encoding="utf-8")
            data = json.loads(raw)
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            return Settings()
        return Settings.from_mapping(data)

    def save(self, settings: Settings) -> None:
        """Write settings atomically, creating the parent directory."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(settings.to_mapping(), ensure_ascii=False, indent=2)
        descriptor, temporary_name = tempfile.mkstemp(
            prefix=".settings-",
            suffix=".json",
            dir=self.path.parent,
        )
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
                handle.write(payload)
                handle.write("\n")
            os.replace(temporary_name, self.path)
        except BaseException:
            with contextlib.suppress(OSError):
                os.unlink(temporary_name)
            raise
