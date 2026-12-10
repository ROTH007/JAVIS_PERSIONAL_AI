"""Accessors for app-wide services. The API never imports adapters or the container module."""

from __future__ import annotations

from typing import Any, cast

from flask import current_app

from archon.core.pipeline import ArchonPipeline
from archon.modules.ai_providers import ProviderManager
from archon.settings import Settings


def _container() -> Any:
    return current_app.extensions["archon"]


def get_settings() -> Settings:
    return cast(Settings, _container().settings)


def get_providers() -> ProviderManager:
    return cast(ProviderManager, _container().providers)


def get_pipeline() -> ArchonPipeline:
    return cast(ArchonPipeline, _container().pipeline)
