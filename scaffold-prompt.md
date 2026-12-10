# ARCHON: Phase 1 scaffold prompt

> **How to use:** paste everything below the line into Claude Code (or a similar coding agent) at the root of an empty repository. It builds the project skeleton only. Ollama and Claude integration logic come in the next step.
>
> **Assumptions to confirm before running** (edit the prompt if any are wrong):
> 1. **Ollama runs natively on the host** (for GPU access); Docker Compose runs only PostgreSQL + pgvector.
> 2. **Single user, one machine.** Auth is a stub; no roles or multi-tenant code.
> 3. **Development OS is Windows first**, but the code stays cross-platform (pathlib, no shell-specific scripts beyond a Makefile plus a PowerShell equivalent).
> 4. **English-only UI strings for now**, with an i18n folder ready so Khmer can be added later.
> 5. **Python 3.12+, Node 22+**, latest stable library versions pinned in lockfiles at scaffold time.
> 6. **Cloud is off by default** (`cloud_enabled: false`); Claude is configured but disabled until the key is set.
> 7. **Monorepo**: backend and frontend in one repository.

---

## Prompt

You are scaffolding **ARCHON** (Adaptive Reasoning and Contextual Human-Oriented Operating Network), a local-first, Jarvis-style personal assistant. Your job in this task is to create the **project structure and skeleton only**: folders, configuration, interfaces (contracts), stub classes, wiring, and a passing test suite. Do **not** implement real Ollama or Claude API calls, retrieval, rule logic, or automation. Those come in later tasks.

### Stack

- **Backend:** Python 3.12+, Flask (app factory + blueprints), Pydantic v2, SQLAlchemy 2 + Alembic, `pydantic-settings`, PyYAML.
- **Frontend:** Vue 3 + Vite + TypeScript + Tailwind CSS + Pinia + Vue Router.
- **Database:** PostgreSQL 16+ with the `pgvector` extension (via Docker Compose).
- **AI providers (stubs only now):** Ollama (local, default) via the official `ollama` Python client; Claude API via the official `anthropic` SDK. Add both as dependencies but do not call them yet.
- **Later phases (folders only, no dependencies yet):** Whisper / Piper (voice), OpenCV / MediaPipe (vision), PyAutoGUI (automation).
- **Testing and quality:** Pytest, pytest-cov, import-linter, ruff, mypy; Vitest for the frontend.
- **Package management:** `uv` with `pyproject.toml` for the backend; `npm` for the frontend. Use the latest stable versions and commit the lockfiles.

### Architectural rules (must hold in the skeleton)

1. **Ports and adapters.** Core logic depends on interfaces in `core/contracts`. Anything that touches the outside world (Ollama, Claude, PostgreSQL, the OS) lives in `adapters/`.
2. **Dependency direction:** `api → core.pipeline → modules → core.contracts ← adapters`. Modules never import adapters or another module's internals. `container.py` is the only place that wires concrete classes. Enforce this with **import-linter contracts** in `pyproject.toml` (or `.importlinter`).
3. **The AI never executes anything.** AI output is a *proposal*. Only `modules/execution` (later) touches the OS, and only after `modules/control` passes the action. In the skeleton, leave this as clear stubs and docstrings.
4. **Provider-agnostic.** No code outside `adapters/llm`, `adapters/embeddings` and `modules/ai_providers` may mention Ollama or Claude by name. Model IDs live in config, never in code.
5. **Knowledge Base and Memory are separate** modules with separate repositories and (later) tables. They share only the embedder contract.
6. **Local-only network by default:** Flask binds to `127.0.0.1`. Secrets come from environment / `.env`, are never logged, and are never sent to the frontend.

### Directory layout to create

