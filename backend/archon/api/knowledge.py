"""Knowledge endpoints. Stubs returning 501 until Phase 3."""

from __future__ import annotations

from archon.api._stubs import stub_blueprint

bp = stub_blueprint(
    "knowledge",
    "/knowledge",
    "Phase 3",
    [
        ("GET", ""),
        ("POST", ""),
        ("GET", "/<item_id>"),
        ("PATCH", "/<item_id>"),
        ("POST", "/<item_id>/approve"),
        ("POST", "/<item_id>/reject"),
        ("POST", "/<item_id>/archive"),
        ("POST", "/<item_id>/revalidate"),
        ("GET", "/<item_id>/versions"),
        ("GET", "/<item_id>/verifications"),
        ("POST", "/upload"),
        ("GET", "/review-queue"),
    ],
)
