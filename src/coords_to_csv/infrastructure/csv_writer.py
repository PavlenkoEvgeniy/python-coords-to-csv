"""Write points to a fixed seven-column CSV file."""

from __future__ import annotations

import csv
from collections.abc import Sequence
from pathlib import Path

from coords_to_csv.domain.line_parser import ParsedPoint

CSV_COLUMNS = (
    "Name",
    "LatDeg",
    "LatMin",
    "LatHemi",
    "LonDeg",
    "LonMin",
    "LonHemi",
)
OUTPUT_ENCODING = "utf-8-sig"


def point_row(point: ParsedPoint) -> list[str | int | float]:
    """Build one CSV row in column order A..G."""
    return [
        point.name,
        point.latitude.degrees,
        point.latitude.minutes,
        point.latitude.hemisphere.value,
        point.longitude.degrees,
        point.longitude.minutes,
        point.longitude.hemisphere.value,
    ]


class CsvPointWriter:
    """Write the point list as a UTF-8 (with BOM) CSV file."""

    def __init__(self, include_header: bool = False) -> None:
        self._include_header = include_header

    def write(self, path: Path, points: Sequence[ParsedPoint], delimiter: str) -> None:
        """Write points to ``path``."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="", encoding=OUTPUT_ENCODING) as handle:
            writer = csv.writer(handle, delimiter=delimiter)
            if self._include_header:
                writer.writerow(CSV_COLUMNS)
            for point in points:
                writer.writerow(point_row(point))
