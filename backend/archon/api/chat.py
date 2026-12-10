"""Chat. POST creates a task; the stream endpoint streams its reply."""

import json
import logging
from collections.abc import Iterator

from flask import Blueprint, Response, abort, jsonify, request
from pydantic import BaseModel, Field, ValidationError

from archon.api.deps import services
from archon.core.contracts.errors import ProviderError, StorageUnavailable
from archon.core.contracts.knowledge import KnowledgeHit

bp = Blueprint("chat", __name__, url_prefix="/chat")
log = logging.getLogger(__name__)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=20_000)
    stream: bool = False
    conversation_id: str | None = Field(default=None, max_length=32)


@bp.post("")
def create() -> Response:
    """With "stream": true, only register the task; the stream endpoint generates it."""
    try:
        body = ChatRequest.model_validate(request.get_json(silent=True))
    except ValidationError:
        abort(400, 'body must be JSON: {"message": "..."}')
    pipeline = services().pipeline
    if body.stream:
        started = pipeline.start(body.message, body.conversation_id)
        return jsonify(task_id=started.task_id, conversation_id=started.conversation_id)
    ctx = pipeline.run(body.message, body.conversation_id)
    assert ctx.result is not None
    return jsonify(
        task_id=ctx.task_id,
        conversation_id=ctx.conversation_id,
        reply=ctx.result.text,
        provider=ctx.result.provider,
        model=ctx.result.model,
        proposals=[p.model_dump() for p in ctx.proposals],
        sources=_sources(ctx.sources),
    )


def _sources(hits: list[KnowledgeHit]) -> list[dict[str, str]]:
    """Knowledge records the reply was given (titles only, never Restricted ones)."""
    seen: dict[str, dict[str, str]] = {}
    for h in hits:
        seen.setdefault(
            h.item_id, {"item_id": h.item_id, "title": h.title, "trust_status": h.trust_status}
        )
    return list(seen.values())


def _event(data: dict[str, object], name: str | None = None) -> str:
    prefix = f"event: {name}\n" if name else ""
    return f"{prefix}data: {json.dumps(data)}\n\n"


@bp.get("/<task_id>/stream")
def stream(task_id: str) -> Response:
    """Server-sent events: token messages, then `done`, or `failed` with an error."""
    pipeline = services().pipeline
    ctx = pipeline.get(task_id)
    if ctx is None:
        abort(404, "unknown task")
    if pipeline.claim(ctx):
        tokens: Iterator[str] = pipeline.stream(ctx)
    elif ctx.result is not None:
        # Already generated: replay it word by word.
        tokens = (w if i == 0 else f" {w}" for i, w in enumerate(ctx.result.text.split(" ")))
    else:
        abort(409, "this task is already being generated or has failed")

    def events() -> Iterator[str]:
        try:
            for token in tokens:
                yield _event({"token": token})
        except StorageUnavailable as exc:
            log.error("task %s: %s", task_id, exc, exc_info=True)
            yield _event({"error": str(exc)}, "failed")
        except ProviderError as exc:
            log.warning("stream for task %s failed: %s", task_id, exc)
            yield _event({"error": f"{type(exc).__name__}: {exc}"}, "failed")
        except NotImplementedError:
            yield _event({"error": "not implemented yet"}, "failed")
        else:
            if ctx.sources:
                yield _event({"sources": _sources(ctx.sources)}, "sources")
            yield _event({}, "done")

    return Response(events(), mimetype="text/event-stream", headers={"Cache-Control": "no-cache"})
