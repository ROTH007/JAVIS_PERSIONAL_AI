# ARCHON architecture (Phase 1 summary)

The full plan is the v2 architecture document. This page records the rules the code enforces.

## Layers

```mermaid
flowchart LR
    UI[Vue frontend] -->|/api/v1| API[api/]
    API --> P[core/pipeline]
    P --> M[modules/*]
    M --> C[core/contracts]
    A[adapters/*] -. implements .-> C
    K[container.py] --> A
    K --> P
```

- **Ports and adapters.** `core/contracts` defines interfaces. `adapters/` implements them.
  Only `container.py` knows which adapter backs which contract.
- **One orchestrator.** `ArchonPipeline` owns the workflow. Modules never call each other;
  sideways effects go through the event bus.
- **AI proposes, never executes.** Model output becomes `ToolProposal`s that the control layer
  (rules → permissions → approval) must pass before the executor runs a registered tool, and the
  verifier must confirm the result.
- **Provider-agnostic core.** Only `adapters/llm`, `adapters/embeddings`,
  `modules/ai_providers`, `container.py` and settings may name a provider. A test enforces this.
- **Knowledge ≠ Memory.** Separate modules and stores; they share only the embedder contract.
- **Local by default.** Flask, Ollama and PostgreSQL bind to 127.0.0.1. Cloud is off until
  enabled, and embeddings never leave the machine.

## Enforcement

`tests/architecture/test_import_rules.py` runs the import-linter contracts in
`backend/pyproject.toml` and scans for provider names outside the allowed places.
