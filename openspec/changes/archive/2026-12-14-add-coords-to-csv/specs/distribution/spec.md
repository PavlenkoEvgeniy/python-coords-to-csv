# distribution Specification

## Purpose

Определяет способы запуска приложения, сборки установщиков и выпуска релизов.

## Requirements

### Requirement: Точки входа

Без аргументов командной строки приложение SHALL открывать графический интерфейс. С аргументами
SHALL работать CLI. `python -m coords_to_csv`, `main.py` и консольный скрипт `coords-to-csv` SHALL
вести себя одинаково.

#### Scenario: Запуск без аргументов

- **WHEN** пользователь запускает `coords-to-csv`
- **THEN** открывается главное окно

### Requirement: Параметры CLI

CLI SHALL принимать исходный файл, `-o/--output`, `--regex`, `--start-line`, `--delimiter`,
`--lang` и `--encoding`. Без `--output` CSV SHALL записываться рядом с исходным файлом с
расширением `.csv`.

#### Scenario: Преобразование из терминала

- **WHEN** выполняется `coords-to-csv coordinates.txt -o points.csv`
- **THEN** создаётся `points.csv`
- **AND** код возврата равен 0

### Requirement: Коды возврата

CLI SHALL возвращать 0 при успехе, 1 если точки не найдены, и 2 при ошибке аргументов, файла,
шаблона или преобразования.

#### Scenario: Нет точек

- **WHEN** исходный файл не содержит координат
- **THEN** код возврата равен 1
- **AND** CSV не создаётся

### Requirement: Сборки и установщики

CI SHALL собирать автономные сборки PyInstaller для Windows, Linux и macOS и упаковывать их в
`setup.exe` (Inno Setup), `.deb`, `.rpm` и `.dmg` (arm64 и x64). Сборки SHALL содержать
локали и иконку.

#### Scenario: Тег релиза

- **WHEN** в репозиторий отправлен тег `v*`
- **THEN** все установщики прикрепляются к GitHub-релизу

### Requirement: Единый источник версии

Версия SHALL храниться в `coords_to_csv.__version__`; `pyproject.toml` SHALL читать её
динамически; CI SHALL использовать её для имён файлов и релиза.

#### Scenario: Смена версии

- **WHEN** версия изменена в `__init__.py`
- **THEN** метаданные пакета и артефакты используют новую версию

### Requirement: Проверки CI

CI SHALL запускать `ruff check`, `ruff format --check`, тесты и сборку на Ubuntu, Windows,
macOS arm64 и macOS x64. Тесты с графическим интерфейсом на Linux SHALL запускаться под
`xvfb`.

#### Scenario: Pull request

- **WHEN** открыт pull request
- **THEN** lint и сборки на всех платформах запускаются автоматически
