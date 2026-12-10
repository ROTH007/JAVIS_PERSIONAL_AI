"""Knowledge Base endpoints (plan section 9)."""

from __future__ import annotations

import hashlib
from typing import Any, NoReturn

from flask import Blueprint, Response, abort, jsonify, request
from pydantic import BaseModel, Field, ValidationError

from archon.api.deps import services
from archon.core.contracts.errors import ProviderError
from archon.core.contracts.knowledge import (
    AccessLevel,
    Category,
    KnowledgeFilters,
    KnowledgeItem,
)
from archon.modules.knowledge import KnowledgeError, NewKnowledge

bp = Blueprint("knowledge", __name__, url_prefix="/knowledge")

UPLOAD_TYPES = {".txt", ".md", ".markdown", ".rst", ".csv", ".json", ".yaml", ".yml", ".py"}
MAX_UPLOAD_BYTES = 2 * 1024 * 1024


def _fail(exc: Exception) -> NoReturn:
    if isinstance(exc, ValidationError):
        abort(400, description=exc.errors(include_url=False, include_context=False))
    if isinstance(exc, KnowledgeError):
        abort(exc.status, description=str(exc))
    if isinstance(exc, ProviderError):
        abort(503, description=f"embedding model unavailable: {exc}")
    raise exc


def _item_json(item: KnowledgeItem) -> dict[str, Any]:
    return item.model_dump(mode="json")


def _csv(name: str) -> list[str] | None:
    raw = request.args.get(name)
    return [v.strip() for v in raw.split(",") if v.strip()] if raw else None


def _filters() -> KnowledgeFilters:
    try:
        return KnowledgeFilters.model_validate(
            {
                "trust": _csv("trust"),
                "categories": _csv("category"),
                "source_types": _csv("source"),
                "project_id": request.args.get("project"),
                "include_restricted": request.args.get("include_restricted") == "true",
            }
        )
    except ValidationError as exc:
        _fail(exc)


@bp.get("")
def list_or_search() -> Response:
    """?q= runs hybrid search over chunks; without q, lists records (all trust levels)."""
    service = services().knowledge
    filters = _filters()
    query = request.args.get("q", "").strip()
    limit = min(int(request.args.get("limit", 50)), 200)
    try:
        if query and request.args.get("mode", "search") == "search":
            hits = service.search(query, filters, limit=min(limit, 50))
            return jsonify(mode="search", results=[h.model_dump(mode="json") for h in hits])
        offset = int(request.args.get("offset", 0))
        items = service.list_items(filters, text=query or None, limit=limit, offset=offset)
    except (KnowledgeError, ProviderError) as exc:
        _fail(exc)
    return jsonify(mode="list", items=[_item_json(i) for i in items])


@bp.post("")
def add() -> tuple[Response, int]:
    try:
        data = NewKnowledge.model_validate(request.get_json(silent=True) or {})
        item = services().knowledge.add(data, actor="user")
    except (ValidationError, KnowledgeError, ProviderError) as exc:
        _fail(exc)
    return jsonify(_item_json(item)), 201


@bp.get("/review-queue")
def review_queue() -> Response:
    return jsonify(items=[_item_json(i) for i in services().knowledge.review_queue()])


@bp.post("/expire-due")
def expire_due() -> Response:
    """Mark records past their revalidation date as Outdated (later: run on a schedule)."""
    return jsonify(expired=[_item_json(i) for i in services().knowledge.expire_due()])


@bp.post("/upload")
def upload() -> tuple[Response, int]:
    """Upload text documents. They start as Pending unless their source is authoritative."""
    files = request.files.getlist("file")
    if not files:
        abort(400, description="attach one or more files as 'file'")
    category = request.form.get("category", "Technical")
    access = request.form.get("access_level", "Normal")
    created = []
    for f in files:
        name = f.filename or "upload.txt"
        suffix = "." + name.rsplit(".", 1)[-1].lower() if "." in name else ""
        if suffix not in UPLOAD_TYPES:
            abort(
                415,
                description=f"{name}: only text files for now ({', '.join(sorted(UPLOAD_TYPES))})",
            )
        raw = f.read(MAX_UPLOAD_BYTES + 1)
        if len(raw) > MAX_UPLOAD_BYTES:
            abort(413, description=f"{name}: larger than 2 MB")
        try:
            content = raw.decode("utf-8")
            data = NewKnowledge(
                title=name,
                content=content,
                category=category,
                access_level=access,
                source_type="document",
                source_uri=request.form.get("source_uri") or f"upload://{name}",
                file_hash=hashlib.sha256(raw).hexdigest(),
            )
            created.append(services().knowledge.add(data, actor="user"))
        except UnicodeDecodeError:
            abort(400, description=f"{name}: not UTF-8 text")
        except (ValidationError, KnowledgeError, ProviderError) as exc:
            _fail(exc)
    return jsonify(items=[_item_json(i) for i in created]), 201


@bp.get("/<item_id>")
def detail(item_id: str) -> Response:
    try:
        d = services().knowledge.detail(item_id)
    except KnowledgeError as exc:
        _fail(exc)
    item = d["item"]
    source = d["source"]
    assert isinstance(item, KnowledgeItem)
    return jsonify(
        item=_item_json(item),
        content=d["content"],
        source=source.model_dump(mode="json") if isinstance(source, BaseModel) else None,
    )


class KnowledgeEdit(BaseModel):
    content: str | None = Field(default=None, min_length=1)
    title: str | None = Field(default=None, min_length=1, max_length=300)
    category: Category | None = None
    access_level: AccessLevel | None = None
    reason: str | None = None


@bp.patch("/<item_id>")
def edit(item_id: str) -> Response:
    try:
        body = KnowledgeEdit.model_validate(request.get_json(silent=True) or {})
        item = services().knowledge.edit(item_id, actor="user", **body.model_dump())
    except (ValidationError, KnowledgeError, ProviderError) as exc:
        _fail(exc)
    return jsonify(_item_json(item))


def _transition(item_id: str, action: str) -> Response:
    note = (request.get_json(silent=True) or {}).get("note")
    try:
        item = services().knowledge.transition(item_id, action, actor="user", note=note)
    except KnowledgeError as exc:
        _fail(exc)
    return jsonify(_item_json(item))


@bp.post("/<item_id>/approve")
def approve(item_id: str) -> Response:
    return _transition(item_id, "approve")


@bp.post("/<item_id>/reject")
def reject(item_id: str) -> Response:
    return _transition(item_id, "reject")


@bp.post("/<item_id>/archive")
def archive(item_id: str) -> Response:
    return _transition(item_id, "archive")


@bp.post("/<item_id>/revalidate")
def revalidate(item_id: str) -> Response:
    return _transition(item_id, "revalidate")


@bp.post("/<item_id>/restore")
def restore(item_id: str) -> Response:
    return _transition(item_id, "restore")


@bp.get("/<item_id>/versions")
def versions(item_id: str) -> Response:
    try:
        rows = services().knowledge.versions(item_id)
    except KnowledgeError as exc:
        _fail(exc)
    return jsonify(versions=[v.model_dump(mode="json") for v in rows])


@bp.get("/<item_id>/verifications")
def verifications(item_id: str) -> Response:
    try:
        rows = services().knowledge.verifications(item_id)
    except KnowledgeError as exc:
        _fail(exc)
    return jsonify(verifications=[v.model_dump(mode="json") for v in rows])
