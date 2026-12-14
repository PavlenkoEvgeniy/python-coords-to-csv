# Coordinates TXT → CSV

A small desktop application that reads a text file of geographic coordinates and
writes a seven-column CSV table. The coordinate pattern, field delimiter, and
the first line to parse are configurable, and the interface is available in
English and Russian.

![Coordinates TXT → CSV main window](assets/screenshot.png)

## Features

- **Configurable coordinate pattern.** By default the application recognises a
  coordinate token as degrees, decimal minutes, and a hemisphere letter:

  ```text
  ^\s*(\d{1,3})\s+(\d{1,2}(?:[.,]\d+)?)\s*([NSEWnsew])\s*$
  ```

  The pattern is edited directly in the main window. It must contain exactly
  three capture groups: degrees, minutes, and hemisphere. The field is validated
  as you type; **Restore default** brings the built-in pattern back.
- **Start line.** Parsing can begin at any line of the source file; the default
  is line 1. Earlier lines are ignored.
- **Flexible columns.** Tabs and runs of two or more spaces separate fields, so
  a single space inside a coordinate such as `23 56.738 S` does not split it.
  Text before the first coordinate becomes the point name.
- **Output layout.** Every row has seven columns: `Name`, `LatDeg`, `LatMin`,
  `LatHemi`, `LonDeg`, `LonMin`, `LonHemi`. The delimiter can be `;`, `,`, or a
  tab; the file is written as UTF-8 with a BOM.
- **Encoding detection.** Input is decoded as UTF-8 (with or without a BOM) and
  falls back to cp1251 for legacy Russian files. The encoding that was used is
  shown in the log.
- **Clear reporting.** Lines that contain coordinate-like text but no usable
  pair are reported with their line number and a reason instead of failing the
  whole conversion.
- **Settings.** Language, delimiter, start line, coordinate pattern, update
  preference, and window geometry are saved automatically and restored on the
  next launch. **Reset settings** restores every default.
- **English and Russian interface.** The language is chosen from the operating
  system locale on first launch and can be switched at runtime; the choice is
  remembered.
- **About and updates.** The Help menu shows the About dialog and can check the
  public GitHub releases for a newer version. Automatic checks can be turned
  off; the check sends no user data.
- **Command line mode.** The same conversion pipeline is available without the
  GUI, which is useful for scripts and tests.

## Download and install

Installer builds are attached to every release tagged `v*`:

| Platform | File |
| --- | --- |
| Windows 10+ | `CoordsToCsv-<version>-windows-setup.exe` |
| Linux (Debian/Ubuntu) | `CoordsToCsv-<version>-linux-<arch>.deb` |
| Linux (Fedora/RHEL/openSUSE) | `CoordsToCsv-<version>-linux-<arch>.rpm` |
| macOS Apple Silicon | `CoordsToCsv-<version>-macos-arm64.dmg` |
| macOS Intel | `CoordsToCsv-<version>-macos-x64.dmg` |

The installers are not code-signed. On macOS, open the application from the
context menu the first time (or allow it in System Settings → Privacy &
Security); Windows may show a SmartScreen warning.

## Running from source

Requires Python 3.11 or newer with Tk support.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python main.py                     # GUI
python -m coords_to_csv            # equivalent
coords-to-csv                      # console script
```

## Input format

A typical source file looks like this:

```text
NAME
Point Alpha  55 45.317 N  37 37.207 E
Point Bravo  59 56.123 N  30 18.456 E
Point Charlie  48 51.204 N  2 17.394 E
```

Lines that start with `NAME` are treated as headers and skipped. A blank line is
ignored. A line may contain several coordinate pairs; the first pair receives
the point name, and the following pairs are written with an empty name.

Hemispheres must appear in latitude/longitude order: `N`/`S` first, then `E`/`W`.
Degrees are validated against 90° for latitude and 180° for longitude, and
minutes must be lower than 60.

## Command line

```bash
# Write coordinates.csv next to the source file
coords-to-csv coordinates.txt

# Choose the output file, delimiter, and first line
coords-to-csv coordinates.txt -o points.csv --delimiter , --start-line 2

# Use a custom three-group coordinate pattern
coords-to-csv coordinates.txt --regex '^(\d+)d(\d+(?:\.\d+)?)([NSEW])$'

# Force an input encoding or the interface language
coords-to-csv coordinates.txt --encoding cp1251 --lang ru
```

Exit codes: `0` on success, `1` when no points were found, `2` for usage, file,
or pattern errors.

## Settings

Settings are stored as JSON in the platform configuration directory:

- Linux: `$XDG_CONFIG_HOME/coords-to-csv/settings.json` (or `~/.config/...`)
- macOS: `~/Library/Application Support/CoordsToCsv/settings.json`
- Windows: `%APPDATA%\CoordsToCsv\settings.json`

Changes are saved automatically, and the file is written atomically. A corrupt
or unreadable file falls back to defaults instead of preventing startup.

## Development

```bash
make test          # pytest with branch coverage (90% threshold)
make lint          # ruff check + ruff format --check
make run           # GUI from source
make build         # PyInstaller one-file executable
make icon          # regenerate PNG/ICO/ICNS icons
```

The test suite covers the domain, application, infrastructure, CLI, and Tkinter
interface (the GUI tests run under `xvfb-run` on Linux CI). Core modules are at
100% coverage; the project threshold is 90%.

### Project structure

```text
src/coords_to_csv/
├── domain/           coordinates, coordinate pattern, line parser
├── application/      conversion use case and its ports
├── infrastructure/   files, CSV, settings, i18n, update checker
└── presentation/     Tkinter UI, CLI, dialogs, translations
```

The project follows a DDD-style split: the domain knows nothing about Tk, files,
or the network; the application layer coordinates the use case; infrastructure
implements the ports; presentation contains the CLI and GUI.

### Releases and CI

`.github/workflows/build.yml` runs on pushes, pull requests, and `v*` tags. Lint
and formatting are checked once on Linux; the build matrix runs on Ubuntu,
Windows, macOS Apple Silicon (`macos-15`), and macOS Intel (`macos-15-intel`).
Each job runs the tests and builds the platform installer with PyInstaller:

- Linux: `.deb` and `.rpm` via `dpkg-deb` and `rpmbuild`
- Windows: Inno Setup `setup.exe`
- macOS: `.dmg` for arm64 and x64

A tag pushes all artifacts to the GitHub release. The version comes from
`coords_to_csv.__version__`; `pyproject.toml` reads it dynamically.

### OpenSpec

The project uses [OpenSpec](https://github.com/Fission-AI/OpenSpec) to plan and
record behavior changes. Current contracts live in `openspec/specs/`; the
initial change is archived in `openspec/changes/archive/`. Domain vocabulary is
in `GLOSSARY.md` and consequential decisions are recorded in `docs/adr/`.

## About

- **Version:** 1.0.0
- **License:** MIT — see [LICENSE.md](LICENSE.md)
- **Author:** Pavlenko Evgeniy
- **Email:** [pavlenkoevgeniy85@gmail.com](mailto:pavlenkoevgeniy85@gmail.com)
- **Repository:** [PavlenkoEvgeniy/python-coords-to-csv](https://github.com/PavlenkoEvgeniy/python-coords-to-csv)

Copyright © 2026
