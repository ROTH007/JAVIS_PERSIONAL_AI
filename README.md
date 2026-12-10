# ARCHON

**Adaptive Reasoning and Contextual Human-Oriented Operating Network** is a local-first,
Jarvis-style personal assistant for one user on one machine. Models run locally through Ollama by
default, a cloud model (Claude) is optional and off by default, and the AI only ever *proposes*
actions. Chat with local models works; most other features are still skeleton stubs.

## Prerequisites

- Python 3.12+ and [uv](https://docs.astral.sh/uv/)
- Node.js 22.12+
- Docker Desktop (for PostgreSQL + pgvector)
- Ollama, installed natively. Not needed with the fake provider.

## Quick start (Windows PowerShell)

```powershell
Copy-Item .env.example .env      # skip if .env already exists
docker compose up -d db

cd backend
uv sync
uv run alembic upgrade head
$env:ARCHON_PROVIDER_OVERRIDE = "fake"
uv run python -m archon          # http://127.0.0.1:5000/api/v1/health
```

In a second terminal:

```powershell
cd frontend
npm ci
npm run dev                      # http://127.0.0.1:5173 (or the URL Vite prints if busy)
```

If `uv` is not on your PATH, use `py -3.12 -m uv` in its place. `scripts\dev.ps1` already does this.
On macOS/Linux use the `Makefile` targets; run the backend with
`ARCHON_PROVIDER_OVERRIDE=fake make dev-backend`.

**Port 5432 already in use** (for example by a native PostgreSQL service): in `.env`, set
`POSTGRES_PORT=5433` and use port 5433 in `DATABASE_URL`.

## Local models

Install [Ollama](https://ollama.com/download), then pull the models named in
`config/providers.yaml`:

```powershell
ollama pull qwen3.5:0.8b            # router (not used until intent is built)
ollama pull qwen3.5:4b              # chat and coding
ollama pull qwen3-embedding:0.6b    # embeddings
```

Start the backend **without** `ARCHON_PROVIDER_OVERRIDE` to use them
(`Remove-Item Env:ARCHON_PROVIDER_OVERRIDE` if you set it earlier). The Status page lists any
missing model.

These defaults are sized for a CPU-only machine with 16 GB RAM. The first reply after a pause is
slower while the model loads. `num_ctx`, `keep_alive` and `think` are set under
`providers.ollama` in the config.

## Conversation history

Chats are saved in PostgreSQL, so the database must be running and migrated
(`db-up`, then `db-migrate`). Recent turns (about 4,000 tokens) are sent with each new message.
To run without a database, set `ARCHON_HISTORY=memory`; history is then lost on restart.

## Everyday commands

| Task | Windows | Make |
|---|---|---|
| Run backend and frontend | `.\scripts\dev.ps1 dev` | `make dev` |
| Tests | `.\scripts\dev.ps1 test` | `make test` |
| Lint, types, architecture | `.\scripts\dev.ps1 lint` | `make lint` |
| Start database | `.\scripts\dev.ps1 db-up` | `make db-up` |
| Migrate | `.\scripts\dev.ps1 db-migrate` | `make db-migrate` |

## Layout

```
backend/archon/
  api/         HTTP routes under /api/v1
  core/        contracts, pipeline, event bus
  modules/     feature modules (routing, knowledge, memory, control, execution, ...)
  adapters/    model providers, embeddings, database, OS
frontend/src/  Vue 3 app
config/        providers.yaml, permissions.yaml, knowledge.yaml
evaluation/    research harness (empty)
docs/          architecture notes and decisions
```

See [docs/architecture.md](docs/architecture.md).

## Not implemented yet

- Claude calls (the adapter raises `NotImplementedError`)
- Knowledge retrieval (RAG), long-term memory
- Intent, planning, rules, permissions, audit, execution, verification
- Circuit breaker, retries and the cloud privacy redactor. **Keep `cloud_enabled: false` until
  the redactor exists.**
- Persisting preferences and the API key (in memory only; lost on restart)
- Authentication (single local user stub), Khmer UI strings
- Voice, vision, automation
