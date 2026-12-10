"""Verification of executed actions. Not implemented yet."""

from archon.core.contracts.tools import ExecutionResult, VerificationResult


class Verifier:
    """Confirms an action had the intended effect."""

    def verify(self, result: ExecutionResult) -> VerificationResult:
        raise NotImplementedError
