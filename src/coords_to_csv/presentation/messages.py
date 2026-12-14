"""Turn domain error codes into translated user-facing messages."""

from __future__ import annotations

from coords_to_csv.domain.line_parser import SkippedLine
from coords_to_csv.domain.pattern import PatternError
from coords_to_csv.infrastructure.i18n import Translator


def format_skipped(translator: Translator, skipped: SkippedLine) -> str:
    """Format one skipped-line report."""
    detail = ""
    if skipped.detail_code:
        detail = translator(f"reason.detail.{skipped.detail_code}")
    reason = translator(f"reason.{skipped.reason_code}", detail=detail)
    return translator("log.skipped", line=skipped.line_number, reason=reason)


def format_pattern_error(translator: Translator, error: PatternError) -> str:
    """Format an invalid-pattern report."""
    return translator(f"error.{error.code}", detail=error.detail)
