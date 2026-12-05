.PHONY: setup dev db-up db-down db-reset migration migrate downgrade migration-status schema recepcionista lint format typecheck check test test-unit

setup:
	uv sync --locked
	uv run --locked pre-commit install

dev:
	uv run --locked python -m aegir_hotel

db-up:
	docker compose up -d --wait

db-down:
	docker compose down

db-reset:
	docker compose exec -T postgres sh -c 'psql -v ON_ERROR_STOP=1 -U "$$POSTGRES_USER" -d "$$POSTGRES_DB" -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public;"'
	uv run --locked --env-file .env alembic upgrade head

VERSIONS := migrations/versions

migration:
	@test -n "$(name)" || (echo 'Informe name="nome_da_migration".' >&2; exit 1)
	@test -n "$(message)" || (echo 'Informe message="descrição".' >&2; exit 1)
	@rev=$$(ls $(VERSIONS) | awk -F_ -v name="$(name)" \
		'/^[0-9]{4}_/ { n = $$1 + 0 } END { printf "%04d_%s", n + 1, name }'); \
	uv run --locked --env-file .env alembic revision --rev-id "$$rev" -m "$(message)" && \
	uv run --locked ruff format --quiet "$(VERSIONS)/$$rev.py" && \
	touch "$(VERSIONS)/$$rev.up.sql" "$(VERSIONS)/$$rev.down.sql"

migrate:
	uv run --locked --env-file .env alembic upgrade head

downgrade:
	@test -n "$(revision)" || (echo 'Informe revision="destino".' >&2; exit 1)
	uv run --locked --env-file .env alembic downgrade "$(revision)"

migration-status:
	uv run --locked --env-file .env alembic current
	uv run --locked --env-file .env alembic heads

schema:
	uv run --locked python scripts/generate_tables.py

recepcionista:
	@test -n "$(nome)" || (echo 'Informe nome="...".' >&2; exit 1)
	@test -n "$(email)" || (echo 'Informe email="...".' >&2; exit 1)
	uv run --locked --env-file .env python scripts/criar_recepcionista.py --nome "$(nome)" --email "$(email)"

lint:
	uv run --locked ruff check .

format:
	uv run --locked ruff format .

typecheck:
	uv run --locked basedpyright

check: lint typecheck
	uv run --locked ruff format --check .

test:
	uv run --locked pytest

test-unit:
	uv run --locked pytest -m "not integration"
