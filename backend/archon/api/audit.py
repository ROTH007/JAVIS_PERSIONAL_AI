"""Audit endpoints. Stubs returning 501 until Phase 4."""

from __future__ import annotations

from archon.api._stubs import stub_blueprint

bp = stub_blueprint(
    "audit",
    "/audit",
    "Phase 4",
    [
        ("GET", ""),
    ],
)
