"""Shapes for the control and execution path: propose -> check -> execute -> verify."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

RiskTier = Literal[0, 1, 2, 3, 4]


class Tool(BaseModel):
    """A registered tool. Only registered tools can ever run."""

    name: str
    description: str
    risk_tier: RiskTier
    params_schema: dict[str, Any] = Field(default_factory=dict)
    verifier: str | None = None  # name of the verifier that checks this tool's results


class ActionProposal(BaseModel):
    task_id: str
    tool: str
    params: dict[str, Any] = Field(default_factory=dict)
    risk_tier: RiskTier | None = None
    reason: str | None = None


class ExecutionResult(BaseModel):
    action_id: str
    exit_code: int | None = None
    stdout: str = ""
    stderr: str = ""
    duration_ms: int = 0


class VerificationResult(BaseModel):
    execution_id: str
    verdict: Literal["verified", "failed", "unverifiable"]
    evidence: dict[str, Any] = Field(default_factory=dict)
