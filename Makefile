.PHONY: setup bq-sandbox test lint dagster dbt-seed dbt-test dbt-build

DBT = uv run dbt $(1) --project-dir dbt/pic_dbt --profiles-dir dbt/pic_dbt

dbt-seed:
	$(call DBT,seed --full-refresh)

dbt-test:
	$(call DBT,test)

dbt-build:
	$(call DBT,build)

setup:
	uv sync
	mkdir -p .dagster_home data/raw data/warehouse
	test -f .env || cp .env.example .env

bq-sandbox:
	set -a && . ./.env && set +a && ./scripts/setup_bq_sandbox.sh

test:
	uv run pytest -q

lint:
	uv run ruff check src tests

dagster:
	DAGSTER_HOME=$(PWD)/.dagster_home uv run dagster dev
