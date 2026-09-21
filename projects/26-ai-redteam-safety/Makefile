PYTHON ?= python

.PHONY: test demo validate coverage qa
test:
	PYTHONPATH=src $(PYTHON) -m pytest -q

demo:
	PYTHONPATH=src $(PYTHON) -m ai_native_portfolio

validate:
	$(PYTHON) scripts/validate_project.py

coverage:
	PYTHONPATH=src $(PYTHON) -m pytest --cov=ai_native_portfolio --cov-report=term-missing -q

qa: validate test demo
