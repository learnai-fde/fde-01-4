"""Pydantic schemas for versioned prompts, eval snapshots, diffs, and gate decisions."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class PromptVersion(BaseModel):
    """Metadata and template for a versioned prompt."""

    model_config = ConfigDict(extra="forbid", strict=True)

    version_id: str = Field(min_length=1)
    template: str = Field(min_length=1)
    changelog_note: str = Field(min_length=1)


class CaseOutcome(BaseModel):
    """Pass/fail result for one golden case in a run snapshot."""

    model_config = ConfigDict(extra="forbid", strict=True)

    case_id: str = Field(min_length=1)
    passed: bool


class EvalSnapshot(BaseModel):
    """Summary metrics and per-case outcomes for one evaluation run."""

    model_config = ConfigDict(extra="forbid", strict=True)

    prompt_version_id: str = Field(min_length=1)
    pass_rate: float = Field(ge=0.0, le=1.0)
    total_cost_usd: float = Field(ge=0.0)
    p95_latency_ms: float = Field(ge=0.0)
    outcomes: list[CaseOutcome]


class RegressionDiff(BaseModel):
    """Comparison between a baseline evaluation snapshot and a candidate snapshot."""

    model_config = ConfigDict(extra="forbid", strict=True)

    baseline_version_id: str = Field(min_length=1)
    candidate_version_id: str = Field(min_length=1)
    baseline: EvalSnapshot
    candidate: EvalSnapshot
    pass_rate_delta: float
    cost_delta_usd: float
    p95_latency_delta_ms: float
    newly_failed_case_ids: list[str]
    newly_passed_case_ids: list[str]


class GateDecision(BaseModel):
    """Release gate result with approval flag and diagnostic reasons."""

    model_config = ConfigDict(extra="forbid", strict=True)

    approved: bool
    reasons: list[str]
