.PHONY: help test lint format install-dev run gui build clean icon

help:
	@echo "Available targets:"
	@echo "  make test         - Run the test suite with coverage"
	@echo "  make lint         - Run ruff and the format check"
	@echo "  make format       - Format the code with ruff"
	@echo "  make install-dev  - Install the package in editable mode with dev tools"
	@echo "  make run          - Run the GUI from source"
	@echo "  make build        - Build a standalone executable with PyInstaller"
	@echo "  make icon         - Regenerate the application icons"
	@echo "  make clean        - Remove build artifacts"

test:
	python -m pytest

lint:
	ruff check .
	ruff format --check .

format:
	ruff format .

install-dev:
	pip install -e ".[dev]"

run gui:
	PYTHONPATH=src python main.py

build:
	@case "$$(uname -s)" in \
		Darwin) icon=assets/icon.icns ;; \
		MINGW*|MSYS*|CYGWIN*) icon=assets/icon.ico ;; \
		*) icon=assets/icon.png ;; \
	esac; \
	PYTHONPATH=src pyinstaller --onefile --windowed \
		--icon=$$icon \
		--collect-data=coords_to_csv \
		--name CoordsToCsv main.py

icon:
	python tools/generate_icon.py

clean:
	rm -rf build dist *.spec __pycache__ .pytest_cache .ruff_cache .coverage htmlcov
	find . -name "*.pyc" -delete
	find . -name "__pycache__" -type d -prune -exec rm -rf {} +
