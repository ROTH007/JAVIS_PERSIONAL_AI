"""Environment + YAML configuration, validated at startup."""

import os
from ipaddress import ip_address
from pathlib import Path
from typing import Any, Literal

import yaml
from dotenv import dotenv_values
from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from archon.modules.ai_providers.config import FAKE_PROVIDER, ProvidersConfig
from archon.modules.knowledge.config import KnowledgeConfig

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ENV_FILE = REPO_ROOT / ".env"


class EnvSettings(BaseSettings):
    model_config = SettingsConfigDict(
        extra="ignore", env_file_encoding="utf-8", hide_input_in_errors=True
    )

    database_url: SecretStr = SecretStr("postgresql+psycopg://archon:archon@127.0.0.1:5432/archon")
    archon_env: str = "development"
    archon_provider_override: str = ""
    # "memory" keeps chat history only until the backend stops (no database needed).
    archon_history: Literal["database", "memory"] = "database"
    # "memory" keeps the Knowledge Base only until the backend stops (no database needed).
    archon_knowledge_store: Literal["database", "memory"] = "database"
    archon_config_dir: Path = REPO_ROOT / "config"
    flask_run_host: str = "127.0.0.1"
    flask_run_port: int = 5000

    @field_validator("archon_provider_override")
    @classmethod
    def _only_fake(cls, value: str) -> str:
        if value not in ("", FAKE_PROVIDER):
            raise ValueError("ARCHON_PROVIDER_OVERRIDE must be empty or 'fake'")
        return value

    @field_validator("flask_run_host")
    @classmethod
    def _loopback_only(cls, value: str) -> str:
        if value != "localhost" and not ip_address(value).is_loopback:
            raise ValueError("FLASK_RUN_HOST must be a loopback address (there is no auth yet)")
        return value


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AppConfig(_Strict):
    # Also read by frontend/vite.config.ts, which expects a plain `name: Word` line.
    name: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9 _-]{0,23}$")


class Tier(_Strict):
    name: str
    description: str
    default_decision: Literal["allow", "ask", "ask+reauth", "deny"]


class PermissionsConfig(_Strict):
    tiers: dict[int, Tier]
    rules: list[dict[str, Any]]

    @field_validator("tiers")
    @classmethod
    def _all_tiers(cls, value: dict[int, Tier]) -> dict[int, Tier]:
        if set(value) != set(range(5)):
            raise ValueError("tiers 0-4 must all be defined")
        return value


class Settings(BaseModel):
    env: EnvSettings
    app: AppConfig
    providers: ProvidersConfig
    permissions: PermissionsConfig
    knowledge: KnowledgeConfig
    # Provider API keys, by environment variable name.
    secrets: dict[str, SecretStr]


def _read_yaml(path: Path) -> Any:
    with path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def load_settings(env_file: Path | None = DEFAULT_ENV_FILE) -> Settings:
    env = EnvSettings(_env_file=env_file)
    config_dir = env.archon_config_dir
    providers = ProvidersConfig.model_validate(_read_yaml(config_dir / "providers.yaml"))
    if env.archon_provider_override == FAKE_PROVIDER:
        providers = providers.with_fake_override()

    from_file = dotenv_values(env_file) if env_file else {}
    secrets: dict[str, SecretStr] = {}
    for entry in providers.providers.values():
        if entry.api_key_env:
            value = os.environ.get(entry.api_key_env) or from_file.get(entry.api_key_env)
            if value:
                secrets[entry.api_key_env] = SecretStr(value)

    return Settings(
        env=env,
        app=AppConfig.model_validate(_read_yaml(config_dir / "app.yaml")),
        providers=providers,
        permissions=PermissionsConfig.model_validate(_read_yaml(config_dir / "permissions.yaml")),
        knowledge=KnowledgeConfig.model_validate(_read_yaml(config_dir / "knowledge.yaml")),
        secrets=secrets,
    )
