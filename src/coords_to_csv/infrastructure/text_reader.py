"""Read source text with a small, explicit encoding strategy."""

from __future__ import annotations

from pathlib import Path

AUTO_ENCODING = "auto"
AUTO_CANDIDATES = ("utf-8-sig", "cp1251")


def decode_bytes(data: bytes) -> tuple[str, str]:
    """Decode bytes, preferring UTF-8 and falling back to cp1251.

    ``utf-8-sig`` accepts both plain UTF-8 and UTF-8 with a byte-order mark,
    so it covers the common cases first. cp1251 decodes every byte sequence,
    which makes it a safe final fallback for legacy Russian text files.
    """
    try:
        return data.decode(AUTO_CANDIDATES[0]), AUTO_CANDIDATES[0]
    except UnicodeDecodeError:
        return data.decode(AUTO_CANDIDATES[1], errors="replace"), AUTO_CANDIDATES[1]


class FileTextReader:
    """Read a text file either with auto-detection or an explicit encoding."""

    def __init__(self, encoding: str = AUTO_ENCODING) -> None:
        self._encoding = encoding

    @property
    def encoding(self) -> str:
        """The configured encoding name."""
        return self._encoding

    def read(self, path: Path) -> tuple[str, str]:
        """Return decoded text and the encoding actually used."""
        data = Path(path).read_bytes()
        if self._encoding != AUTO_ENCODING:
            return data.decode(self._encoding), self._encoding
        return decode_bytes(data)
