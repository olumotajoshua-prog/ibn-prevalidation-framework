.PHONY: setup setup-sdn test test-coverage demo report clean

PYTHON ?= python3
VENV ?= .venv
BIN := $(VENV)/bin

setup:
	$(PYTHON) -m venv $(VENV)
	$(BIN)/python -m pip install --upgrade pip "setuptools<66" wheel
	$(BIN)/python -m pip install -e ".[dev]"

setup-sdn: setup
	$(BIN)/python -m pip install -r requirements-sdn.txt

test:
	PYTHONPATH=src $(PYTHON) -m unittest discover -s tests -v

test-coverage:
	$(BIN)/pytest --cov=ibn_prevalidator --cov-report=term-missing

demo:
	PYTHONPATH=src $(PYTHON) -m ibn_prevalidator.cli scenarios --file scenarios/scenarios.json

report:
	PYTHONPATH=src $(PYTHON) -m ibn_prevalidator.cli report

clean:
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
	rm -rf .pytest_cache .coverage htmlcov build dist *.egg-info src/*.egg-info

