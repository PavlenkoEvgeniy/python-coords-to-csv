"""The use case that turns a coordinate text file into CSV."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from coords_to_csv.domain.line_parser import LineParser, ParsedPoint, ParseResult
from coords_to_csv.domain.pattern import CoordinatePattern


class TextReader(Protocol):
    """Port for reading a text document."""

    def read(self, path: Path) -> tuple[str, str]:
        """Return the decoded text and the encoding that produced it."""


class PointWriter(Protocol):
    """Port for writing parsed points."""

    def write(self, path: Path, points: Sequence[ParsedPoint], delimiter: str) -> None:
        """Write the points to ``path``."""


@dataclass(frozen=True, slots=True)
class ConversionResult:
    """Everything the presentation layer needs after a conversion run."""

    source: Path
    target: Path
    encoding: str
    delimiter: str
    start_line: int
    parsed: ParseResult


def validate_delimiter(delimiter: str) -> str:
    """Validate the CSV field delimiter and return it."""
    if not isinstance(delimiter, str) or len(delimiter) != 1:
        raise ValueError("delimiter must be a single character")
    if delimiter in "\r\n":
        raise ValueError("delimiter must not be a line break")
    return delimiter


def validate_start_line(start_line: int) -> int:
    """Validate the first line to parse and return it."""
    if not isinstance(start_line, int) or isinstance(start_line, bool) or start_line < 1:
        raise ValueError("start line must be a positive integer")
    return start_line


class ConvertTxtToCsv:
    """Read a text file, parse coordinates and write a CSV file."""

    def __init__(self, reader: TextReader, writer: PointWriter) -> None:
        self._reader = reader
        self._writer = writer

    def convert(
        self,
        source: Path,
        target: Path,
        pattern: CoordinatePattern,
        delimiter: str = ";",
        start_line: int = 1,
    ) -> ConversionResult:
        """Run the conversion.

        A CSV file is written only when at least one point was parsed; an
        existing target file is left untouched when the source yields no
        points.
        """
        validate_delimiter(delimiter)
        validate_start_line(start_line)
        source = Path(source)
        target = Path(target)
        text, encoding = self._reader.read(source)
        parsed = LineParser(pattern, start_line).parse(text)
        if parsed.points:
            self._writer.write(target, parsed.points, delimiter)
        return ConversionResult(
            source=source,
            target=target,
            encoding=encoding,
            delimiter=delimiter,
            start_line=start_line,
            parsed=parsed,
        )
