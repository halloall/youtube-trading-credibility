SHELL := /bin/bash
PY := .venv/bin/python
PIP := .venv/bin/pip

.PHONY: all setup build refresh validate deep-validate test clean free-captions-drain free-captions-plan

all: setup build validate ## reproducible full build: install deps, pull data, samples, manifest, validate

setup: .venv/bin/python

.venv/bin/python:
	python3 -m venv .venv
	$(PIP) install -q -r requirements.txt

build: setup
	$(PY) scripts/build_all.py

refresh: setup
	$(PY) scripts/refresh.py
	$(PY) scripts/make_samples.py
	$(PY) scripts/validate.py --samples

validate: setup
	$(PY) scripts/validate.py --samples

deep-validate: setup ## deep data-quality checks: calendars, gaps, splits, overlap, Yahoo cross-check
	$(PY) scripts/deep_validate.py

test: setup
	$(PY) -m pytest -q

free-captions-drain: setup ## drain <=30 whisper-queue videos through keyless free caption APIs (live)
	PYTHONPATH=src $(PY) scripts/youtube/captions_free_apis.py --live --limit $(or $(LIMIT),30)

free-captions-plan: setup ## dry-run: show selected whisper-queue videos and remaining free API budgets
	PYTHONPATH=src $(PY) scripts/youtube/captions_free_apis.py --limit $(or $(LIMIT),30)

clean:
	rm -rf .pytest_cache data/_state
