# Glossary

- **Coordinate** — a value made of whole degrees, decimal minutes and a hemisphere. It is stored
  as written in the source file; conversion to decimal degrees is out of scope.
- **Hemisphere** — the compass letter of a coordinate: `N`/`S` for latitude and `E`/`W` for
  longitude.
- **Coordinate token** — one field produced by splitting a source line on tabs and runs of two or
  more spaces. A single space never splits a token.
- **Coordinate pattern** — the regular expression that recognises one coordinate token. It has
  exactly three capture groups: degrees, minutes, hemisphere. See also **default pattern**.
- **Default pattern** — the built-in pattern
  `^\s*(\d{1,3})\s+(\d{1,2}(?:[.,]\d+)?)\s*([NSEWnsew])\s*$`. It is used when the user has not
  stored a custom pattern.
- **Capture group** — a parenthesised part of the coordinate pattern. Group 1 is degrees, group 2
  is minutes (dot or comma decimal separator), group 3 is the hemisphere letter.
- **Point** — one parsed row of the output: a **name**, a latitude and a longitude.
- **Name** — the text before the first coordinate pair on a source line. It is empty when the line
  starts with a coordinate.
- **Pair** — two adjacent coordinate tokens in latitude/longitude order. Only a pair produces a
  point.
- **Start line** — the first source line that may be parsed. Its default is 1; earlier lines are
  not parsed and not reported.
- **Skipped line** — a line that contained at least one coordinate-like token but produced no
  point, with a reason code (`no_pair` or `invalid_coordinate`). Prose without coordinate-like
  tokens is not a skipped line.
- **Field delimiter** — the character between CSV columns: semicolon, comma or tab.
- **Conversion run** — one pass from a source TXT file to a CSV file, started by the Run action or
  the CLI.
- **Settings** — the user state that survives restarts: interface language, delimiter, custom
  coordinate pattern, start line, update preference and window geometry. Changes are saved
  automatically.
- **Interface language** — the language of visible text. It is not the OS locale used for dates or
  numbers.
- **Translation catalog** — the complete set of interface strings for one language, stored as a
  JSON object keyed by message IDs.
- **Canonical value** — a machine-readable value persisted in settings or accepted by the CLI
  (`ru`, `;`, `en`). Distinct from the translated **display label** shown in a widget.
- **Update check** — an optional query of the project's public GitHub release metadata to learn
  whether a newer version exists. It sends no user data.
- **Release asset** — a downloadable installer attached to a GitHub release. The update check
  picks the asset for the running platform and architecture.
- **About dialog** — a modal window centered over the main window that shows the version, license,
  author, email and a short description.
