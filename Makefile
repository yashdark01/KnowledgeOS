.PHONY: setup up down api web migrate lint format test probe docker-build

COMPOSE := docker compose --env-file apis/.env

setup:
	cd apis && uv sync --extra dev

up:
	$(COMPOSE) up -d --wait

down:
	$(COMPOSE) down

api:
	cd apis && uv run uvicorn knowledgeos.api.main:app --reload --host 127.0.0.1 --port 8000

web:
	cd web && npm run dev

migrate:
	cd apis && uv run alembic upgrade head

lint:
	cd apis && uv run ruff check src scripts tests && uv run mypy src

format:
	cd apis && uv run ruff format src scripts tests

test:
	cd apis && uv run pytest tests/phase0 tests/phase1 tests/phase3 -v --tb=short

probe:
	cd apis && uv run python scripts/phase0/run_all.py --llm stub --embeddings stub

docker-build:
	docker build -t knowledgeos-api:phase1 ./apis
