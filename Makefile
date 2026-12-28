SHELL := /bin/bash
PY := .venv/bin/python
PIP := .venv/bin/pip

.PHONY: all setup build refresh validate test clean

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

test: setup
	$(PY) -m pytest -q

clean:
	rm -rf .pytest_cache data/_state
