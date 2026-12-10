"""HTTP API. All routes are versioned under /api/v1. Binds to 127.0.0.1 by default."""

from __future__ import annotations

from flask import Blueprint, Flask, Response, jsonify
from werkzeug.exceptions import HTTPException

from archon.api import approvals, audit, chat, health, knowledge, memory, providers, settings

API_PREFIX = "/api/v1"


def register_blueprints(app: Flask) -> None:
    api = Blueprint("api_v1", __name__, url_prefix=API_PREFIX)
    for module in (health, chat, providers, knowledge, memory, approvals, audit, settings):
        api.register_blueprint(module.bp)
    app.register_blueprint(api)

    @app.errorhandler(HTTPException)
    def _http_error(exc: HTTPException) -> tuple[Response, int]:
        return jsonify(error=exc.name, detail=exc.description), exc.code or 500
