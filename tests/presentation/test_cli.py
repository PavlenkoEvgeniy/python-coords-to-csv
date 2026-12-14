"""Tests for the command-line interface."""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

from coords_to_csv import __version__
from coords_to_csv.presentation import cli, ui

SAMPLE = "Point A  23 56.738 S  45 12.345 E\nPoint B  10 11.5 N  20 21.25 W\n"


def write_source(tmp_path: Path, text: str = SAMPLE, encoding: str = "utf-8") -> Path:
    path = tmp_path / "source.txt"
    path.write_text(text, encoding=encoding)
    return path


def read_csv(path: Path, delimiter: str = ";") -> list[list[str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.reader(handle, delimiter=delimiter))


def test_converts_to_an_explicit_output(tmp_path: Path, capsys) -> None:
    source = write_source(tmp_path)
    target = tmp_path / "result.csv"

    assert cli.main([str(source), "-o", str(target), "--lang", "en"]) == 0

    rows = read_csv(target)
    assert len(rows) == 2
    assert rows[0] == ["Point A", "23", "56.738", "S", "45", "12.345", "E"]
    assert "Wrote 2 points" in capsys.readouterr().out


def test_default_output_path_follows_the_source(tmp_path: Path) -> None:
    source = write_source(tmp_path)

    assert cli.main([str(source), "--lang", "en"]) == 0

    assert (tmp_path / "source.csv").is_file()


def test_custom_pattern(tmp_path: Path) -> None:
    source = write_source(tmp_path, "P  23d56.7S  45d12.3E\n")
    target = tmp_path / "result.csv"

    code = cli.main(
        [
            str(source),
            "-o",
            str(target),
            "--regex",
            r"^(\d+)d(\d+(?:\.\d+)?)([NSEW])$",
            "--lang",
            "en",
        ]
    )

    assert code == 0
    assert read_csv(target)[0][1] == "23"


def test_no_points_returns_one(tmp_path: Path, capsys) -> None:
    source = write_source(tmp_path, "just prose\n")
    target = tmp_path / "result.csv"

    assert cli.main([str(source), "-o", str(target), "--lang", "en"]) == 1

    assert not target.exists()
    assert "No points found" in capsys.readouterr().err


def test_missing_source_returns_two(tmp_path: Path, capsys) -> None:
    missing = tmp_path / "missing.txt"

    assert cli.main([str(missing), "--lang", "en"]) == 2

    assert "Source file not found" in capsys.readouterr().err


def test_invalid_regex_returns_two(tmp_path: Path, capsys) -> None:
    source = write_source(tmp_path)

    assert cli.main([str(source), "--regex", "(", "--lang", "en"]) == 2

    assert "Invalid regular expression" in capsys.readouterr().err


def test_wrong_group_count_returns_two(tmp_path: Path, capsys) -> None:
    source = write_source(tmp_path)

    assert cli.main([str(source), "--regex", r"(\d+)", "--lang", "en"]) == 2

    assert "exactly 3 capture groups" in capsys.readouterr().err


def test_invalid_delimiter_returns_two(tmp_path: Path, capsys) -> None:
    source = write_source(tmp_path)

    assert cli.main([str(source), "--delimiter", "ab", "--lang", "en"]) == 2

    assert "Conversion failed" in capsys.readouterr().err


def test_tab_delimiter_spelling(tmp_path: Path) -> None:
    source = write_source(tmp_path)
    target = tmp_path / "result.csv"

    assert cli.main([str(source), "-o", str(target), "--delimiter", "\\t", "--lang", "en"]) == 0

    assert read_csv(target, "\t")[0][0] == "Point A"


def test_auto_detects_cp1251(tmp_path: Path) -> None:
    source = write_source(tmp_path, "Точка  23 56.7 S  45 12.3 E\n", encoding="cp1251")
    target = tmp_path / "result.csv"

    assert cli.main([str(source), "-o", str(target), "--lang", "en"]) == 0

    assert read_csv(target)[0][0] == "Точка"


def test_explicit_encoding(tmp_path: Path) -> None:
    source = write_source(tmp_path, "Точка  23 56.7 S  45 12.3 E\n", encoding="cp1251")
    target = tmp_path / "result.csv"

    code = cli.main([str(source), "-o", str(target), "--encoding", "cp1251", "--lang", "en"])

    assert code == 0
    assert read_csv(target)[0][0] == "Точка"


def test_invalid_explicit_encoding_returns_two(tmp_path: Path, capsys) -> None:
    source = write_source(tmp_path, "Точка  23 56.7 S  45 12.3 E\n", encoding="cp1251")

    code = cli.main([str(source), "--encoding", "utf-8", "--lang", "en"])

    assert code == 2
    assert "Conversion failed" in capsys.readouterr().err


def test_russian_messages(tmp_path: Path, capsys) -> None:
    source = write_source(tmp_path)
    target = tmp_path / "result.csv"

    assert cli.main([str(source), "-o", str(target), "--lang", "ru"]) == 0

    assert "Записано точек: 2" in capsys.readouterr().out


def test_start_line_skips_earlier_lines(tmp_path: Path) -> None:
    source = write_source(
        tmp_path,
        "ignored  1 2.0 N  3 4.0 E\nPoint A  23 56.738 S  45 12.345 E\n",
    )
    target = tmp_path / "result.csv"

    code = cli.main([str(source), "-o", str(target), "--start-line", "2", "--lang", "en"])

    assert code == 0
    assert [row[0] for row in read_csv(target)] == ["Point A"]


def test_invalid_start_line_returns_two(tmp_path: Path, capsys) -> None:
    source = write_source(tmp_path)

    assert cli.main([str(source), "--start-line", "0", "--lang", "en"]) == 2

    assert "positive whole number" in capsys.readouterr().err


def test_language_equals_spelling(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli, "detect_system_language", lambda: "en")

    assert cli._bootstrap_language(["--lang=ru"]) == "ru"
    assert cli._bootstrap_language(["--lang=de"]) == "en"
    assert cli._bootstrap_language([]) == "en"


def test_skipped_lines_are_reported(tmp_path: Path, capsys) -> None:
    source = write_source(tmp_path, "P  23 56.0 N\n")
    target = tmp_path / "result.csv"

    assert cli.main([str(source), "-o", str(target), "--lang", "en"]) == 1

    assert "Line 1" in capsys.readouterr().err


def test_version_action(capsys) -> None:
    with pytest.raises(SystemExit) as error:
        cli.main(["--version"])
    assert error.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_help_action(capsys) -> None:
    with pytest.raises(SystemExit) as error:
        cli.main(["--lang", "en", "--help"])
    assert error.value.code == 0
    output = capsys.readouterr().out
    assert "Convert a coordinate text file" in output
    assert "first line to parse" in output


def test_russian_help(capsys) -> None:
    with pytest.raises(SystemExit) as error:
        cli.main(["--lang", "ru", "--help"])
    assert error.value.code == 0
    assert "Преобразовать" in capsys.readouterr().out


def test_missing_input_prints_help(capsys) -> None:
    assert cli.main(["--lang", "en"]) == 2
    assert "usage:" in capsys.readouterr().out


def test_no_arguments_starts_the_gui(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ui, "run_gui", lambda: 7)
    assert cli.main([]) == 7


def test_app_main_delegates(tmp_path: Path) -> None:
    from coords_to_csv.app import main

    source = write_source(tmp_path)
    target = tmp_path / "result.csv"

    assert main([str(source), "-o", str(target), "--lang", "en"]) == 0
    assert target.is_file()
