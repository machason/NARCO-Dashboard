.PHONY: help install dev migrate runserver test lint format clean

help:
	@echo "NARCO-Dashboard dev targets"
	@echo "  install  -> create venv and install dependencies"
	@echo "  dev      -> run the dev server (with auto-reload)"
	@echo "  migrate  -> apply migrations"
	@echo "  test     -> run the test suite"
	@echo "  lint     -> run ruff"
	@echo "  format   -> run black"
	@echo "  clean    -> remove Python artefacts"

install:
	python3 -m venv .venv
	.venv/bin/pip install --upgrade pip
	.venv/bin/pip install -r requirements.txt

dev:
	.venv/bin/python manage.py runserver

migrate:
	.venv/bin/python manage.py migrate

test:
	.venv/bin/python -m pytest

lint:
	.venv/bin/ruff check .

format:
	.venv/bin/black .

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	rm -rf .pytest_cache .mypy_cache .ruff_cache *.egg-info
