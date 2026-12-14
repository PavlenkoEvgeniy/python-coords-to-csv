# 2. JSON language catalogs instead of gettext

- **Status:** Accepted
- **Date:** 2026-12-14

## Context

The interface must work in Russian and English, switch at runtime, and fall back to English when
a translation is missing. The application is a small Tkinter desktop tool distributed as a
PyInstaller bundle; it has no server component and no build step for translations.

gettext is the conventional choice for Python desktop applications, but it requires `.po`/`.mo`
files, compilation in the build, and platform-specific lookup. The other projects in this
workspace use package data with JSON catalogs and a small translator.

## Decision

Ship one JSON object per language in `src/coords_to_csv/locales/`. Keys are symbolic message IDs;
values are the visible strings. English is the fallback catalog. The translator loads catalogs
from package data, formats placeholders, and returns the English text (or the key) when a
translation is absent. The UI re-applies translations to registered widgets when the language
changes.

## Consequences

- Catalogs are plain package data; `--collect-data=coords_to_csv` includes them in frozen builds.
- Tests can compare key sets and reject empty translations.
- Translators edit JSON instead of `.po` files; plural forms and context-aware gettext features
  are not available, which is acceptable for this small catalog.
- Language switching is implemented in the presentation layer; domain and application code carry
  stable error codes, not translated sentences.
