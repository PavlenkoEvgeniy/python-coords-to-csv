"""Coordinate value objects.

A coordinate is stored exactly as it appears in the source file: whole
degrees, minutes as a decimal number and a compass hemisphere. Converting the
value to decimal degrees is deliberately out of scope; the CSV output keeps
the degrees/minutes/hemisphere layout.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum


class CoordinateError(ValueError):
    """A coordinate could not be built from its captured text.

    ``code`` is a stable identifier that the presentation layer translates.
    """

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class Hemisphere(StrEnum):
    """Compass hemisphere of a coordinate."""

    NORTH = "N"
    SOUTH = "S"
    EAST = "E"
    WEST = "W"

    @property
    def is_latitude(self) -> bool:
        """Whether this hemisphere belongs to a latitude."""
        return self in (Hemisphere.NORTH, Hemisphere.SOUTH)

    @property
    def is_longitude(self) -> bool:
        """Whether this hemisphere belongs to a longitude."""
        return self in (Hemisphere.EAST, Hemisphere.WEST)

    @classmethod
    def parse(cls, text: str) -> Hemisphere:
        """Build a hemisphere from a single-letter string."""
        try:
            return cls(text.strip().upper())
        except (AttributeError, ValueError) as exc:
            raise CoordinateError("unknown_hemisphere") from exc


@dataclass(frozen=True, slots=True)
class Coordinate:
    """A geographic coordinate in degrees, decimal minutes and a hemisphere."""

    degrees: int
    minutes: float
    hemisphere: Hemisphere

    def __post_init__(self) -> None:
        if self.degrees < 0:
            raise CoordinateError("negative_degrees")
        if not 0 <= self.minutes < 60:
            raise CoordinateError("minutes_out_of_range")
        limit = 90 if self.hemisphere.is_latitude else 180
        if self.degrees > limit:
            raise CoordinateError("degrees_out_of_range")

    @classmethod
    def from_match(cls, match: re.Match[str]) -> Coordinate:
        """Build a coordinate from a three-group pattern match.

        Group 1 is degrees, group 2 is minutes (dot or comma decimal
        separator) and group 3 is the hemisphere letter.
        """
        try:
            degrees_text = match.group(1)
            minutes_text = match.group(2)
            hemisphere_text = match.group(3)
        except IndexError as exc:
            raise CoordinateError("missing_group") from exc
        if degrees_text is None or minutes_text is None or hemisphere_text is None:
            raise CoordinateError("missing_group")
        try:
            degrees = int(degrees_text.strip())
            minutes = float(minutes_text.strip().replace(",", "."))
        except (AttributeError, TypeError, ValueError) as exc:
            raise CoordinateError("non_numeric") from exc
        return cls(degrees, minutes, Hemisphere.parse(hemisphere_text))
