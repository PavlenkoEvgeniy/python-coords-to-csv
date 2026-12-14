# 1. Coordinate domain with a configurable single-coordinate pattern

- **Status:** Accepted
- **Date:** 2026-12-14

## Context

The application reads lines such as `Point A  23 56.738 S  45 12.345 E` and writes seven CSV
columns: a name plus latitude and longitude in degrees, minutes and hemisphere. The user asked
for a free-form regular expression in the interface, with the existing coordinate pattern as the
default.

A regular expression could be treated as a generic row extractor: one group per output column,
one row per source line. That would make the default pattern just one preset among many and remove
the coordinate meaning from the application.

## Decision

The configurable pattern describes **one coordinate token**, not a whole line or a row. It must
have exactly three capture groups — degrees, minutes and hemisphere. The application keeps the
coordinate-specific pipeline around it: token splitting, latitude/longitude pairing, name
extraction, geographic range validation and the seven-column CSV layout.

## Consequences

- Users can adapt the spelling of a coordinate (`23°56.738′S`, `23d56.7S`, and so on) without
  changing the output contract.
- A pattern with a different number of groups is rejected with an explanation instead of producing
  ambiguous columns.
- Supporting arbitrary regex-to-column extraction would be a different product and requires a new
  design, not a small option on this one.
- The default pattern remains a recognisable, documented value that can be restored with one
  button.
