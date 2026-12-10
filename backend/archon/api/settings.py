"""Application settings. Secrets are write-only: they go in and never come back out."""

from flask import Blueprint, Response, abort, jsonify, request

from archon.api.deps import services
from archon.modules.ai_providers.secrets import CLOUD_KEY_ID, CLOUD_KEY_PROVIDER

bp = Blueprint("settings", __name__, url_prefix="/settings")
LANGUAGES = {"en"}


def _view() -> Response:
    svc = services()
    entry = svc.settings.providers.providers.get(CLOUD_KEY_PROVIDER)
    key_env = entry.api_key_env if entry else None
    return jsonify(
        environment=svc.settings.env.archon_env,
        language=svc.preferences.get("language", "en"),
        cloud_enabled=svc.settings.providers.cloud_enabled,
        secrets=[
            {
                "id": CLOUD_KEY_ID,
                "provider": CLOUD_KEY_PROVIDER,
                "is_set": bool(key_env and svc.secrets.has(key_env)),
            }
        ],
    )


@bp.get("")
def get_settings() -> Response:
    return _view()


@bp.put("")
def put_settings() -> Response:
    """Only the UI language is editable here; cloud_enabled lives in providers.yaml."""
    body = request.get_json(silent=True)
    if not isinstance(body, dict) or set(body) != {"language"} or body["language"] not in LANGUAGES:
        abort(400, "only 'language' can be changed (supported: en)")
    services().preferences["language"] = body["language"]
    return _view()


@bp.put(f"/secrets/{CLOUD_KEY_ID}")
def put_cloud_key() -> tuple[str, int]:
    svc = services()
    body = request.get_json(silent=True)
    value = body.get("value") if isinstance(body, dict) else None
    if not isinstance(value, str) or not value.strip():
        abort(400, 'body must be JSON: {"value": "..."}')
    entry = svc.settings.providers.providers.get(CLOUD_KEY_PROVIDER)
    if entry is None or entry.api_key_env is None:
        abort(404, "no cloud provider is configured")
    svc.secrets.set(entry.api_key_env, value.strip())
    return "", 204
