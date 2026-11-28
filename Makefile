.PHONY: setup gcp test lint dagster

setup:
	uv sync
	mkdir -p .dagster_home data/raw
	test -f .env || cp .env.example .env

gcp:
	set -a && . ./.env && set +a && ./scripts/setup_gcp.sh

test:
	uv run pytest -q

lint:
	uv run ruff check src tests

dagster:
	DAGSTER_HOME=$(PWD)/.dagster_home uv run dagster dev
