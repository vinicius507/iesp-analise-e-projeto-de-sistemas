.PHONY: setup dev db-up db-down migration migrate downgrade migration-status lint format check test test-unit

setup:
	uv sync --locked
	uv run --locked pre-commit install

dev:
	uv run --locked uvicorn aegir_hotel.app:create_app --factory --reload

db-up:
	docker compose up -d --wait

db-down:
	docker compose down

migration:
	@test -n "$(message)" || (echo 'Informe message="descrição".' >&2; exit 1)
	uv run --locked alembic revision --autogenerate -m "$(message)"

migrate:
	uv run --locked alembic upgrade head

downgrade:
	@test -n "$(revision)" || (echo 'Informe revision="destino".' >&2; exit 1)
	uv run --locked alembic downgrade "$(revision)"

migration-status:
	uv run --locked alembic current
	uv run --locked alembic heads

lint:
	uv run --locked ruff check .

format:
	uv run --locked ruff format .

check: lint
	uv run --locked ruff format --check .

test:
	uv run --locked pytest

test-unit:
	uv run --locked pytest -m "not integration"
