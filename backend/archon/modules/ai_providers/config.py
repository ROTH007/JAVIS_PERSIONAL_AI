"""Validated shape of config/providers.yaml."""

from typing import Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, model_validator

FAKE_PROVIDER = "fake"
EMBEDDING_TASK = "embedding"

RoutingConfig = dict[str, list[tuple[str, str]]]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ProviderEntry(_Strict):
    kind: Literal["local", "cloud"]
    enabled: bool = True
    base_url: str | None = None
    api_key_env: str | None = None
    timeout_s: float = Field(default=60, gt=0)
    num_ctx: int | None = Field(default=None, gt=0)
    keep_alive: str | None = None
    think: bool = False

    @model_validator(mode="after")
    def _local_means_this_machine(self) -> "ProviderEntry":
        # Otherwise a "local" provider could send data off the machine past the cloud gate.
        host = urlsplit(self.base_url).hostname if self.base_url else None
        if self.kind == "local" and host not in (None, "127.0.0.1", "localhost", "::1"):
            raise ValueError("a local provider's base_url must be a loopback address")
        return self


class EmbeddingsConfig(_Strict):
    provider: str
    model_role: str
    dimensions: int = Field(gt=0)


class ProvidersConfig(_Strict):
    cloud_enabled: bool = False
    default_provider: str
    providers: dict[str, ProviderEntry]
    models: dict[str, dict[str, str]]
    embeddings: EmbeddingsConfig
    routing: RoutingConfig

    @model_validator(mode="after")
    def _check_references(self) -> "ProvidersConfig":
        if self.default_provider not in self.providers:
            raise ValueError(f"default_provider '{self.default_provider}' is not a known provider")
        for task, route in self.routing.items():
            if not route:
                raise ValueError(f"route '{task}' is empty")
            for provider, role in route:
                self._check_target(f"route '{task}'", provider, role)
                if task == EMBEDDING_TASK and self.providers[provider].kind == "cloud":
                    raise ValueError("embedding must never be routed to a cloud provider")
        emb = self.embeddings
        self._check_target("embeddings", emb.provider, emb.model_role)
        if self.providers[emb.provider].kind == "cloud":
            raise ValueError("embedding must never use a cloud provider")
        return self

    def _check_target(self, where: str, provider: str, role: str) -> None:
        if provider not in self.providers:
            raise ValueError(f"{where} uses unknown provider '{provider}'")
        if role not in self.models.get(provider, {}):
            raise ValueError(f"{where}: provider '{provider}' has no model for role '{role}'")

    def with_fake_override(self) -> "ProvidersConfig":
        """Return a copy in which every route and the embedder use the fake provider."""
        roles = {role for route in self.routing.values() for _, role in route}
        roles.add(self.embeddings.model_role)
        # Other local runtimes are switched off so nothing tries to contact them.
        providers = {
            name: entry.model_copy(update={"enabled": False}) if entry.kind == "local" else entry
            for name, entry in self.providers.items()
        }
        providers[FAKE_PROVIDER] = ProviderEntry(kind="local", enabled=True)
        return ProvidersConfig(
            cloud_enabled=False,
            default_provider=FAKE_PROVIDER,
            providers=providers,
            models={**self.models, FAKE_PROVIDER: {r: f"fake-{r}" for r in sorted(roles)}},
            embeddings=self.embeddings.model_copy(update={"provider": FAKE_PROVIDER}),
            routing={task: [(FAKE_PROVIDER, route[0][1])] for task, route in self.routing.items()},
        )
