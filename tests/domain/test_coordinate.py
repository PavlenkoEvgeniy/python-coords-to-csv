"""Tests for the coordinate value objects."""

from __future__ import annotations

import re

import pytest

from coords_to_csv.domain.coordinate import Coordinate, CoordinateError, Hemisphere


def test_hemisphere_axes() -> None:
    assert Hemisphere.parse("n").is_latitude
    assert Hemisphere.parse(" S ").is_latitude
    assert Hemisphere.parse("e").is_longitude
    assert Hemisphere.parse("W").is_longitude


def test_hemisphere_parse_rejects_unknown_letters() -> None:
    with pytest.raises(CoordinateError) as error:
        Hemisphere.parse("X")
    assert error.value.code == "unknown_hemisphere"


def test_hemisphere_parse_rejects_non_text() -> None:
    with pytest.raises(CoordinateError) as error:
        Hemisphere.parse(None)  # type: ignore[arg-type]
    assert error.value.code == "unknown_hemisphere"


def test_valid_coordinate() -> None:
    coordinate = Coordinate(23, 56.738, Hemisphere.SOUTH)
    assert coordinate.degrees == 23
    assert coordinate.minutes == 56.738
    assert coordinate.hemisphere is Hemisphere.SOUTH


def test_negative_degrees_are_rejected() -> None:
    with pytest.raises(CoordinateError) as error:
        Coordinate(-1, 0.0, Hemisphere.NORTH)
    assert error.value.code == "negative_degrees"


@pytest.mark.parametrize("minutes", [-0.1, 60.0, 60.1])
def test_minutes_out_of_range(minutes: float) -> None:
    with pytest.raises(CoordinateError) as error:
        Coordinate(10, minutes, Hemisphere.NORTH)
    assert error.value.code == "minutes_out_of_range"


def test_latitude_degrees_limit() -> None:
    assert Coordinate(90, 0.0, Hemisphere.NORTH).degrees == 90
    with pytest.raises(CoordinateError) as error:
        Coordinate(91, 0.0, Hemisphere.SOUTH)
    assert error.value.code == "degrees_out_of_range"


def test_longitude_degrees_limit() -> None:
    assert Coordinate(180, 0.0, Hemisphere.EAST).degrees == 180
    with pytest.raises(CoordinateError) as error:
        Coordinate(181, 0.0, Hemisphere.WEST)
    assert error.value.code == "degrees_out_of_range"


def test_from_match_reads_all_three_groups() -> None:
    match = re.compile(r"^(\d+)\s+([\d.,]+)\s+([NSEW])$").match("23 56,738 S")
    assert match is not None
    coordinate = Coordinate.from_match(match)
    assert coordinate == Coordinate(23, 56.738, Hemisphere.SOUTH)


def test_from_match_requires_three_groups() -> None:
    match = re.compile(r"(\d+)").match("12")
    assert match is not None
    with pytest.raises(CoordinateError) as error:
        Coordinate.from_match(match)
    assert error.value.code == "missing_group"


def test_from_match_rejects_empty_groups() -> None:
    match = re.compile(r"^(\d+)?([\d.]*)?([NSEW])?$").match("")
    assert match is not None
    with pytest.raises(CoordinateError) as error:
        Coordinate.from_match(match)
    assert error.value.code == "missing_group"


def test_from_match_rejects_non_numeric_groups() -> None:
    match = re.compile(r"(a)(b)(N)").match("abN")
    assert match is not None
    with pytest.raises(CoordinateError) as error:
        Coordinate.from_match(match)
    assert error.value.code == "non_numeric"


def test_from_match_rejects_non_numeric_minutes() -> None:
    match = re.compile(r"(\d+)(abc)(N)").match("12abcN")
    assert match is not None
    with pytest.raises(CoordinateError) as error:
        Coordinate.from_match(match)
    assert error.value.code == "non_numeric"