```
archon/
├── README.md
├── .gitignore
├── .env.example
├── docker-compose.yml              # postgres + pgvector only
├── Makefile                        # dev, test, lint, db-up, db-migrate
├── scripts/
│   ├── dev.ps1                     # Windows equivalents of Makefile targets
│   └── pull_models.py              # stub: reads providers.yaml, prints `ollama pull` plan (no network yet)
├── config/
│   ├── providers.yaml              # provider + routing config (see below)
│   ├── permissions.yaml            # risk tiers 0–4, empty rule list
│   └── knowledge.yaml              # categories, trust statuses, revalidation periods
├── backend/
│   ├── pyproject.toml
│   ├── alembic.ini
│   ├── migrations/                 # Alembic env + one initial migration: CREATE EXTENSION vector
│   ├── archon/
│   │   ├── __init__.py
│   │   ├── app.py                  # create_app() factory
│   │   ├── container.py            # wires contracts → adapters from settings
│   │   ├── settings.py             # pydantic-settings: env + YAML loading, validated at startup
│   │   ├── api/
│   │   │   ├── __init__.py         # registers blueprints under /api/v1
│   │   │   ├── health.py           # GET /health, GET /system/status (real, minimal)
│   │   │   ├── chat.py             # POST /chat, GET /chat/<task_id>/stream (SSE stub)
│   │   │   ├── providers.py        # GET /providers, PUT /providers/preferences, POST /providers/<name>/test
│   │   │   ├── knowledge.py        # route stubs returning 501
│   │   │   ├── memory.py           # route stubs returning 501
│   │   │   ├── approvals.py        # route stubs returning 501
│   │   │   ├── audit.py            # route stubs returning 501
│   │   │   └── settings.py         # GET/PUT /settings; PUT /settings/secrets/claude-key (write-only)
│   │   ├── core/
│   │   │   ├── contracts/
│   │   │   │   ├── llm.py          # LLMProvider protocol + LLMResult, Message, ToolProposal, HealthStatus
│   │   │   │   ├── embeddings.py   # EmbeddingProvider protocol
│   │   │   │   ├── errors.py       # ProviderError hierarchy
│   │   │   │   ├── repositories.py # KnowledgeRepository, MemoryRepository, AuditRepository protocols
│   │   │   │   └── tools.py        # Tool, ActionProposal, ExecutionResult, VerificationResult models
│   │   │   ├── pipeline.py         # ArchonPipeline: ordered stage stubs (intent → context → plan → control → execute → verify → memory)
│   │   │   └── events.py           # minimal in-process event bus
│   │   ├── modules/
│   │   │   ├── ai_providers/       # ProviderManager: routing, fallback, health (logic stubbed, see below)
│   │   │   ├── intent/
│   │   │   ├── knowledge/
│   │   │   ├── memory/
│   │   │   ├── planning/
│   │   │   ├── control/
│   │   │   │   ├── rules/
│   │   │   │   ├── permissions/
│   │   │   │   └── audit/
│   │   │   ├── execution/          # tool registry stub
│   │   │   ├── verification/
│   │   │   ├── projects/
│   │   │   ├── system_monitor/
│   │   │   ├── voice/              # Phase 5: README.md only
│   │   │   └── vision/             # Phase 5: README.md only
│   │   ├── adapters/
│   │   │   ├── llm/
│   │   │   │   ├── ollama_provider.py   # class OllamaProvider(LLMProvider): methods raise NotImplementedError
│   │   │   │   ├── claude_provider.py   # class ClaudeProvider(LLMProvider): methods raise NotImplementedError
│   │   │   │   └── fake_provider.py     # FULLY WORKING scripted fake for tests and dev
│   │   │   ├── embeddings/
│   │   │   │   ├── ollama_embedder.py   # stub
│   │   │   │   └── fake_embedder.py     # deterministic fake (hash → vector of configured dims)
│   │   │   ├── db/
│   │   │   │   ├── session.py           # SQLAlchemy engine/session factory
│   │   │   │   └── models/              # empty package with Base; tables come later
│   │   │   └── os/                      # empty, later: subprocess runner, psutil
│   │   └── logging.py              # structured logging with a secret-redaction filter
│   └── tests/
│       ├── conftest.py             # app fixture wired with FakeProvider + FakeEmbedder
│       ├── unit/
│       │   ├── test_settings.py
│       │   ├── test_contracts.py   # fakes satisfy the protocols
│       │   └── test_provider_manager.py
│       ├── api/
│       │   ├── test_health.py
│       │   └── test_providers.py
│       ├── architecture/
│       │   └── test_import_rules.py  # runs import-linter
│       └── security/               # empty, README.md: red-team suite goes here
├── frontend/
│   ├── package.json
│   ├── vite.config.ts              # dev proxy /api → http://127.0.0.1:5000
│   ├── tailwind.config.ts
│   ├── index.html
│   └── src/
│       ├── main.ts
│       ├── App.vue
│       ├── router/index.ts
│       ├── stores/                 # Pinia: chat.ts, providers.ts, settings.ts
│       ├── services/api.ts         # typed fetch wrapper for /api/v1
│       ├── i18n/en.json            # UI strings (Khmer file added later)
│       ├── views/                  # ChatView, KnowledgeView, ApprovalsView, SettingsView, StatusView (placeholders)
│       └── components/             # AppShell with sidebar nav, ProviderStatusBadge
├── evaluation/
│   ├── README.md                   # research harness goes here (datasets/, runs/, reports/)
│   ├── datasets/.gitkeep
│   └── reports/.gitkeep
└── docs/
    ├── architecture.md             # short summary of the rules above + dependency diagram (Mermaid)
    └── adr/0001-ports-and-adapters.md
```

