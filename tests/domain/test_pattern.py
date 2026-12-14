"""Tests for the configurable coordinate pattern."""

from __future__ import annotations

import pytest

from coords_to_csv.domain.pattern import (
    DEFAULT_COORDINATE_PATTERN,
    CoordinatePattern,
    PatternError,
    default_pattern,
)


def test_default_pattern_source() -> None:
    pattern = CoordinatePattern()
    assert pattern.source == DEFAULT_COORDINATE_PATTERN
    assert pattern.is_default
    assert default_pattern().is_default


def test_default_pattern_matches_a_coordinate() -> None:
    pattern = CoordinatePattern()
    assert pattern.match("23 56.738 S") is not None
    assert pattern.match("  23 56,738 s  ") is not None
    assert pattern.match("Point") is None


def test_custom_pattern_with_three_groups() -> None:
    pattern = CoordinatePattern(r"^(\d+)deg(\d+(?:\.\d+)?)([NSEW])$")
    assert not pattern.is_default
    match = pattern.match("23deg56.7N")
    assert match is not None
    assert match.group(3) == "N"


def test_invalid_regex_is_reported() -> None:
    with pytest.raises(PatternError) as error:
        CoordinatePattern("(")
    assert error.value.code == "invalid_regex"
    assert error.value.detail


def test_wrong_group_count_is_reported() -> None:
    with pytest.raises(PatternError) as error:
        CoordinatePattern(r"(\d+)")
    assert error.value.code == "wrong_group_count"
    assert error.value.detail == "1"


def test_too_many_groups_is_reported() -> None:
    with pytest.raises(PatternError) as error:
        CoordinatePattern(r"(\d)(\d)(\d)(\d)")
    assert error.value.code == "wrong_group_count"


def test_non_text_pattern_is_reported() -> None:
    with pytest.raises(PatternError) as error:
        CoordinatePattern(None)  # type: ignore[arg-type]
    assert error.value.code == "invalid_regex"


def test_repr_contains_source() -> None:
    pattern = CoordinatePattern(r"(\d+)(\d+)(N)")
    rendered = repr(pattern)
    assert "CoordinatePattern" in rendered
    assert "(N)" in rendered
