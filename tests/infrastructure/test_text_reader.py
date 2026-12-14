"""Tests for text decoding."""

from __future__ import annotations

from pathlib import Path

import pytest

from coords_to_csv.infrastructure.text_reader import (
    AUTO_ENCODING,
    FileTextReader,
    decode_bytes,
)


def test_decodes_plain_utf8() -> None:
    text, encoding = decode_bytes("Привет".encode())
    assert text == "Привет"
    assert encoding == "utf-8-sig"


def test_decodes_utf8_with_bom() -> None:
    text, encoding = decode_bytes("Привет".encode("utf-8-sig"))
    assert text == "Привет"
    assert encoding == "utf-8-sig"


def test_falls_back_to_cp1251() -> None:
    text, encoding = decode_bytes("Привет".encode("cp1251"))
    assert text == "Привет"
    assert encoding == "cp1251"


def test_auto_encoding_constant() -> None:
    assert AUTO_ENCODING == "auto"


def test_reads_a_file_with_auto_detection(tmp_path: Path) -> None:
    path = tmp_path / "source.txt"
    path.write_bytes("Привет".encode("cp1251"))

    text, encoding = FileTextReader().read(path)

    assert text == "Привет"
    assert encoding == "cp1251"


def test_reads_a_file_with_explicit_encoding(tmp_path: Path) -> None:
    path = tmp_path / "source.txt"
    path.write_bytes("Привет".encode("cp1251"))
    reader = FileTextReader("cp1251")

    assert reader.encoding == "cp1251"
    assert reader.read(path) == ("Привет", "cp1251")


def test_explicit_utf8_rejects_incompatible_bytes(tmp_path: Path) -> None:
    path = tmp_path / "source.txt"
    path.write_bytes("Привет".encode("cp1251"))

    with pytest.raises(UnicodeDecodeError):
        FileTextReader("utf-8").read(path)
