"""Application settings: environment variables plus validated YAML config.

Everything is validated at startup, so a bad config fails fast instead of mid-request.
"""

from __future__ import annotations

from functools import cached_property
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG_DIR = REPO_ROOT / "config"


class ProviderConfig(BaseModel):
    kind: Literal["local", "cloud"]
    enabled: bool = True
    base_url: str | None = None
    api_key_env: str | None = None
    timeout_s: float = 60


class EmbeddingsConfig(BaseModel):
    provider: str
    model_role: str
    dimensions: int = Field(gt=0, le=2000)  # pgvector HNSW limit for `vector`


class RouteEntry(BaseModel):
    provider: str
    model_role: str


class ProvidersConfig(BaseModel):
    """Shape of config/providers.yaml."""

    cloud_enabled: bool = False
    default_provider: str
    providers: dict[str, ProviderConfig]
    models: dict[str, dict[str, str]]
    embeddings: EmbeddingsConfig
    routing: dict[str, list[RouteEntry]]

    @model_validator(mode="before")
    @classmethod
    def _routes_from_pairs(cls, data: Any) -> Any:
        """Accept routes written as [provider, role] pairs in YAML."""
        if isinstance(data, dict) and isinstance(data.get("routing"), dict):
            data = dict(data)
            data["routing"] = {
                task: [
                    {"provider": e[0], "model_role": e[1]} if isinstance(e, list | tuple) else e
                    for e in entries
                ]
                for task, entries in data["routing"].items()
            }
        return data

    @model_validator(mode="after")
    def _check_references(self) -> ProvidersConfig:
        if self.default_provider not in self.providers:
            raise ValueError(f"default_provider '{self.default_provider}' is not configured")
        for task, entries in self.routing.items():
            if not entries:
                raise ValueError(f"route '{task}' has no entries")
            for entry in entries:
                self._check_entry(f"route '{task}'", entry.provider, entry.model_role)
        emb = self.embeddings
        self._check_entry("embeddings", emb.provider, emb.model_role)
        if self.providers[emb.provider].kind == "cloud":
            raise ValueError("embeddings must use a local provider (the index must stay local)")
        for entry in self.routing.get("embedding", []):
            if self.providers[entry.provider].kind == "cloud":
                raise ValueError("route 'embedding' must never use a cloud provider")
        return self

    def _check_entry(self, where: str, provider: str, role: str) -> None:
        if provider not in self.providers:
            raise ValueError(f"{where}: unknown provider '{provider}'")
        if role not in self.models.get(provider, {}):
            raise ValueError(f"{where}: provider '{provider}' has no model role '{role}'")

    def model_for(self, provider: str, role: str) -> str:
        return self.models[provider][role]


def load_providers_config(path: Path) -> ProvidersConfig:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return ProvidersConfig.model_validate(data)


class Settings(BaseSettings):
    """Environment-driven settings. Secrets are SecretStr so they never print."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    archon_env: Literal["development", "test", "production"] = "development"
    database_url: str = "postgresql+psycopg://archon:archon@127.0.0.1:5432/archon"
    anthropic_api_key: SecretStr | None = None
    archon_provider_override: Literal["", "fake"] = ""
    archon_config_dir: Path = DEFAULT_CONFIG_DIR

    @cached_property
    def providers(self) -> ProvidersConfig:
        return load_providers_config(self.archon_config_dir / "providers.yaml")

    @property
    def use_fake_providers(self) -> bool:
        return self.archon_provider_override == "fake"

    @property
    def claude_key_present(self) -> bool:
        return bool(self.anthropic_api_key and self.anthropic_api_key.get_secret_value())

    def secret_values(self) -> list[str]:
        """Raw secret strings, used only to redact them from logs."""
        key = self.anthropic_api_key
        return [key.get_secret_value()] if key and key.get_secret_value() else []

    def public_view(self) -> dict[str, Any]:
        """Settings safe to return to the frontend. Never includes secrets."""
        return {
            "env": self.archon_env,
            "cloud_enabled": self.providers.cloud_enabled,
            "default_provider": self.providers.default_provider,
            "provider_override": self.archon_provider_override or None,
            "claude_key_set": self.claude_key_present,
        }
