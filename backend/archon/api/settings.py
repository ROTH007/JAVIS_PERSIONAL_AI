"""Settings endpoints. The Claude key is write-only: it can be set, never read back."""

from __future__ import annotations

from flask import Blueprint, Response, abort, jsonify, request
from pydantic import BaseModel, Field, SecretStr, ValidationError

from archon.api.deps import get_settings

bp = Blueprint("settings", __name__, url_prefix="/settings")


@bp.get("")
def read_settings() -> Response:
    return jsonify(get_settings().public_view())


class SettingsUpdate(BaseModel):
    cloud_enabled: bool | None = None


@bp.put("")
def update_settings() -> Response:
    try:
        update = SettingsUpdate.model_validate(request.get_json(silent=True) or {})
    except ValidationError as exc:
        abort(400, description=exc.errors(include_url=False, include_context=False))
    settings = get_settings()
    if update.cloud_enabled is not None:
        settings.providers.cloud_enabled = update.cloud_enabled
    return jsonify(settings.public_view())


class ClaudeKey(BaseModel):
    api_key: SecretStr = Field(min_length=1)


@bp.put("/secrets/claude-key")
def set_claude_key() -> tuple[str, int]:
    try:
        body = ClaudeKey.model_validate(request.get_json(silent=True) or {})
    except ValidationError:
        abort(400, description="api_key is required")
    # Phase 1: held in memory only. Later: encrypted at rest via the OS keyring.
    get_settings().anthropic_api_key = body.api_key
    return "", 204
