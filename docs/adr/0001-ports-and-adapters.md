# ADR 0001: Ports and adapters

**Status:** Accepted

## Context

ARCHON is local-first but may optionally use a cloud model, and will later act on the operating
system. Model runtimes, providers and storage are expected to change; safety rules must not.

## Decision

Core logic and modules depend only on protocols in `core/contracts`. Implementations live in
`adapters/` and are wired in `container.py`. Import-linter enforces the direction in CI/tests.

## Consequences

- Tests and offline development run on fakes, with no model runtime installed.
- Providers can be swapped by configuration.
- A new adapter needs a branch in the adapter factory; modules stay untouched.
- Some indirection: the API gets its collaborators through a `Services` object.
