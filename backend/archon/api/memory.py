"""Memory endpoints. Stubs returning 501 until Phase 3."""

from __future__ import annotations

from archon.api._stubs import stub_blueprint

bp = stub_blueprint(
    "memory",
    "/memory",
    "Phase 3",
    [
        ("GET", ""),
        ("PATCH", ""),
        ("DELETE", ""),
        ("GET", "/<item_id>"),
        ("PATCH", "/<item_id>"),
        ("DELETE", "/<item_id>"),
    ],
)
