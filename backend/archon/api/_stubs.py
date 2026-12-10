"""Helper for endpoints whose behaviour arrives in a later phase: they answer 501."""

from __future__ import annotations

from typing import Any

from flask import Blueprint, Response, jsonify


def _endpoint_name(method: str, rule: str) -> str:
    slug = rule.strip("/").replace("/", "_").replace("<", "").replace(">", "")
    return f"{method.lower()}_{slug or 'root'}"


def stub_blueprint(name: str, prefix: str, phase: str, routes: list[tuple[str, str]]) -> Blueprint:
    bp = Blueprint(name, __name__, url_prefix=prefix)

    def not_implemented(**_: Any) -> tuple[Response, int]:
        return jsonify(error="Not Implemented", detail=f"{name} arrives in {phase}"), 501

    for method, rule in routes:
        bp.add_url_rule(
            rule, endpoint=_endpoint_name(method, rule), view_func=not_implemented, methods=[method]
        )
    return bp
