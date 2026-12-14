"""Tests for translated domain-message formatting."""

from __future__ import annotations

from coords_to_csv.domain.line_parser import SkippedLine
from coords_to_csv.domain.pattern import PatternError
from coords_to_csv.infrastructure.i18n import Translator
from coords_to_csv.presentation.messages import format_pattern_error, format_skipped


def test_formats_a_pairing_failure() -> None:
    message = format_skipped(
        Translator("en"),
        SkippedLine(4, "23 56.0 N", "no_pair"),
    )
    assert message == "Line 4: coordinate token without a matching pair"


def test_formats_an_invalid_coordinate() -> None:
    message = format_skipped(
        Translator("ru"),
        SkippedLine(7, "95 0.0 N", "invalid_coordinate", "degrees_out_of_range"),
    )
    assert message == "Строка 7: неверная координата (градусы вне диапазона)"


def test_formats_an_invalid_regex() -> None:
    message = format_pattern_error(Translator("en"), PatternError("invalid_regex", "bad"))
    assert message == "Invalid regular expression: bad"


def test_formats_a_wrong_group_count() -> None:
    message = format_pattern_error(Translator("en"), PatternError("wrong_group_count", "1"))
    assert "exactly 3 capture groups" in message
