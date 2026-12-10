"""Liveness and status."""

from flask import Blueprint, Response, jsonify

from archon import __version__
from archon.api.deps import services

bp = Blueprint("health", __name__)


@bp.get("/health")
def health() -> Response:
    return jsonify(status="ok")


@bp.get("/system/health")
def system_health() -> Response:
    """Read-only laptop health check. Suggestions are text; nothing is carried out."""
    return jsonify(services().monitor.check().model_dump(mode="json"))


@bp.get("/system/status")
def system_status() -> Response:
    svc = services()
    return jsonify(
        version=__version__,
        environment=svc.settings.env.archon_env,
        provider_override=svc.settings.env.archon_provider_override or None,
        cloud_enabled=svc.settings.providers.cloud_enabled,
        database={"reachable": svc.database_reachable()},
        providers=[h.model_dump() for h in svc.providers.health()],
    )
