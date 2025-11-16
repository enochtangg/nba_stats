.PHONY: install help setup run run-csv

help:
	@echo "Available targets:"
	@echo "  setup     - Create virtual environment and install requirements"
	@echo "  install   - Install requirements from requirements.txt (requires .venv)"
	@echo "  run       - Run main.py using the virtual environment (fetches from API)"
	@echo "  run-csv   - Run main.py loading data from CSV file (exported_player_game_logs.txt)"
	@echo "  help      - Show this help message"

setup:
	python3 -m venv .venv
	.venv/bin/pip3 install --upgrade pip
	.venv/bin/pip3 install -r requirements.txt

install:
	.venv/bin/pip3 install -r requirements.txt

run:
	.venv/bin/python3 main.py

run-csv:
	.venv/bin/python3 main.py --load_from_csv