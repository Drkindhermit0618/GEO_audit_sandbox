ifeq ($(OS),Windows_NT)
PYTHON ?= python
else
PYTHON ?= python3
endif
export PYTHONPATH := .
test-sandbox benchmark-dryrun: export PYTHONPATH := sandbox

.PHONY: install test test-analysis test-sandbox test-collector test-app power-sim benchmark-dryrun demo clean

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

benchmark-dryrun:
	$(PYTHON) -m sandbox.baseline_runner

demo:
	$(PYTHON) -m streamlit run app/demo.py

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	rm -rf .pytest_cache
