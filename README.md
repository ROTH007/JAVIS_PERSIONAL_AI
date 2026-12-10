# ARCHON

**Adaptive Reasoning and Contextual Human-Oriented Operating Network** is a local-first,
Jarvis-style personal assistant. It runs AI models locally through Ollama by default, can fall
back to the Claude API when you allow it, keeps a governed Knowledge Base separate from personal
Memory, and never lets the AI execute anything directly: every action passes a rule engine and a
permission engine, then gets verified.

> **Status: Phase 1 scaffold.** The structure, contracts, configuration and a working
> fake provider are in place. Real Ollama and Claude calls arrive in Phase 2.

## Prerequisites

- Python 3.12+ and [uv](https://docs.astral.sh/uv/)
- Node.js 22+ and npm
- Docker (for PostgreSQL + pgvector only)
- [Ollama](https://ollama.com) installed natively on the host (needed from Phase 2)

## Quick start

```bash
cp .env.example .env

# 1. Database (PostgreSQL + pgvector)
docker compose up -d db

# 2. Backend
cd backend
uv sync
uv run alembic upgrade head
ARCHON_PROVIDER_OVERRIDE=fake uv run flask --app archon.app:create_app run --host 127.0.0.1 --port 5000

# 3. Frontend (new terminal)
cd frontend
npm install
npm run dev        # http://127.0.0.1:5173
```

On Windows, use `.\scripts\dev.ps1 <target>` (for example `.\scripts\dev.ps1 dev-fake`) in place
of the Makefile targets. `ARCHON_PROVIDER_OVERRIDE=fake` routes every task to a scripted fake
model, so the whole app runs without Ollama or an API key.

## Checks

```bash
make check     # ruff, mypy, pytest (incl. architecture rules), frontend build + tests
```

## Layout

| Path | What it holds |
| --- | --- |
| `config/` | `providers.yaml` (providers, model roles, routing), `permissions.yaml` (risk tiers), `knowledge.yaml` (trust levels) |
| `backend/archon/core/contracts` | Ports: `LLMProvider`, `EmbeddingProvider`, errors, repositories, tool shapes |
| `backend/archon/core/pipeline.py` | The one orchestrator: intent → context → plan → control → execute → verify → memory |
| `backend/archon/modules/` | One folder per capability; `ai_providers` holds the Provider Manager |
| `backend/archon/adapters/` | Ollama, Claude, fake providers, embedders, PostgreSQL, OS |
| `backend/archon/container.py` | The only place that wires adapters to contracts |
| `backend/archon/api/` | Flask blueprints under `/api/v1` |
| `frontend/` | Vue 3 + Vite + TypeScript + Tailwind + Pinia |
| `evaluation/` | Research harness (datasets, reports) |
| `docs/` | Architecture notes and ADRs |

Dependency rule, enforced by import-linter in the test suite:
`api → core.pipeline → modules → core.contracts ← adapters`.

## Switching providers

Edit `config/providers.yaml`:

- `cloud_enabled: true` allows the Claude API (it also needs `ANTHROPIC_API_KEY`).
- `models:` maps roles (router, main, coding, embed…) to model IDs. Replace the `CHANGE_ME`
  values with the Ollama models you pull (`python scripts/pull_models.py` prints the commands).
- `routing:` lists, per task type, which provider/role to try first and what to fall back to.
  Embeddings may never route to a cloud provider; startup fails if they do.

## Not implemented yet

- Real Ollama and Claude API calls, retries, circuit breaker, privacy redactor (Phase 2)
- Intent recognition, structured planning, second-opinion mode (Phase 2)
- Knowledge Base, Memory, projects, database tables (Phase 3)
- Rule engine, permission engine, approvals, executor, verifier, audit log (Phase 4)
- Voice (Whisper, Piper) and vision (OpenCV, MediaPipe) (Phase 5)
- Authentication beyond local-only binding; encrypted key storage
