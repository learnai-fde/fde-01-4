"""Tests for snapshot validation, diff consistency checks, and regression diffing."""

import math
import pytest
from pydantic import ValidationError

from fde_01_4.diffing import build_regression_diff
from fde_01_4.schemas import CaseOutcome, EvalSnapshot, PromptVersion, RegressionDiff


def test_build_regression_diff_tracks_flips_unchanged_and_deltas() -> None:
    p_base = PromptVersion(
        version_id="triage-v1.0.0",
        template="Classify ticket: {text}",
        changelog_note="Initial baseline prompt",
    )
    p_cand = PromptVersion(
        version_id="triage-v1.1.0",
        template="Classify ticket carefully: {text}",
        changelog_note="Clarified auth vs billing boundary",
    )
    assert p_base.version_id == "triage-v1.0.0"
    assert p_cand.version_id == "triage-v1.1.0"

    base = EvalSnapshot(
        prompt_version_id="triage-v1.0.0",
        pass_rate=0.75,
        total_cost_usd=0.04,
        p95_latency_ms=200.0,
        outcomes=[
            CaseOutcome(case_id="C-1", passed=True),
            CaseOutcome(case_id="C-2", passed=True),
            CaseOutcome(case_id="C-3", passed=False),
            CaseOutcome(case_id="C-4", passed=True),
        ],
    )
    cand = EvalSnapshot(
        prompt_version_id="triage-v1.1.0",
        pass_rate=0.75,
        total_cost_usd=0.045,
        p95_latency_ms=210.0,
        outcomes=[
            CaseOutcome(case_id="C-1", passed=True),
            CaseOutcome(case_id="C-2", passed=False),
            CaseOutcome(case_id="C-3", passed=True),
            CaseOutcome(case_id="C-4", passed=True),
        ],
    )

    diff = build_regression_diff(base, cand)
    assert diff.pass_rate_delta == pytest.approx(0.0)
    assert diff.cost_delta_usd == pytest.approx(0.005)
    assert diff.p95_latency_delta_ms == pytest.approx(10.0)
    assert diff.newly_failed_case_ids == ["C-2"]
    assert diff.newly_passed_case_ids == ["C-3"]
    assert diff.unchanged_case_ids == ["C-1", "C-4"]


def test_regression_diff_rejects_mismatched_version_ids_deltas_or_case_lists() -> None:
    base = EvalSnapshot(
        prompt_version_id="v1",
        pass_rate=0.5,
        total_cost_usd=0.01,
        p95_latency_ms=100.0,
        outcomes=[
            CaseOutcome(case_id="C-1", passed=True),
            CaseOutcome(case_id="C-2", passed=False),
        ],
    )
    cand = EvalSnapshot(
        prompt_version_id="v2",
        pass_rate=0.5,
        total_cost_usd=0.02,
        p95_latency_ms=120.0,
        outcomes=[
            CaseOutcome(case_id="C-1", passed=True),
            CaseOutcome(case_id="C-2", passed=False),
        ],
    )

    with pytest.raises(ValidationError):
        RegressionDiff(
            baseline_version_id="wrong-v1",
            candidate_version_id="v2",
            baseline=base,
            candidate=cand,
            pass_rate_delta=0.0,
            cost_delta_usd=0.01,
            p95_latency_delta_ms=20.0,
            newly_failed_case_ids=[],
            newly_passed_case_ids=[],
            unchanged_case_ids=["C-1", "C-2"],
        )

    with pytest.raises(ValidationError):
        RegressionDiff(
            baseline_version_id="v1",
            candidate_version_id="v2",
            baseline=base,
            candidate=cand,
            pass_rate_delta=0.25,
            cost_delta_usd=0.01,
            p95_latency_delta_ms=20.0,
            newly_failed_case_ids=[],
            newly_passed_case_ids=[],
            unchanged_case_ids=["C-1", "C-2"],
        )

    with pytest.raises(ValidationError):
        RegressionDiff(
            baseline_version_id="v1",
            candidate_version_id="v2",
            baseline=base,
            candidate=cand,
            pass_rate_delta=0.0,
            cost_delta_usd=0.01,
            p95_latency_delta_ms=20.0,
            newly_failed_case_ids=["C-1"],
            newly_passed_case_ids=[],
            unchanged_case_ids=["C-2"],
        )


def test_empty_snapshots_and_mismatched_or_duplicate_case_ids() -> None:
    empty_a = EvalSnapshot(
        prompt_version_id="v1",
        pass_rate=0.0,
        total_cost_usd=0.0,
        p95_latency_ms=0.0,
        outcomes=[],
    )
    empty_b = EvalSnapshot(
        prompt_version_id="v2",
        pass_rate=0.0,
        total_cost_usd=0.0,
        p95_latency_ms=0.0,
        outcomes=[],
    )
    empty_diff = build_regression_diff(empty_a, empty_b)
    assert empty_diff.newly_failed_case_ids == []
    assert empty_diff.newly_passed_case_ids == []
    assert empty_diff.unchanged_case_ids == []

    snap_one = EvalSnapshot(
        prompt_version_id="v1",
        pass_rate=1.0,
        total_cost_usd=0.01,
        p95_latency_ms=100.0,
        outcomes=[CaseOutcome(case_id="C-1", passed=True)],
    )
    snap_other = EvalSnapshot(
        prompt_version_id="v2",
        pass_rate=1.0,
        total_cost_usd=0.01,
        p95_latency_ms=100.0,
        outcomes=[CaseOutcome(case_id="C-2", passed=True)],
    )
    with pytest.raises(ValueError):
        build_regression_diff(snap_one, snap_other)

    with pytest.raises(ValidationError):
        EvalSnapshot(
            prompt_version_id="v1",
            pass_rate=1.0,
            total_cost_usd=0.01,
            p95_latency_ms=100.0,
            outcomes=[
                CaseOutcome(case_id="C-1", passed=True),
                CaseOutcome(case_id="C-1", passed=True),
            ],
        )


def test_snapshot_pass_rate_consistency_and_finite_checks() -> None:
    with pytest.raises(ValidationError):
        EvalSnapshot(
            prompt_version_id="v1",
            pass_rate=0.5,
            total_cost_usd=0.01,
            p95_latency_ms=100.0,
            outcomes=[
                CaseOutcome(case_id="C-1", passed=True),
                CaseOutcome(case_id="C-2", passed=True),
            ],
        )

    for bad_val in (math.nan, math.inf, -math.inf):
        with pytest.raises(ValidationError):
            EvalSnapshot(
                prompt_version_id="v1",
                pass_rate=bad_val,
                total_cost_usd=0.0,
                p95_latency_ms=0.0,
                outcomes=[],
            )
        with pytest.raises(ValidationError):
            EvalSnapshot(
                prompt_version_id="v1",
                pass_rate=0.0,
                total_cost_usd=bad_val,
                p95_latency_ms=0.0,
                outcomes=[],
            )
        with pytest.raises(ValidationError):
            EvalSnapshot(
                prompt_version_id="v1",
                pass_rate=0.0,
                total_cost_usd=0.0,
                p95_latency_ms=bad_val,
                outcomes=[],
            )
