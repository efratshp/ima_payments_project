PYTHON := python

.PHONY: run test etl lint

run:
	uvicorn app.main:app --reload

test:
	pytest

etl:
	$(PYTHON) -m etl.payments_daily_etl

# placeholder for formatting / linting if added later
lint:
	@echo "no linter configured yet"
