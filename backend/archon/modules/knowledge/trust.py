"""Trust rules: the initial status for each source, and which status changes are allowed."""

from __future__ import annotations

from archon.core.contracts.knowledge import SourceType, TrustStatus

# Status a record starts with, by where it came from (plan section 6).
INITIAL_STATUS: dict[SourceType, TrustStatus] = {
    "user": "User-provided",  # the user said it; confirm or verify to make it Trusted
    "document": "Pending",  # unless the document's source is authoritative
    "project": "Trusted",  # registered project files, trusted for that project
    "system": "Pending",  # Trusted only with verified evidence
    "conversation": "User-provided",
    "ai": "Pending",  # AI suggestions always need approval
}

# Statuses used by default when answering. Actions (later phases) use Trusted only.
ANSWER_STATUSES: list[TrustStatus] = ["Trusted", "User-provided"]
ACTION_STATUSES: list[TrustStatus] = ["Trusted"]

# action -> (statuses it may start from, status it leads to)
TRANSITIONS: dict[str, tuple[frozenset[TrustStatus], TrustStatus]] = {
    "approve": (frozenset({"Pending", "User-provided", "Outdated"}), "Trusted"),
    "reject": (frozenset({"Pending", "User-provided", "Outdated"}), "Rejected"),
    "archive": (
        frozenset({"Trusted", "User-provided", "Pending", "Outdated", "Rejected"}),
        "Archived",
    ),
    "revalidate": (frozenset({"Trusted", "Outdated"}), "Trusted"),
    "expire": (frozenset({"Trusted", "User-provided"}), "Outdated"),
    "restore": (frozenset({"Archived", "Rejected"}), "Pending"),
}


class InvalidTransition(ValueError):
    pass


def initial_status(
    source_type: SourceType,
    *,
    authoritative: bool = False,
    verified: bool = False,
) -> TrustStatus:
    if source_type == "document" and authoritative:
        return "Trusted"
    if source_type == "system" and verified:
        return "Trusted"
    return INITIAL_STATUS[source_type]


def next_status(action: str, current: TrustStatus) -> TrustStatus:
    if action not in TRANSITIONS:
        raise InvalidTransition(f"unknown action '{action}'")
    allowed, target = TRANSITIONS[action]
    if current not in allowed:
        raise InvalidTransition(f"cannot {action} a record that is {current}")
    return target


def is_authoritative(uri: str | None, prefixes: list[str]) -> bool:
    return bool(uri) and any(uri.startswith(p) for p in prefixes if p)  # type: ignore[union-attr]
