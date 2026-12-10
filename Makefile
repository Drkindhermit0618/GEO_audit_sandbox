PYTHON ?= python3

.PHONY: install test test-analysis test-sandbox test-collector test-app power-sim benchmark-dryrun demo clean

install:
	$(PYTHON) -m pip install -r requirements.txt

test: test-analysis test-sandbox test-collector test-app

test-analysis:
	PYTHONPATH=. $(PYTHON) -m pytest analysis/tests -q

test-sandbox:
	PYTHONPATH=sandbox $(PYTHON) -m pytest sandbox/tests -q

test-collector:
	PYTHONPATH=. $(PYTHON) -m pytest collector/tests -q

test-app:
	PYTHONPATH=. $(PYTHON) -m pytest app/tests -q

power-sim:
	$(PYTHON) analysis/formal_design/power_sim.py

benchmark-dryrun:
	PYTHONPATH=sandbox $(PYTHON) -m sandbox.baseline_runner

demo:
	streamlit run app/demo.py

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	rm -rf .pytest_cache
