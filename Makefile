.PHONY: install check test run run-mock docker-build docker-up docker-down

PORT ?= 8000

install:
	python3 -m venv .venv
	.venv/bin/python -m pip install -e '.[dev]'

check:
	.venv/bin/ruff check .
	.venv/bin/pytest -q

test:
	.venv/bin/pytest -q

run:
	.venv/bin/uvicorn app.main:app --reload --host 127.0.0.1 --port $(PORT)

run-mock:
	AGENTOPS_PROVIDER=mock .venv/bin/uvicorn app.main:app --reload --host 127.0.0.1 --port $(PORT)

docker-build:
	docker build -t agentops-workbench:local .

docker-up:
	docker compose up --build

docker-down:
	docker compose down
