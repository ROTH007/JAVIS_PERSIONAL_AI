"""Provider listing, preference and health test. Never exposes keys."""

from typing import Any

from flask import Blueprint, Response, abort, jsonify, request

from archon.api.deps import Services, services

bp = Blueprint("providers", __name__, url_prefix="/providers")


def _describe(svc: Services, name: str) -> dict[str, Any]:
    config = svc.settings.providers
    entry = config.providers[name]
    return {
        "name": name,
        "kind": entry.kind,
        "enabled": entry.enabled,
        "models": config.models.get(name, {}),
        "health": svc.providers.check(name).model_dump(),
    }


def _listing() -> Response:
    svc = services()
    config = svc.settings.providers
    return jsonify(
        cloud_enabled=config.cloud_enabled,
        default_provider=svc.preferences.get("default_provider", config.default_provider),
        providers=[_describe(svc, name) for name in config.providers],
    )


@bp.get("")
def list_providers() -> Response:
    return _listing()


@bp.put("/preferences")
def set_preferences() -> Response:
    """Stored in memory only; routing does not use it yet."""
    svc = services()
    body = request.get_json(silent=True)
    name = body.get("default_provider") if isinstance(body, dict) else None
    if not isinstance(name, str) or name not in svc.settings.providers.providers:
        abort(400, "default_provider must name a configured provider")
    svc.preferences["default_provider"] = name
    return _listing()


@bp.post("/<name>/test")
def test_provider(name: str) -> Response:
    svc = services()
    if name not in svc.settings.providers.providers:
        abort(404, "unknown provider")
    return jsonify(svc.providers.check(name).model_dump())
