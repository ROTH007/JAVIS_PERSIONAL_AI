"""Approvals endpoints. Stubs returning 501 until Phase 4."""

from __future__ import annotations

from archon.api._stubs import stub_blueprint

bp = stub_blueprint(
    "approvals",
    "/approvals",
    "Phase 4",
    [
        ("GET", "/pending"),
        ("POST", "/<action_id>"),
    ],
)
