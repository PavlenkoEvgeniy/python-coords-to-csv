"""Tests for the CSV writer."""

from __future__ import annotations

import csv
from pathlib import Path

from coords_to_csv.domain.coordinate import Coordinate, Hemisphere
from coords_to_csv.domain.line_parser import ParsedPoint
from coords_to_csv.infrastructure.csv_writer import (
    CSV_COLUMNS,
    CsvPointWriter,
    point_row,
)


def sample_point(name: str = "P") -> ParsedPoint:
    return ParsedPoint(
        name=name,
        latitude=Coordinate(23, 56.738, Hemisphere.SOUTH),
        longitude=Coordinate(45, 12.345, Hemisphere.EAST),
    )


def read_rows(path: Path, delimiter: str = ";") -> list[list[str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.reader(handle, delimiter=delimiter))


def test_point_row_layout() -> None:
    assert point_row(sample_point("A")) == [
        "A",
        23,
        56.738,
        "S",
        45,
        12.345,
        "E",
    ]


def test_writes_seven_columns_with_semicolon(tmp_path: Path) -> None:
    path = tmp_path / "result.csv"
    CsvPointWriter().write(path, [sample_point()], ";")

    assert read_rows(path) == [
        ["P", "23", "56.738", "S", "45", "12.345", "E"],
    ]


def test_writes_with_a_custom_delimiter(tmp_path: Path) -> None:
    path = tmp_path / "result.csv"
    CsvPointWriter().write(path, [sample_point()], ",")

    assert read_rows(path, ",")[0][0] == "P"


def test_writes_optional_header(tmp_path: Path) -> None:
    path = tmp_path / "result.csv"
    CsvPointWriter(include_header=True).write(path, [sample_point()], ";")

    rows = read_rows(path)
    assert tuple(rows[0]) == CSV_COLUMNS
    assert rows[1][0] == "P"


def test_creates_parent_directories(tmp_path: Path) -> None:
    path = tmp_path / "nested" / "result.csv"
    CsvPointWriter().write(path, [sample_point()], ";")

    assert path.is_file()


def test_output_starts_with_a_bom(tmp_path: Path) -> None:
    path = tmp_path / "result.csv"
    CsvPointWriter().write(path, [sample_point()], ";")

    assert path.read_bytes().startswith(b"\xef\xbb\xbf")
