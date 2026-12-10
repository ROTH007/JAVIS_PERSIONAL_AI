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

## Knowledge Base

Open **Knowledge** in the UI, or use `/api/v1/knowledge`. Every record has a source, a category,
a trust status and an access level, and every change is versioned and logged.

- Things you add start as **User-provided**; uploads and AI suggestions start as **Pending**;
  registered project files and documents from `authoritative_sources` start as **Trusted**.
  The AI can never make anything Trusted.
- New knowledge that closely matches a Trusted record but says something different is held as
  Pending and flagged as a conflict. Records past their revalidation date become **Outdated**
  when `POST /api/v1/knowledge/expire-due` runs.
- Search is hybrid (pgvector cosine + PostgreSQL full text, merged with reciprocal rank fusion).
  Chat only gets Trusted and User-provided knowledge, never Restricted, and shows what it used.
- Embeddings come from the `embed` model in `config/providers.yaml` (`ollama pull qwen3-embedding:0.6b`).
- `ARCHON_KNOWLEDGE_STORE=memory` keeps it in memory only (no database needed, nothing saved).
- PostgreSQL tests: set `ARCHON_TEST_DATABASE_URL` to a migrated database and run
  `uv run pytest tests/integration` (they empty the knowledge tables).

## Dashboard

The home page shows live system readings, provider status, knowledge counts, quick actions,
recent activity and a command bar that starts a new chat. Readings are sampled every 15 seconds
while the tab is visible. The GPU reading is shown as unavailable: it is not built.

## Clap to wake

The page opens on a resting ring. Clap twice within a second, or press **Tap to wake**. JAVIS says
"Welcome home, sir" and the ring gives way to the dashboard, while JAVIS goes on to read a short
laptop health summary (no language model involved) and ask how it can help. Reloading the page
brings the ring back.

Clap detection runs entirely in the browser: the microphone is reduced to loudness figures in an
audio worklet, nothing is recorded or sent, and the microphone is released when you leave the tab
or once the greeting is over. It looks for two sudden, bright, very short sounds, so other sharp
noises can trigger it. Thresholds are in `frontend/src/wake/clapDetector.ts`.

## Voice

Download the speech models once (about 560 MB, needs internet):

```powershell
backend\.venv\Scripts\python.exe scripts\download_voice_models.py
```

- **Talk:** on the Chat page, hold the mic button (or focus it and hold Space), speak, release.
  faster-whisper turns the recording into text on this machine, and it is sent like a typed
  message, so "check my laptop" works by voice too. English only.
- **Listen:** replies are read aloud with Kokoro (voice `bm_daniel`), a sentence at a time while
  the model is still writing. If Kokoro cannot run, Piper is used. The speaker button on the Chat page
  mutes it.

Audio is never saved or sent anywhere. Voice and speech model are set in `config/voice.yaml`.
Licences: the [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) model is Apache 2.0 and
`kokoro-onnx` is MIT; it relies on eSpeak NG, which is GPL-3.0, as is Piper. The Piper backup voice
(`en_GB-semaine-medium`, speaker `obadiah`) is trained on
[SEMAINE](https://github.com/marytts/dfki-semaine-data) data, CC BY-NC-SA 4.0 (non-commercial).

## Time and weather

The model has no clock, so the app gives it one: obvious time and date questions get this
computer's clock added to the prompt, and for other wording the model can call a read-only
`get_current_time` tool.

Weather questions are answered from [Open-Meteo](https://open-meteo.com/) (free, no API key,
non-commercial use). No model is involved, and only the coordinates in `.env` are sent:
`WEATHER_CITY`, `WEATHER_LATITUDE`, `WEATHER_LONGITUDE`. It reports current conditions for that
one place; there is no forecast.

## Laptop health check

The **Status** page and `GET /api/v1/system/health` report processor, memory, disks, battery,
temperature, network, uptime and the top processes, with plain-language findings. In chat,
requests such as "check my laptop" or "why is my PC slow?" run the same check and the model
explains it. It is **read-only**: suggestions are text and nothing is executed.

- Temperature comes from the Windows thermal zone counter, which may not be the processor itself.
- Battery health is the battery driver's full-charge capacity divided by its design capacity.
- Network status means an adapter has an address; internet access is not tested.
- A check takes a few seconds, mostly spent reading processes.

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
- Long-term memory; PDF/Office uploads and scheduled revalidation for the Knowledge Base
- Intent, planning, rules, permissions, audit, execution, verification
- Circuit breaker, retries and the cloud privacy redactor. **Keep `cloud_enabled: false` until
  the redactor exists.**
- Persisting preferences and the API key (in memory only; lost on restart)
- Authentication (single local user stub), Khmer UI strings
- Vision, automation, wake-word listening
