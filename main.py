"""Application entry point.

Keeps ``python main.py`` working from a source checkout without installing
the package first.
"""

import sys
from pathlib import Path

if not getattr(sys, "frozen", False):
    sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from coords_to_csv.app import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
