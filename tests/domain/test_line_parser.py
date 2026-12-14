"""Tests for line tokenization and coordinate pair extraction."""

from __future__ import annotations

import pytest

from coords_to_csv.domain.line_parser import (
    REASON_INVALID_COORDINATE,
    REASON_NO_PAIR,
    LineParser,
    split_fields,
)
from coords_to_csv.domain.pattern import CoordinatePattern


def test_split_fields_uses_tabs_and_wide_gaps() -> None:
    assert split_fields("Point A\t23 56.738 S\t45 12.345 E") == [
        "Point A",
        "23 56.738 S",
        "45 12.345 E",
    ]
    assert split_fields("Point A   23 56.738 S   45 12.345 E") == [
        "Point A",
        "23 56.738 S",
        "45 12.345 E",
    ]
    assert split_fields("23 56.738 S") == ["23 56.738 S"]


def test_split_fields_ignores_empty_columns() -> None:
    assert split_fields("\t \t  ") == []


def test_parses_named_point(default_pattern: CoordinatePattern) -> None:
    result = LineParser(default_pattern).parse("Point A  23 56.738 S  45 12.345 E")
    assert result.point_count == 1
    point = result.points[0]
    assert point.name == "Point A"
    assert (point.latitude.degrees, point.latitude.minutes) == (23, 56.738)
    assert point.latitude.hemisphere.value == "S"
    assert (point.longitude.degrees, point.longitude.minutes) == (45, 12.345)
    assert point.longitude.hemisphere.value == "E"
    assert result.skipped == ()
    assert result.total_lines == 1


def test_parses_comma_minutes_and_blank_name(default_pattern: CoordinatePattern) -> None:
    result = LineParser(default_pattern).parse("23 56,5 N  45 12,25 W")
    assert result.point_count == 1
    assert result.points[0].name == ""
    assert result.points[0].latitude.minutes == 56.5
    assert result.points[0].longitude.minutes == 12.25


def test_multiple_pairs_on_one_line(default_pattern: CoordinatePattern) -> None:
    result = LineParser(default_pattern).parse("P1  1 2.0 N  3 4.0 E  5 6.0 S  7 8.0 W")
    assert result.point_count == 2
    assert result.points[0].name == "P1"
    assert result.points[1].name == ""


def test_header_line_is_skipped_silently(default_pattern: CoordinatePattern) -> None:
    text = "NAME  23 56.738 S  45 12.345 E\nP  23 56.738 S  45 12.345 E"
    result = LineParser(default_pattern).parse(text)
    assert result.point_count == 1
    assert result.skipped == ()


def test_blank_lines_are_ignored(default_pattern: CoordinatePattern) -> None:
    result = LineParser(default_pattern).parse("\n\n   \n")
    assert result.point_count == 0
    assert result.skipped == ()


def test_prose_without_coordinates_is_ignored(default_pattern: CoordinatePattern) -> None:
    result = LineParser(default_pattern).parse("Just a note about the survey")
    assert result.point_count == 0
    assert result.skipped == ()


def test_coordinate_without_pair_is_reported(default_pattern: CoordinatePattern) -> None:
    result = LineParser(default_pattern).parse("P  23 56.0 N")
    assert result.point_count == 0
    assert len(result.skipped) == 1
    assert result.skipped[0].reason_code == REASON_NO_PAIR
    assert result.skipped[0].detail_code == ""
    assert result.skipped[0].line_number == 1


def test_longitude_before_latitude_is_not_a_pair(default_pattern: CoordinatePattern) -> None:
    result = LineParser(default_pattern).parse("P  45 12.0 E  23 56.0 N")
    assert result.point_count == 0
    assert result.skipped[0].reason_code == REASON_NO_PAIR


def test_invalid_coordinate_range_is_reported(default_pattern: CoordinatePattern) -> None:
    result = LineParser(default_pattern).parse("P  95 0.0 N  45 12.0 E")
    assert result.point_count == 0
    assert result.skipped[0].reason_code == REASON_INVALID_COORDINATE
    assert result.skipped[0].detail_code == "degrees_out_of_range"


def test_invalid_minutes_are_reported(default_pattern: CoordinatePattern) -> None:
    result = LineParser(default_pattern).parse("P  23 70.0 N  45 12.0 E")
    assert result.skipped[0].detail_code == "minutes_out_of_range"


def test_non_numeric_groups_are_reported() -> None:
    pattern = CoordinatePattern(r"^([a-z]+)([a-z]+)([A-Z])$")
    result = LineParser(pattern).parse("abcN  defE")
    assert result.point_count == 0
    assert result.skipped[0].reason_code == REASON_INVALID_COORDINATE
    assert result.skipped[0].detail_code == "non_numeric"


def test_custom_pattern_parses_compact_coordinates() -> None:
    pattern = CoordinatePattern(r"^(\d+)d(\d+(?:\.\d+)?)([NSEW])$")
    result = LineParser(pattern).parse("P  23d56.7S  45d12.3E")
    assert result.point_count == 1
    assert result.points[0].latitude.degrees == 23


def test_start_line_skips_earlier_lines(default_pattern: CoordinatePattern) -> None:
    text = "P0  1 2.0 N  3 4.0 E\nP1  5 6.0 N  7 8.0 E\nP2  9 10.0 N  11 12.0 E"
    result = LineParser(default_pattern, start_line=2).parse(text)
    assert [point.name for point in result.points] == ["P1", "P2"]
    assert result.total_lines == 3


def test_start_line_beyond_the_document(default_pattern: CoordinatePattern) -> None:
    result = LineParser(default_pattern, start_line=10).parse("P  1 2.0 N  3 4.0 E")
    assert result.point_count == 0
    assert result.skipped == ()
    assert result.total_lines == 1


@pytest.mark.parametrize("start_line", [0, -1, 1.5, "1", True])
def test_invalid_start_line_is_rejected(start_line) -> None:
    with pytest.raises(ValueError):
        LineParser(CoordinatePattern(), start_line)


def test_line_numbers_count_skipped_lines(default_pattern: CoordinatePattern) -> None:
    text = "\nHEADER\nP  23 56.0 N\n"
    result = LineParser(default_pattern).parse(text)
    assert result.total_lines == 3
    assert result.skipped[0].line_number == 3
    assert result.skipped[0].text == "P  23 56.0 N"
