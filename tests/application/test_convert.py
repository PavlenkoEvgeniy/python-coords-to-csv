"""Tests for the conversion use case."""

from __future__ import annotations

from pathlib import Path

import pytest

from coords_to_csv.application.convert import (
    ConvertTxtToCsv,
    validate_delimiter,
    validate_start_line,
)
from coords_to_csv.domain.pattern import CoordinatePattern


class FakeReader:
    def __init__(self, text: str, encoding: str = "utf-8") -> None:
        self.text = text
        self.encoding = encoding
        self.read_path: Path | None = None

    def read(self, path: Path) -> tuple[str, str]:
        self.read_path = path
        return self.text, self.encoding


class FakeWriter:
    def __init__(self) -> None:
        self.calls: list[tuple[Path, list, str]] = []

    def write(self, path: Path, points, delimiter: str) -> None:
        self.calls.append((path, list(points), delimiter))


def test_convert_parses_and_writes_points() -> None:
    reader = FakeReader("P  23 56.7 S  45 12.3 E")
    writer = FakeWriter()
    service = ConvertTxtToCsv(reader, writer)

    result = service.convert(
        Path("in.txt"),
        Path("out.csv"),
        CoordinatePattern(),
        ";",
    )

    assert result.source == Path("in.txt")
    assert result.target == Path("out.csv")
    assert result.encoding == "utf-8"
    assert result.delimiter == ";"
    assert result.start_line == 1
    assert result.parsed.point_count == 1
    assert reader.read_path == Path("in.txt")
    assert len(writer.calls) == 1
    target, points, delimiter = writer.calls[0]
    assert target == Path("out.csv")
    assert delimiter == ";"
    assert points[0].name == "P"


def test_convert_does_not_write_when_no_points() -> None:
    writer = FakeWriter()
    service = ConvertTxtToCsv(FakeReader("just prose"), writer)

    result = service.convert(Path("in.txt"), Path("out.csv"), CoordinatePattern())

    assert result.parsed.point_count == 0
    assert writer.calls == []


def test_convert_passes_custom_pattern() -> None:
    reader = FakeReader("P  23d56.7S  45d12.3E")
    writer = FakeWriter()
    service = ConvertTxtToCsv(reader, writer)

    result = service.convert(
        Path("in.txt"),
        Path("out.csv"),
        CoordinatePattern(r"^(\d+)d(\d+(?:\.\d+)?)([NSEW])$"),
        ",",
    )

    assert result.parsed.point_count == 1
    assert writer.calls[0][2] == ","


def test_convert_accepts_string_paths() -> None:
    writer = FakeWriter()
    service = ConvertTxtToCsv(FakeReader("P  23 56.7 S  45 12.3 E"), writer)

    result = service.convert("in.txt", "out.csv", CoordinatePattern())  # type: ignore[arg-type]

    assert result.source == Path("in.txt")
    assert result.target == Path("out.csv")


@pytest.mark.parametrize("delimiter", ["", "ab", "\n", "\r\n", None])
def test_invalid_delimiter_is_rejected(delimiter) -> None:
    with pytest.raises(ValueError):
        validate_delimiter(delimiter)


@pytest.mark.parametrize("delimiter", [";", ",", "\t", "|"])
def test_valid_delimiter_is_returned(delimiter: str) -> None:
    assert validate_delimiter(delimiter) == delimiter


def test_convert_rejects_invalid_delimiter() -> None:
    service = ConvertTxtToCsv(FakeReader(""), FakeWriter())
    with pytest.raises(ValueError):
        service.convert(Path("in.txt"), Path("out.csv"), CoordinatePattern(), "ab")


def test_convert_can_start_from_a_later_line() -> None:
    reader = FakeReader("ignored\nP  23 56.7 S  45 12.3 E")
    writer = FakeWriter()
    service = ConvertTxtToCsv(reader, writer)

    result = service.convert(
        Path("in.txt"),
        Path("out.csv"),
        CoordinatePattern(),
        start_line=2,
    )

    assert result.start_line == 2
    assert result.parsed.point_count == 1


@pytest.mark.parametrize("start_line", [0, -1, 1.5, "1", True])
def test_invalid_start_line_is_rejected(start_line) -> None:
    with pytest.raises(ValueError):
        validate_start_line(start_line)


@pytest.mark.parametrize("start_line", [1, 2, 100])
def test_valid_start_line_is_returned(start_line: int) -> None:
    assert validate_start_line(start_line) == start_line


def test_convert_rejects_invalid_start_line() -> None:
    service = ConvertTxtToCsv(FakeReader(""), FakeWriter())
    with pytest.raises(ValueError):
        service.convert(
            Path("in.txt"),
            Path("out.csv"),
            CoordinatePattern(),
            start_line=0,
        )
