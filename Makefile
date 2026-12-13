ifeq ($(OS),Windows_NT)
PYTHON ?= python
else
PYTHON ?= python3
endif
export PYTHONPATH := .
test-sandbox benchmark-dryrun benchmark-plan benchmark-live benchmark-score: export PYTHONPATH := sandbox

.PHONY: install test test-analysis test-sandbox test-collector test-app power-sim benchmark-dryrun benchmark-plan benchmark-live benchmark-score demo pages clean

install:
	$(PYTHON) -m pip install -r requirements.txt

test: test-analysis test-sandbox test-collector test-app

test-analysis:
	$(PYTHON) -m pytest analysis/tests -q

test-sandbox:
	$(PYTHON) -m pytest sandbox/tests -q

test-collector:
	$(PYTHON) -m pytest collector/tests -q

test-app:
	$(PYTHON) -m pytest app/tests -q

power-sim:
	$(PYTHON) analysis/formal_design/power_sim.py

BENCH_ARGS ?=
benchmark-dryrun:
	$(PYTHON) -m sandbox.baseline_runner --dry-run --out-json sandbox/benchmarks/offline/report.json $(BENCH_ARGS)

benchmark-plan:
	$(PYTHON) -m sandbox.baseline_runner --plan $(BENCH_ARGS)

benchmark-live:
	$(PYTHON) -m sandbox.baseline_runner --live $(BENCH_ARGS)

benchmark-score:
	$(PYTHON) -m sandbox.baseline_runner --score $(BENCH_ARGS)

demo:
	$(PYTHON) -m app

pages:
	$(PYTHON) -m app.export_static

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	rm -rf .pytest_cache
