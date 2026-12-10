# ADR 0001: Ports and adapters with a single pipeline

- **Status:** Accepted (Phase 1)
- **Date:** 2026-12-10

## Context

ARCHON must switch between a local model (Ollama) and a cloud model (Claude) without the rest
of the code noticing, must be testable without a GPU or network, and must never let AI output
reach the operating system without validation.

## Decision

Core logic depends only on interfaces in `core/contracts`. Ollama, Claude, PostgreSQL and the OS
are adapters wired in `container.py`. One `ArchonPipeline` orchestrates every request. Every
contract has a fake (`FakeProvider`, `FakeEmbedder`) used by tests and offline development.
import-linter contracts fail the build on a forbidden import.

## Consequences

- Swapping or adding a provider is a new adapter plus config, with no change to modules.
- Tests run in under a second with no external services.
- Slightly more indirection than calling SDKs directly, accepted for testability and safety.