### Contracts to write (real code, not stubs)

Write these as `typing.Protocol` classes plus Pydantic models in `core/contracts/`:

```python
# core/contracts/llm.py
class Message(BaseModel):
    role: Literal["system", "user", "assistant", "tool"]
    content: str

class ToolProposal(BaseModel):      # the AI proposes, it never executes
    tool: str
    params: dict[str, Any]
    reason: str | None = None

class Usage(BaseModel):
    tokens_in: int = 0
    tokens_out: int = 0
    latency_ms: int = 0

class LLMResult(BaseModel):          # every provider maps to this one shape
    text: str
    structured_output: dict[str, Any] | None = None
    tool_proposals: list[ToolProposal] = []
    usage: Usage
    provider: str
    model: str
    finish_reason: str

class HealthStatus(BaseModel):
    provider: str
    available: bool
    latency_ms: int | None = None
    detail: str | None = None

class LLMProvider(Protocol):
    name: str
    def chat(self, messages: list[Message], *, model: str, tools: list[dict] | None = None,
             schema: dict | None = None, options: dict | None = None) -> LLMResult: ...
    def stream(self, messages: list[Message], *, model: str,
               options: dict | None = None) -> Iterator[str]: ...
    def health(self) -> HealthStatus: ...
    def list_models(self) -> list[str]: ...
```

```python
# core/contracts/embeddings.py
class EmbeddingProvider(Protocol):
    model_id: str
    dimensions: int
    def embed(self, texts: list[str]) -> list[list[float]]: ...
```

```python
# core/contracts/errors.py
class ProviderError(Exception): ...
class ProviderUnavailable(ProviderError): ...
class ProviderTimeout(ProviderError): ...
class RateLimited(ProviderError): ...
class ContextTooLong(ProviderError): ...
class InvalidOutput(ProviderError): ...
class AuthError(ProviderError): ...
```

### Provider Manager (skeleton with working routing)

In `modules/ai_providers/manager.py`, implement `ProviderManager` with:

- `__init__(providers: dict[str, LLMProvider], routes: RoutingConfig, settings)`.
- `chat(task_type: str, messages, **kw) -> LLMResult`: walks the route for `task_type` in order; on `ProviderUnavailable` or `ProviderTimeout` tries the next entry; **skips any cloud provider when `cloud_enabled` is false**; raises `ProviderUnavailable` if the route is exhausted.
- `health() -> list[HealthStatus]`.
- Leave circuit breaker, retries/backoff and the privacy redactor as clearly marked `TODO(phase-2)` stubs with docstrings describing the intended behaviour (circuit opens after 3 failures, half-open after 60 s; redactor strips Restricted knowledge and personal Memory before any cloud call).

This logic must be fully tested using `FakeProvider` instances, including: first choice succeeds; first fails and fallback succeeds; cloud skipped when disabled; all fail raises.

### `config/providers.yaml` (create exactly this shape)

