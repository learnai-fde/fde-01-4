"""Pydantic schemas for versioned prompts, eval snapshots, diffs, and gate decisions."""

from __future__ import annotations

import math

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


def _require_finite(value: float, field_name: str) -> float:
    """Reject NaN and infinite floating-point values."""
    if not math.isfinite(value):
        raise ValueError(f"{field_name} must be finite")
    return value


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

    @field_validator("pass_rate", "total_cost_usd", "p95_latency_ms")
    @classmethod
    def _validate_finite_fields(cls, value: float, info) -> float:
        return _require_finite(value, info.field_name)

    @model_validator(mode="after")
    def _validate_snapshot_consistency(self) -> "EvalSnapshot":
        seen_ids: set[str] = set()
        for item in self.outcomes:
            if item.case_id in seen_ids:
                raise ValueError(f"Duplicate case_id in snapshot: {item.case_id}")
            seen_ids.add(item.case_id)

        if not self.outcomes:
            expected_rate = 0.0
        else:
            passed_count = sum(1 for item in self.outcomes if item.passed)
            expected_rate = passed_count / len(self.outcomes)

        if not math.isclose(self.pass_rate, expected_rate, rel_tol=1e-9, abs_tol=1e-9):
            raise ValueError(
                f"pass_rate ({self.pass_rate}) does not match outcomes ({expected_rate})"
            )
        return self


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
    unchanged_case_ids: list[str]

    @field_validator("pass_rate_delta", "cost_delta_usd", "p95_latency_delta_ms")
    @classmethod
    def _validate_finite_deltas(cls, value: float, info) -> float:
        return _require_finite(value, info.field_name)

    @model_validator(mode="after")
    def _validate_version_ids(self) -> "RegressionDiff":
        if self.baseline_version_id != self.baseline.prompt_version_id:
            raise ValueError(
                "baseline_version_id must match baseline.prompt_version_id"
            )
        if self.candidate_version_id != self.candidate.prompt_version_id:
            raise ValueError(
                "candidate_version_id must match candidate.prompt_version_id"
            )
        return self


class GateDecision(BaseModel):
    """Release gate result with approval flag and diagnostic reasons."""

    model_config = ConfigDict(extra="forbid", strict=True)

    approved: bool
    reasons: list[str]
