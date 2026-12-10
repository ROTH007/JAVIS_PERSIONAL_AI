"""Liveness and system status."""

from __future__ import annotations

import platform
import time

from flask import Blueprint, Response, jsonify

from archon import __name__ as pkg
from archon.api.deps import get_providers, get_settings

bp = Blueprint("health", __name__)
_STARTED = time.time()


@bp.get("/health")
def health() -> Response:
    return jsonify(status="ok", service=pkg)


@bp.get("/system/status")
def system_status() -> Response:
    settings = get_settings()
    return jsonify(
        uptime_s=round(time.time() - _STARTED, 1),
        python=platform.python_version(),
        platform=platform.system(),
        env=settings.archon_env,
        provider_override=settings.archon_provider_override or None,
        providers=[h.model_dump() for h in get_providers().health()],
    )
