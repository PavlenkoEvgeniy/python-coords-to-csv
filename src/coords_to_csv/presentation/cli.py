"""Command-line entry point."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from coords_to_csv import __version__
from coords_to_csv.application.convert import ConvertTxtToCsv
from coords_to_csv.domain.pattern import (
    DEFAULT_COORDINATE_PATTERN,
    CoordinatePattern,
    PatternError,
)
from coords_to_csv.infrastructure.csv_writer import CsvPointWriter
from coords_to_csv.infrastructure.i18n import (
    SUPPORTED_LANGUAGES,
    Translator,
    detect_system_language,
)
from coords_to_csv.infrastructure.text_reader import AUTO_ENCODING, FileTextReader
from coords_to_csv.presentation.messages import format_pattern_error, format_skipped

ENCODING_CHOICES = (AUTO_ENCODING, "utf-8", "utf-8-sig", "cp1251")


def _bootstrap_language(argv: Sequence[str]) -> str:
    """Read ``--lang`` before building the localized argument parser."""
    for index, argument in enumerate(argv):
        if argument == "--lang" and index + 1 < len(argv):
            candidate = argv[index + 1]
            if candidate in SUPPORTED_LANGUAGES:
                return candidate
        if argument.startswith("--lang="):
            candidate = argument.split("=", 1)[1]
            if candidate in SUPPORTED_LANGUAGES:
                return candidate
    return detect_system_language()


def build_parser(translator: Translator) -> argparse.ArgumentParser:
    """Build the argument parser with translated help strings."""
    parser = argparse.ArgumentParser(
        prog="coords-to-csv",
        description=translator("cli.description"),
        add_help=False,
    )
    parser.add_argument(
        "-h",
        "--help",
        action="help",
        help=translator("cli.help_help"),
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
        help=translator("cli.version_help"),
    )
    parser.add_argument("input", nargs="?", help=translator("cli.input_help"))
    parser.add_argument("-o", "--output", help=translator("cli.output_help"))
    parser.add_argument("--regex", default=None, help=translator("cli.regex_help"))
    parser.add_argument(
        "--start-line",
        type=int,
        default=1,
        help=translator("cli.start_line_help"),
    )
    parser.add_argument(
        "--delimiter",
        default=";",
        help=translator("cli.delimiter_help"),
    )
    parser.add_argument(
        "--lang",
        choices=SUPPORTED_LANGUAGES,
        default=None,
        help=translator("cli.lang_help"),
    )
    parser.add_argument(
        "--encoding",
        choices=ENCODING_CHOICES,
        default=AUTO_ENCODING,
        help=translator("cli.encoding_help"),
    )
    return parser


def _normalise_delimiter(value: str) -> str:
    """Accept the literal ``\\t`` spelling used on the command line."""
    if value == "\\t":
        return "\t"
    return value


def _convert(args: argparse.Namespace, translator: Translator) -> int:
    source = Path(args.input)
    target = Path(args.output) if args.output else source.with_suffix(".csv")

    if not source.is_file():
        print(translator("cli.source_missing", path=source), file=sys.stderr)
        return 2

    pattern_text = args.regex if args.regex is not None else DEFAULT_COORDINATE_PATTERN
    try:
        pattern = CoordinatePattern(pattern_text)
    except PatternError as exc:
        print(format_pattern_error(translator, exc), file=sys.stderr)
        return 2

    if args.start_line < 1:
        print(translator("error.invalid_start_line"), file=sys.stderr)
        return 2

    try:
        service = ConvertTxtToCsv(
            FileTextReader(args.encoding),
            CsvPointWriter(),
        )
        result = service.convert(
            source,
            target,
            pattern,
            _normalise_delimiter(args.delimiter),
            args.start_line,
        )
    except (OSError, UnicodeError, ValueError) as exc:
        print(translator("cli.error", detail=exc), file=sys.stderr)
        return 2

    for skipped in result.parsed.skipped:
        print(format_skipped(translator, skipped), file=sys.stderr)

    if not result.parsed.points:
        print(translator("cli.no_points"), file=sys.stderr)
        return 1

    print(
        translator(
            "cli.converted",
            count=result.parsed.point_count,
            path=target,
            encoding=result.encoding,
        )
    )
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command line interface, or the GUI when there are no arguments."""
    arguments = list(sys.argv[1:] if argv is None else argv)
    if not arguments:
        from coords_to_csv.presentation.ui import run_gui

        return run_gui()

    translator = Translator(_bootstrap_language(arguments))
    parser = build_parser(translator)
    args = parser.parse_args(arguments)
    if args.input is None:
        parser.print_help()
        return 2
    return _convert(args, translator)
