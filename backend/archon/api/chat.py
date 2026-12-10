"""Chat: start a task, stream its answer over Server-Sent Events."""

from __future__ import annotations

import json
from collections.abc import Iterator

from flask import Blueprint, Response, abort, jsonify, request, stream_with_context
from pydantic import BaseModel, Field, ValidationError

from archon.api.deps import get_pipeline
from archon.core.contracts.errors import ProviderError

bp = Blueprint("chat", __name__)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=20_000)
    task_type: str = "chat"
    stream: bool = True


@bp.post("/chat")
def start_chat() -> tuple[Response, int]:
    try:
        body = ChatRequest.model_validate(request.get_json(silent=True) or {})
    except ValidationError as exc:
        abort(400, description=exc.errors(include_url=False, include_context=False))
    pipeline = get_pipeline()
    try:
        run = pipeline.start(body.message, task_type=body.task_type)
    except KeyError as exc:
        abort(400, description=f"unknown task_type: {exc}")
    if body.stream:
        return jsonify(task_id=run.task_id, stream_url=f"/api/v1/chat/{run.task_id}/stream"), 202
    try:
        result = pipeline.complete(run)
    except ProviderError as exc:
        abort(503, description=str(exc))
    return jsonify(task_id=run.task_id, reply=result.model_dump(), trace=run.trace), 200


def _sse(event: str, data: object) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


@bp.get("/chat/<task_id>/stream")
def stream_chat(task_id: str) -> Response:
    pipeline = get_pipeline()
    run = pipeline.get(task_id)
    if run is None:
        abort(404, description="unknown task")

    def events() -> Iterator[str]:
        yield _sse("step", {"steps": list(run.trace)})
        try:
            for token in pipeline.stream(run):
                yield _sse("token", {"text": token})
        except ProviderError as exc:
            yield _sse("error", {"detail": str(exc)})
            return
        yield _sse("step", {"steps": list(run.trace)})
        yield _sse("done", {"task_id": run.task_id})

    return Response(
        stream_with_context(events()),
        mimetype="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@bp.post("/chat/<task_id>/second-opinion")
def second_opinion(task_id: str) -> tuple[Response, int]:
    return jsonify(error="Not Implemented", detail="second opinion arrives in Phase 2"), 501
