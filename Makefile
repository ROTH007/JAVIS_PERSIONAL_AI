.PHONY: dev dev-backend dev-frontend test lint db-up db-migrate

dev:
	$(MAKE) -j2 dev-backend dev-frontend

dev-backend:
	cd backend && uv run python -m archon

dev-frontend:
	cd frontend && npm run dev

test:
	cd backend && uv run pytest
	cd frontend && npm run test

lint:
	cd backend && uv run ruff check . && uv run mypy archon && uv run lint-imports
	cd frontend && npm run typecheck

db-up:
	docker compose up -d db

db-migrate:
	cd backend && uv run alembic upgrade head
