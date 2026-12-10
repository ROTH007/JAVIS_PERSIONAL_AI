.PHONY: install dev dev-fake test lint typecheck db-up db-down db-migrate fe-install fe-dev fe-build fe-test check

install:
	cd backend && uv sync

dev:
	cd backend && uv run flask --app archon.app:create_app run --host 127.0.0.1 --port 5000

dev-fake:
	cd backend && ARCHON_PROVIDER_OVERRIDE=fake uv run flask --app archon.app:create_app run --host 127.0.0.1 --port 5000

test:
	cd backend && uv run pytest

lint:
	cd backend && uv run ruff check .

typecheck:
	cd backend && uv run mypy archon

db-up:
	docker compose up -d db

db-down:
	docker compose down

db-migrate:
	cd backend && uv run alembic upgrade head

fe-install:
	cd frontend && npm install

fe-dev:
	cd frontend && npm run dev

fe-build:
	cd frontend && npm run build

fe-test:
	cd frontend && npm run test

check: lint typecheck test fe-build fe-test
