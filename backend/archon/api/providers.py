"""Provider status and preferences. Never returns API keys."""

from __future__ import annotations

from flask import Blueprint, Response, abort, jsonify, request
from pydantic import BaseModel, ValidationError

from archon.api.deps import get_providers, get_settings

bp = Blueprint("providers", __name__, url_prefix="/providers")


@bp.get("")
def list_providers() -> Response:
    settings = get_settings()
    cfg = settings.providers
    manager = get_providers()
    health = {h.provider: h.model_dump() for h in manager.health()}
    items = []
    for name, provider in manager.providers.items():
        pcfg = cfg.providers.get(name)
        items.append(
            {
                "name": name,
                "kind": provider.kind,
                "enabled": pcfg.enabled if pcfg else True,
                "models": cfg.models.get(name, {}),
                "health": health.get(name),
            }
        )
    return jsonify(
        cloud_enabled=manager.cloud_enabled,
        default_provider=cfg.default_provider,
        override=settings.archon_provider_override or None,
        providers=items,
        routes={t: [vars(s) for s in steps] for t, steps in manager.routes().items()},
    )


class Preferences(BaseModel):
    cloud_enabled: bool | None = None
    default_provider: str | None = None


@bp.put("/preferences")
def set_preferences() -> Response:
    try:
        prefs = Preferences.model_validate(request.get_json(silent=True) or {})
    except ValidationError as exc:
        abort(400, description=exc.errors(include_url=False, include_context=False))
    cfg = get_settings().providers
    # Phase 1: in-memory only. Phase 3 persists to user_settings.
    if prefs.default_provider is not None:
        if prefs.default_provider not in cfg.providers:
            abort(400, description=f"unknown provider '{prefs.default_provider}'")
        cfg.default_provider = prefs.default_provider
    if prefs.cloud_enabled is not None:
        cfg.cloud_enabled = prefs.cloud_enabled
    return jsonify(get_settings().public_view())


@bp.post("/<name>/test")
def test_provider(name: str) -> Response:
    try:
        status = get_providers().check(name)
    except KeyError:
        abort(404, description=f"unknown provider '{name}'")
    return jsonify(status.model_dump())
