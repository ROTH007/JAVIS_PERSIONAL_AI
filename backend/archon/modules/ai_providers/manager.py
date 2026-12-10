"""Routes a task type to the first usable provider, falling back on outages."""

import logging
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from itertools import chain
from typing import Any

from archon.core.contracts.errors import ProviderTimeout, ProviderUnavailable
from archon.core.contracts.llm import (
    HealthStatus,
    LLMProvider,
    LLMResult,
    Message,
    ToolProposal,
)
from archon.modules.ai_providers.circuit import CircuitBreaker
from archon.modules.ai_providers.config import ProvidersConfig, RoutingConfig
from archon.modules.ai_providers.privacy import redact_for_cloud

log = logging.getLogger(__name__)


@dataclass
class TokenStream:
    provider: str
    model: str
    tokens: Iterator[str | ToolProposal]


class ProviderManager:
    def __init__(
        self,
        providers: dict[str, LLMProvider],
        routes: RoutingConfig,
        settings: ProvidersConfig,
        *,
        has_api_key: Callable[[str], bool] = lambda _name: False,
    ) -> None:
        self._providers = providers
        self._routes = routes
        self._settings = settings
        self._has_api_key = has_api_key
        self._circuit = CircuitBreaker()

    def blocked_reason(self, name: str) -> str | None:
        """Why `name` must not be called, or None if it may be."""
        entry = self._settings.providers.get(name)
        if entry is None or name not in self._providers:
            return "not configured"
        if not entry.enabled:
            return "disabled"
        if entry.kind == "cloud":
            if not self._settings.cloud_enabled:
                return "cloud is disabled"
            if not self._has_api_key(name):
                return "no API key"
        return None

    def _candidates(
        self, task_type: str, messages: list[Message], local_only: bool = False
    ) -> Iterator[tuple[LLMProvider, str, list[Message]]]:
        for name, role in self._routes.get(task_type, []):
            if self.blocked_reason(name) or not self._circuit.allows(name):
                continue
            is_cloud = self._settings.providers[name].kind == "cloud"
            if is_cloud and local_only:
                continue
            outgoing = redact_for_cloud(messages) if is_cloud else messages
            yield self._providers[name], self._settings.models[name][role], outgoing

    def chat(
        self, task_type: str, messages: list[Message], *, local_only: bool = False, **kw: Any
    ) -> LLMResult:
        last_error: Exception | None = None
        for provider, model, outgoing in self._candidates(task_type, messages, local_only):
            try:
                result = provider.chat(outgoing, model=model, **kw)
            except (ProviderUnavailable, ProviderTimeout) as exc:
                log.warning("provider %s failed for %s: %s", provider.name, task_type, exc)
                self._circuit.record_failure(provider.name)
                last_error = exc
                continue
            self._circuit.record_success(provider.name)
            return result
        raise ProviderUnavailable(f"no provider available for task '{task_type}'") from last_error

    def stream(
        self,
        task_type: str,
        messages: list[Message],
        *,
        local_only: bool = False,
        tools: list[dict[str, Any]] | None = None,
    ) -> TokenStream:
        """Like chat, but fallback is only possible until the first token arrives."""
        last_error: Exception | None = None
        for provider, model, outgoing in self._candidates(task_type, messages, local_only):
            tokens = provider.stream(outgoing, model=model, tools=tools)
            try:
                first = next(tokens, "")
            except (ProviderUnavailable, ProviderTimeout) as exc:
                log.warning("provider %s failed for %s: %s", provider.name, task_type, exc)
                self._circuit.record_failure(provider.name)
                last_error = exc
                continue
            self._circuit.record_success(provider.name)
            return TokenStream(provider.name, model, chain([first], tokens))
        raise ProviderUnavailable(f"no provider available for task '{task_type}'") from last_error

    def health(self) -> list[HealthStatus]:
        return [self.check(name) for name in self._settings.providers]

    def check(self, name: str) -> HealthStatus:
        """Health of one provider. Blocked providers are never contacted."""
        reason = self.blocked_reason(name)
        if reason:
            return HealthStatus(provider=name, available=False, detail=reason)
        try:
            return self._providers[name].health()
        except NotImplementedError:
            return HealthStatus(provider=name, available=False, detail="not implemented yet")
        except Exception as exc:
            log.warning("health check for %s failed: %s", name, type(exc).__name__)
            return HealthStatus(provider=name, available=False, detail=type(exc).__name__)
