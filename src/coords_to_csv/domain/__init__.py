"""Domain layer: coordinates, coordinate patterns and line parsing."""

from coords_to_csv.domain.coordinate import Coordinate, CoordinateError, Hemisphere
from coords_to_csv.domain.line_parser import (
    LineParser,
    ParsedPoint,
    ParseResult,
    SkippedLine,
    split_fields,
)
from coords_to_csv.domain.pattern import (
    DEFAULT_COORDINATE_PATTERN,
    CoordinatePattern,
    PatternError,
)

__all__ = [
    "DEFAULT_COORDINATE_PATTERN",
    "Coordinate",
    "CoordinateError",
    "CoordinatePattern",
    "Hemisphere",
    "LineParser",
    "ParseResult",
    "ParsedPoint",
    "PatternError",
    "SkippedLine",
    "split_fields",
]
