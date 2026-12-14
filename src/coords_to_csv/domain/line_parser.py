"""Parse coordinate text into points, recording lines that could not be used."""

from __future__ import annotations

import re
from dataclasses import dataclass

from coords_to_csv.domain.coordinate import Coordinate, CoordinateError
from coords_to_csv.domain.pattern import CoordinatePattern

HEADER_PREFIX = "NAME"

REASON_NO_PAIR = "no_pair"
REASON_INVALID_COORDINATE = "invalid_coordinate"


@dataclass(frozen=True, slots=True)
class ParsedPoint:
    """One point extracted from a line."""

    name: str
    latitude: Coordinate
    longitude: Coordinate


@dataclass(frozen=True, slots=True)
class SkippedLine:
    """A line that contained coordinate-like text but produced no point."""

    line_number: int
    text: str
    reason_code: str
    detail_code: str = ""


@dataclass(frozen=True, slots=True)
class ParseResult:
    """The outcome of parsing one text document."""

    points: tuple[ParsedPoint, ...]
    skipped: tuple[SkippedLine, ...]
    total_lines: int

    @property
    def point_count(self) -> int:
        """Number of points extracted."""
        return len(self.points)


def split_fields(line: str) -> list[str]:
    """Split a line on tabs and runs of two or more spaces.

    A single space inside a coordinate such as ``23 56.738 S`` must not split
    the coordinate, so only wider gaps are treated as column separators.
    """
    parts: list[str] = []
    for chunk in line.split("\t"):
        for piece in re.split(r"\s{2,}", chunk.strip()):
            piece = piece.strip()
            if piece:
                parts.append(piece)
    return parts


class LineParser:
    """Extract latitude/longitude pairs from a text document."""

    def __init__(self, pattern: CoordinatePattern, start_line: int = 1) -> None:
        if not isinstance(start_line, int) or isinstance(start_line, bool) or start_line < 1:
            raise ValueError("start_line must be a positive integer")
        self._pattern = pattern
        self._start_line = start_line

    def parse(self, text: str) -> ParseResult:
        """Parse the document, starting at the configured line."""
        points: list[ParsedPoint] = []
        skipped: list[SkippedLine] = []
        lines = text.splitlines()

        for line_number, raw_line in enumerate(lines, start=1):
            if line_number < self._start_line:
                continue
            line = raw_line.rstrip("\r\n")
            stripped = line.strip()
            if not stripped:
                continue
            if stripped.upper().startswith(HEADER_PREFIX):
                continue

            tokens = split_fields(line)
            if not tokens:
                continue

            matches = [self._pattern.match(token) for token in tokens]
            if not any(match is not None for match in matches):
                # Plain prose without coordinate-like tokens is not reported.
                continue

            coordinates: list[Coordinate | None] = []
            invalid_detail = ""
            for match in matches:
                if match is None:
                    coordinates.append(None)
                    continue
                try:
                    coordinates.append(Coordinate.from_match(match))
                except CoordinateError as exc:
                    coordinates.append(None)
                    invalid_detail = invalid_detail or exc.code

            pairs = self._collect_pairs(coordinates)
            if not pairs:
                if invalid_detail:
                    skipped.append(
                        SkippedLine(
                            line_number,
                            line,
                            REASON_INVALID_COORDINATE,
                            invalid_detail,
                        )
                    )
                else:
                    skipped.append(SkippedLine(line_number, line, REASON_NO_PAIR))
                continue

            first_coordinate_index = pairs[0][0]
            name = " ".join(tokens[:first_coordinate_index]).strip()
            for position, (_, latitude, longitude) in enumerate(pairs):
                points.append(
                    ParsedPoint(
                        name if position == 0 else "",
                        latitude,
                        longitude,
                    )
                )

        return ParseResult(tuple(points), tuple(skipped), len(lines))

    @staticmethod
    def _collect_pairs(
        coordinates: list[Coordinate | None],
    ) -> list[tuple[int, Coordinate, Coordinate]]:
        """Find adjacent latitude/longitude pairs."""
        pairs: list[tuple[int, Coordinate, Coordinate]] = []
        index = 0
        while index + 1 < len(coordinates):
            latitude = coordinates[index]
            longitude = coordinates[index + 1]
            if (
                latitude is not None
                and longitude is not None
                and latitude.hemisphere.is_latitude
                and longitude.hemisphere.is_longitude
            ):
                pairs.append((index, latitude, longitude))
                index += 2
                continue
            index += 1
        return pairs
