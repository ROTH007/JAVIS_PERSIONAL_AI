"""ProviderManager: picks a provider per task type, falls back in order, gates the cloud.

The rest of ARCHON asks for a capability (chat, planning, coding...) and gets a normalized
LLMResult back. It never names Ollama or Claude.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from archon.core.contracts.errors import ProviderTimeout, ProviderUnavailable
from archon.core.contracts.llm import HealthStatus, LLMProvider, LLMResult, Message

log = logging.getLogger("archon.providers")

FALLBACK_ERRORS = (ProviderUnavailable, ProviderTimeout)


@dataclass(frozen=True)
class RouteStep:
    """One entry in a task route: which provider, and which concrete model."""

    provider: str
    model: str


class ProviderManager:
    def __init__(
        self,
        providers: Mapping[str, LLMProvider],
        routes: Mapping[str, Sequence[RouteStep]],
        *,
        cloud_enabled: Callable[[], bool] | bool = False,
    ) -> None:
        self._providers = dict(providers)
        self._routes = {task: list(steps) for task, steps in routes.items()}
        self._cloud_enabled = cloud_enabled
        for task, steps in self._routes.items():
            for step in steps:
                if step.provider not in self._providers:
                    raise ValueError(f"route '{task}' uses unregistered provider '{step.provider}'")

    @property
    def cloud_enabled(self) -> bool:
        flag = self._cloud_enabled
        return flag() if callable(flag) else flag

    @property
    def providers(self) -> dict[str, LLMProvider]:
        return dict(self._providers)

    def routes(self) -> dict[str, list[RouteStep]]:
        return {task: list(steps) for task, steps in self._routes.items()}

    def candidates(self, task_type: str) -> list[RouteStep]:
        """Route entries for a task, minus cloud providers while cloud is disabled."""
        if task_type not in self._routes:
            raise KeyError(f"no route configured for task type '{task_type}'")
        allowed = []
        for step in self._routes[task_type]:
            if self._providers[step.provider].kind == "cloud" and not self.cloud_enabled:
                log.info("skipping cloud provider %s: cloud disabled", step.provider)
                continue
            allowed.append(step)
        return allowed

    def chat(self, task_type: str, messages: list[Message], **kwargs: Any) -> LLMResult:
        """Try each allowed route entry in order; fall back on Unavailable / Timeout."""
        # TODO(phase-2): privacy redactor. Before any cloud call, strip Restricted knowledge and
        # personal Memory from `messages` per user settings, and log what was sent.
        # TODO(phase-2): retries with backoff for ProviderTimeout and RateLimited.
        errors: list[str] = []
        for step in self.candidates(task_type):
            provider = self._providers[step.provider]
            # TODO(phase-2): circuit breaker per provider (open after 3 failures,
            # half-open after 60 s); skip providers whose circuit is open.
            try:
                return provider.chat(messages, model=step.model, **kwargs)
            except FALLBACK_ERRORS as exc:
                log.warning("provider %s failed for %s: %s", step.provider, task_type, exc)
                errors.append(f"{step.provider}: {exc}")
        detail = "; ".join(errors) or "no provider allowed for this task"
        raise ProviderUnavailable(f"all providers failed for '{task_type}' ({detail})")

    def stream(self, task_type: str, messages: list[Message], **kwargs: Any) -> Iterator[str]:
        """Stream from the first provider that can start. Falls back only before the first token."""
        errors: list[str] = []
        for step in self.candidates(task_type):
            provider = self._providers[step.provider]
            try:
                iterator = provider.stream(messages, model=step.model, **kwargs)
                first = next(iterator, None)
            except FALLBACK_ERRORS as exc:
                errors.append(f"{step.provider}: {exc}")
                continue
            if first is not None:
                yield first
            yield from iterator
            return
        detail = "; ".join(errors) or "no provider allowed for this task"
        raise ProviderUnavailable(f"all providers failed for '{task_type}' ({detail})")

    def health(self) -> list[HealthStatus]:
        statuses = []
        for name, provider in self._providers.items():
            try:
                statuses.append(provider.health())
            except Exception as exc:  # health must never crash the status page
                statuses.append(HealthStatus(provider=name, available=False, detail=str(exc)))
        return statuses

    def check(self, name: str) -> HealthStatus:
        if name not in self._providers:
            raise KeyError(name)
        return self._providers[name].health()
