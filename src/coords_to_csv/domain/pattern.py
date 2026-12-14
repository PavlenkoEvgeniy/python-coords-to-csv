"""The configurable pattern that recognises a single coordinate token."""

from __future__ import annotations

import re

DEFAULT_COORDINATE_PATTERN = r"^\s*(\d{1,3})\s+(\d{1,2}(?:[.,]\d+)?)\s*([NSEWnsew])\s*$"


class PatternError(ValueError):
    """A coordinate pattern is unusable.

    ``code`` is a stable identifier that the presentation layer translates.
    ``detail`` carries the underlying regex or group-count information.
    """

    def __init__(self, code: str, detail: str = "") -> None:
        super().__init__(detail or code)
        self.code = code
        self.detail = detail


class CoordinatePattern:
    """A compiled pattern with exactly three capture groups.

    The groups mean degrees, minutes and hemisphere. The pattern is matched
    against one token, not against a whole line.
    """

    def __init__(self, source: str = DEFAULT_COORDINATE_PATTERN) -> None:
        self._source = source
        try:
            compiled = re.compile(source)
        except (re.error, TypeError) as exc:
            raise PatternError("invalid_regex", str(exc)) from exc
        if compiled.groups != 3:
            raise PatternError("wrong_group_count", str(compiled.groups))
        self._compiled = compiled

    @property
    def source(self) -> str:
        """The pattern text as entered by the user."""
        return self._source

    @property
    def is_default(self) -> bool:
        """Whether this is the built-in coordinate pattern."""
        return self._source == DEFAULT_COORDINATE_PATTERN

    def match(self, token: str) -> re.Match[str] | None:
        """Match one token, returning the match object or ``None``."""
        return self._compiled.match(token)

    def __repr__(self) -> str:
        return f"CoordinatePattern({self._source!r})"


def default_pattern() -> CoordinatePattern:
    """Return the built-in coordinate pattern."""
    return CoordinatePattern(DEFAULT_COORDINATE_PATTERN)
