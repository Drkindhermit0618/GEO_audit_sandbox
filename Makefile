PYTHON ?= python3

.PHONY: install test test-analysis test-sandbox power-sim clean

install:
	$(PYTHON) -m pip install -r requirements.txt

test: test-analysis test-sandbox

test-analysis:
	$(PYTHON) -m pytest analysis/tests -q

test-sandbox:
	PYTHONPATH=sandbox $(PYTHON) -m pytest sandbox/tests -q

power-sim:
	$(PYTHON) analysis/formal_design/power_sim.py

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	rm -rf .pytest_cache
