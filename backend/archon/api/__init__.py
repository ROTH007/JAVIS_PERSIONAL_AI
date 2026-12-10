"""HTTP API, mounted under /api/v1."""

from urllib.parse import urlsplit

from flask import Blueprint, Flask, Response, jsonify, request
from werkzeug.exceptions import HTTPException

from archon.api import (
    approvals,
    audit,
    chat,
    conversations,
    health,
    knowledge,
    memory,
    providers,
    settings,
    voice,
)
from archon.core.contracts.errors import ConversationNotFound, ProviderError, StorageUnavailable

API_PREFIX = "/api/v1"
ALLOWED_HOSTS = {"127.0.0.1", "localhost", "::1"}


def _error(message: str, status: int) -> tuple[Response, int]:
    return jsonify(error=message), status


def register_api(app: Flask) -> None:
    api = Blueprint("api_v1", __name__, url_prefix=API_PREFIX)
    modules = (
        health,
        chat,
        conversations,
        providers,
        knowledge,
        memory,
        approvals,
        audit,
        settings,
        voice,
    )
    for module in modules:
        api.register_blueprint(module.bp)
    app.register_blueprint(api)

    @app.before_request
    def _guard() -> tuple[Response, int] | None:
        # Authentication stub: single local user. Rejecting foreign Host headers blocks
        # DNS-rebinding attacks from web pages against this unauthenticated local server.
        if urlsplit(f"//{request.host}").hostname not in ALLOWED_HOSTS:
            return _error("forbidden host", 403)
        return None

    @app.errorhandler(HTTPException)
    def _http(exc: HTTPException) -> tuple[Response, int]:
        return _error(exc.description or exc.name, exc.code or 500)

    @app.errorhandler(ConversationNotFound)
    def _no_conversation(_exc: ConversationNotFound) -> tuple[Response, int]:
        return _error("unknown conversation", 404)

    @app.errorhandler(StorageUnavailable)
    def _storage(exc: StorageUnavailable) -> tuple[Response, int]:
        app.logger.error("%s", exc, exc_info=exc)
        return _error(str(exc), 503)

    @app.errorhandler(NotImplementedError)
    def _not_implemented(_exc: NotImplementedError) -> tuple[Response, int]:
        return _error("not implemented yet", 501)

    @app.errorhandler(ProviderError)
    def _provider(exc: ProviderError) -> tuple[Response, int]:
        return _error(f"{type(exc).__name__}: no reply from a model provider", 503)
