# ARCHON architecture

## Rules

1. **Ports and adapters.** Core logic depends on interfaces in `core/contracts`. Anything that
   touches the outside world (Ollama, Claude, PostgreSQL, the OS) lives in `adapters/`.
2. **Dependency direction.** `api → core.pipeline → modules → core.contracts ← adapters`.
   Modules never import adapters or each other. Only `container.py` wires concrete classes.
3. **The AI never executes anything.** Model output is a proposal. Only `modules/execution` will
   touch the OS, and only after `modules/control` passes the action.
4. **Provider-agnostic.** Vendor names appear in code only under `adapters/llm`,
   `adapters/embeddings` and `modules/ai_providers`. Model IDs live in `config/providers.yaml`.
5. **Knowledge Base and Memory are separate** modules, repositories and (later) tables. They
   share only the embedder contract.
6. **Local only by default.** The server binds to the loopback interface and rejects foreign
   `Host` headers. Secrets come from the environment, are redacted from logs and are never
   returned by the API.

Rules 1, 2 and 4 are enforced by tests (`import-linter` contracts in `backend/pyproject.toml`
and `tests/architecture/`).

## Dependencies

```mermaid
flowchart TD
    UI[Vue frontend] -->|HTTP /api/v1| API[api]
    API --> PIPE[core.pipeline]
    PIPE --> MOD[modules]
    MOD --> CON[core.contracts]
    ADP[adapters] --> CON
    CTR[container.py] -. wires .-> ADP
    CTR -. wires .-> MOD
    ADP --> EXT[(Ollama / Claude / PostgreSQL / OS)]
```

## Request pipeline

`intent → context → plan → control → execute → verify → memory`. `context` adds recent turns of
the conversation, `plan` asks the routed provider for a reply (streaming it when the client asks)
and `memory` saves the turn. The transcript is separate from the long-term Memory module.

## Laptop health check

`adapters/os` reads the machine (the only place that does), `modules/system_monitor` turns
readings into findings, and `modules/intent` spots chat requests that need it. The pipeline
adds the findings to the model's instructions; such turns never go to a cloud provider.

## Provider routing

`config/providers.yaml` maps each task type to an ordered list of `[provider, model_role]`.
`ProviderManager` falls back on `ProviderUnavailable` and `ProviderTimeout`, and skips cloud
providers unless `cloud_enabled` is true **and** an API key is present.
