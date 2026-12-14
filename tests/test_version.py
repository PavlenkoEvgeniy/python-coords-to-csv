"""Tests for the single source of the version string."""

from __future__ import annotations

import re
import runpy
import sys
from pathlib import Path

import pytest

from coords_to_csv import __version__

ROOT = Path(__file__).resolve().parent.parent


def test_version_is_semantic() -> None:
    assert re.fullmatch(r"\d+\.\d+\.\d+", __version__)


def test_pyproject_reads_the_package_version() -> None:
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'version = {attr = "coords_to_csv.__version__"}' in pyproject


def test_module_entry_point(monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    monkeypatch.setattr(sys, "argv", ["coords-to-csv", "--version"])

    with pytest.raises(SystemExit) as error:
        runpy.run_module("coords_to_csv.__main__", run_name="__main__")

    assert error.value.code == 0
    assert __version__ in capsys.readouterr().out
