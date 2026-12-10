"""Saved conversations."""

from flask import Blueprint, Response, abort, jsonify

from archon.api.deps import services

bp = Blueprint("conversations", __name__, url_prefix="/conversations")


@bp.get("")
def recent() -> Response:
    items = services().conversations.recent()
    return jsonify(conversations=[c.model_dump(mode="json") for c in items])


@bp.get("/<conversation_id>")
def show(conversation_id: str) -> Response:
    repository = services().conversations
    if not repository.exists(conversation_id):
        abort(404, "unknown conversation")
    messages = repository.messages(conversation_id)
    return jsonify(id=conversation_id, messages=[m.model_dump() for m in messages])


@bp.delete("/<conversation_id>")
def remove(conversation_id: str) -> tuple[str, int]:
    if not services().conversations.delete(conversation_id):
        abort(404, "unknown conversation")
    return "", 204
