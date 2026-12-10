"""Knowledge Base configuration (config/knowledge.yaml). Validated at startup by settings."""

from pydantic import BaseModel, ConfigDict, Field, model_validator


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ChunkingConfig(_Strict):
    max_tokens: int = Field(default=500, ge=50)
    overlap_tokens: int = Field(default=60, ge=0)

    @model_validator(mode="after")
    def _overlap_smaller(self) -> "ChunkingConfig":
        if self.overlap_tokens >= self.max_tokens:
            raise ValueError("chunking.overlap_tokens must be smaller than max_tokens")
        return self


class RetrievalConfig(_Strict):
    default_limit: int = Field(default=5, ge=1, le=50)
    rrf_k: int = Field(default=60, ge=1)
    candidates: int = Field(default=20, ge=1, le=200)
    min_similarity: float = Field(default=0.35, ge=-1, le=1)
    conflict_similarity: float = Field(default=0.92, gt=0, le=1)
    context_limit: int = Field(default=4, ge=0, le=20)


class KnowledgeConfig(_Strict):
    categories: list[str] = Field(
        default_factory=lambda: ["User", "Project", "Technical", "System", "Operational"],
        min_length=1,
    )
    trust_status: list[str] = Field(
        default_factory=lambda: [
            "Trusted",
            "User-provided",
            "Pending",
            "Outdated",
            "Rejected",
            "Archived",
        ],
        min_length=1,
    )
    access_level: list[str] = Field(default_factory=lambda: ["Normal", "Restricted"], min_length=1)
    revalidation_days: dict[str, int] = Field(default_factory=dict)
    authoritative_sources: list[str] = Field(default_factory=list)
    chunking: ChunkingConfig = Field(default_factory=ChunkingConfig)
    retrieval: RetrievalConfig = Field(default_factory=RetrievalConfig)
