# patch — common tasks. Run `make install` first.

PY := .venv/bin/python
PIP := .venv/bin/pip

.PHONY: help install run benchmark test clean

help:
	@echo "patch — available commands:"
	@echo "  make install                       Create .venv and install dependencies"
	@echo "  make run REPO=path TASK=\"bug...\"   Fix a bug in a repo (needs your LLM key)"
	@echo "  make benchmark                     Fix-rate benchmark on the toy repo (needs key)"
	@echo "  make test                          Run the test suite (no key needed)"
	@echo "  make clean                         Remove caches"

install:
	python3 -m venv .venv
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt
	@echo "Done. Now: cp .env.example .env (add your key), then make run REPO=... TASK=\"...\""

# Usage: make run REPO=./some/repo TASK="factorial(0) should be 1"
run:
	$(PY) -m patch.cli "$(REPO)" "$(TASK)"

benchmark:
	$(PY) benchmark/run_benchmark.py

test:
	$(PY) -m pytest -q

clean:
	rm -rf .pytest_cache
	find . -type d -name __pycache__ -exec rm -rf {} +
