"""Audit trail. Not implemented yet."""

from archon.core.contracts.repositories import AuditEntry, AuditRepository


class AuditService:
    """Appends every decision to the audit trail."""

    def __init__(self, repository: AuditRepository) -> None:
        self._repository = repository

    def record(self, entry: AuditEntry) -> None:
        raise NotImplementedError
