"""Composition root for the console script and ``python -m coords_to_csv``."""

from __future__ import annotations

from collections.abc import Sequence

from coords_to_csv.presentation.cli import main as cli_main


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command line interface or, without arguments, the GUI."""
    return cli_main(argv)