```yaml
cloud_enabled: false          # Claude is never called unless this is true
default_provider: ollama

providers:
  ollama:
    kind: local
    enabled: true
    base_url: http://127.0.0.1:11434
    timeout_s: 120
  claude:
    kind: cloud
    enabled: true             # still gated by cloud_enabled + API key present
    api_key_env: ANTHROPIC_API_KEY
    timeout_s: 60
  fake:
    kind: local
    enabled: false            # tests and offline dev only

models:                       # role → model; benchmark before changing defaults
  ollama:
    router:  "CHANGE_ME_small_model"
    main:    "CHANGE_ME_main_model"
    coding:  "CHANGE_ME_coding_model"
    embed:   "qwen3-embedding:0.6b"
  claude:
    fast:    "claude-haiku-5-5"
    main:    "claude-sonnet-5-5"
    deep:    "claude-opus-5-5"

embeddings:
  provider: ollama
  model_role: embed
  dimensions: 1024

routing:                      # task_type → ordered [provider, model_role]
  intent:    [[ollama, router]]
  chat:      [[ollama, main],   [claude, fast]]
  planning:  [[ollama, main],   [claude, main]]
  coding:    [[ollama, coding], [claude, main]]
  reasoning: [[claude, deep],   [ollama, main]]
  embedding: [[ollama, embed]]   # never cloud
```

Settings must validate this file at startup with Pydantic (unknown provider in a route, missing model role, or `embedding` routed to a cloud provider are startup errors). An environment variable `ARCHON_PROVIDER_OVERRIDE=fake` must switch every route to `FakeProvider`, so the app runs with no Ollama installed.

### Other files

- **`.env.example`:** `DATABASE_URL`, `ANTHROPIC_API_KEY=` (empty), `ARCHON_ENV=development`, `ARCHON_PROVIDER_OVERRIDE=`, `FLASK_RUN_HOST=127.0.0.1`. Never commit a real `.env`.
- **`docker-compose.yml`:** one `db` service using the official `pgvector/pgvector` image (Postgres 16 or 17), port bound to `127.0.0.1:5432`, named volume. No Ollama container.
- **`config/permissions.yaml`:** tiers `0 read-only`, `1 low`, `2 medium`, `3 high`, `4 forbidden` with descriptions and default decisions (`allow`, `allow`, `ask`, `ask+reauth`, `deny`); `rules: []`.
- **`config/knowledge.yaml`:** categories (User, Project, Technical, System, Operational); `trust_status` values (Trusted, User-provided, Pending, Outdated, Rejected, Archived); `access_level` values (Normal, Restricted); revalidation defaults (System 30 days, Technical 180 days).
- **`/api/v1/providers`:** returns configured providers with `enabled`, `kind`, model roles and a health status (from the stubs or the fake). It must never include the API key.
- **`/api/v1/chat`:** with `FakeProvider`, returns a scripted reply so the frontend can be exercised end to end. The SSE endpoint streams the fake reply word by word.
- **Frontend:** an app shell with a sidebar (Chat, Knowledge, Approvals, Status, Settings), a working Chat view that talks to the fake backend, a Status view showing provider health, and placeholder pages for the rest. Dark theme with a cyan accent.
- **`README.md`:** what ARCHON is (one paragraph), prerequisites, quick start (`docker compose up -d db`, backend install + migrate + run, frontend install + run, run with `ARCHON_PROVIDER_OVERRIDE=fake`), project layout summary, and a "Not implemented yet" list.

### Out of scope for this task

Real Ollama or Claude calls, database tables beyond the pgvector extension, RAG/retrieval, rule or permission logic, the executor and verifier, voice, vision, PyAutoGUI, authentication beyond a stub, Docker images for the app itself.

### Acceptance criteria (verify each before finishing)

1. `docker compose up -d db` starts Postgres and `alembic upgrade head` creates the `vector` extension.
2. The backend starts on `127.0.0.1` with `ARCHON_PROVIDER_OVERRIDE=fake` and **no Ollama installed**; `GET /api/v1/health` returns 200.
3. `pytest` passes, including the ProviderManager fallback tests and the import-linter architecture test; coverage of `core/` and `modules/ai_providers/` is at least 80%.
4. `ruff check` and `mypy archon` pass with no errors.
5. `npm run build` and `npm run test` pass in `frontend/`; the Chat view gets a reply from the fake provider in the browser.
6. `grep -ri "ollama\|anthropic\|claude"` outside `adapters/`, `modules/ai_providers/`, `config/`, docs and tests returns nothing.
7. No secret appears in logs or API responses (add a test that sets a fake key and checks `/providers` and `/settings`).

### When you finish

Reply with: the final tree (two levels deep), the commands to run it, the acceptance-criteria results (pass/fail with output), and a list of every assumption or deviation you made. Do not start on Ollama or Claude integration.
