"""Tests for release gate evaluation rules, boundaries, and threshold validation."""

import pytest

from fde_01_4.diffing import build_regression_diff
from fde_01_4.gate import evaluate_release_gate
from fde_01_4.schemas import CaseOutcome, EvalSnapshot


def _snapshot(
    version_id: str,
    outcomes: list[CaseOutcome],
    cost: float,
    p95: float,
) -> EvalSnapshot:
    pass_rate = (
        sum(1 for item in outcomes if item.passed) / len(outcomes) if outcomes else 0.0
    )
    return EvalSnapshot(
        prompt_version_id=version_id,
        pass_rate=pass_rate,
        total_cost_usd=cost,
        p95_latency_ms=p95,
        outcomes=outcomes,
    )


def test_release_gate_approves_within_and_at_exact_boundaries() -> None:
    base = _snapshot(
        "v1",
        [CaseOutcome(case_id="C-1", passed=True), CaseOutcome(case_id="C-2", passed=False)],
        cost=0.10,
        p95=200.0,
    )
    cand_exact = _snapshot(
        "v2",
        [CaseOutcome(case_id="C-1", passed=True), CaseOutcome(case_id="C-2", passed=False)],
        cost=0.12,
        p95=240.0,
    )
    diff = build_regression_diff(base, cand_exact)
    decision = evaluate_release_gate(
        diff=diff,
        min_pass_rate=0.50,
        max_pass_rate_drop=0.0,
        max_cost_increase_ratio=0.20,
        max_p95_latency_increase_ratio=0.20,
    )
    assert decision.approved is True
    assert decision.reasons == []


def test_release_gate_blocks_on_regression_and_cost_or_latency_breach() -> None:
    base = _snapshot(
        "v1",
        [
            CaseOutcome(case_id="C-1", passed=True),
            CaseOutcome(case_id="C-2", passed=True),
            CaseOutcome(case_id="C-3", passed=True),
            CaseOutcome(case_id="C-4", passed=True),
        ],
        cost=0.10,
        p95=200.0,
    )
    cand = _snapshot(
        "v2",
        [
            CaseOutcome(case_id="C-1", passed=True),
            CaseOutcome(case_id="C-2", passed=False),
            CaseOutcome(case_id="C-3", passed=False),
            CaseOutcome(case_id="C-4", passed=True),
        ],
        cost=0.15,
        p95=300.0,
    )
    diff = build_regression_diff(base, cand)
    assert diff.newly_failed_case_ids == ["C-2", "C-3"]

    decision = evaluate_release_gate(
        diff=diff,
        min_pass_rate=0.90,
        max_pass_rate_drop=0.02,
        max_cost_increase_ratio=0.20,
        max_p95_latency_increase_ratio=0.20,
    )
    assert decision.approved is False
    assert len(decision.reasons) == 4


def test_release_gate_zero_baseline_and_invalid_thresholds() -> None:
    zero_base_ok = build_regression_diff(
        _snapshot("v1", [], 0.0, 0.0),
        _snapshot("v2", [], 0.0, 0.0),
    )
    ok_decision = evaluate_release_gate(zero_base_ok, 0.0, 0.0, 0.1, 0.1)
    assert ok_decision.approved is True

    zero_base_cost_spike = build_regression_diff(
        _snapshot("v1", [CaseOutcome(case_id="C-1", passed=True)], 0.0, 100.0),
        _snapshot("v2", [CaseOutcome(case_id="C-1", passed=True)], 0.01, 100.0),
    )
    blocked = evaluate_release_gate(zero_base_cost_spike, 0.9, 0.0, 0.1, 0.1)
    assert blocked.approved is False

    with pytest.raises(ValueError):
        evaluate_release_gate(zero_base_ok, 1.5, 0.0, 0.1, 0.1)
    with pytest.raises(ValueError):
        evaluate_release_gate(zero_base_ok, 0.5, -0.01, 0.1, 0.1)
