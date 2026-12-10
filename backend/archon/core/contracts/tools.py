"""Models for the propose -> control -> execute -> verify flow."""

from typing import Any

from pydantic import BaseModel, Field


class Tool(BaseModel):
    """Description of an action ARCHON knows how to perform."""

    name: str
    description: str
    risk_tier: int = Field(ge=0, le=4)
    params_schema: dict[str, Any] = Field(default_factory=dict)


class ActionProposal(BaseModel):
    """Something that might be done. It has no effect until control approves it."""

    tool: str
    params: dict[str, Any] = Field(default_factory=dict)
    reason: str | None = None


class ExecutionResult(BaseModel):
    tool: str
    success: bool
    output: str = ""
    error: str | None = None


class VerificationResult(BaseModel):
    verified: bool
    detail: str = ""
