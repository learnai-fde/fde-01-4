"""Tests for release gate evaluation rules and threshold validation."""

import pytest

from fde_01_4.diffing import build_regression_diff
from fde_01_4.gate import evaluate_release_gate
from fde_01_4.schemas import CaseOutcome, EvalSnapshot


def _snapshot(
    version_id: str,
    pass_rate: float,
    cost: float,
    p95: float,
) -> EvalSnapshot:
    return EvalSnapshot(
        prompt_version_id=version_id,
        pass_rate=pass_rate,
        total_cost_usd=cost,
        p95_latency_ms=p95,
        outcomes=[CaseOutcome(case_id="C-1", passed=pass_rate >= 0.5)],
    )


def test_release_gate_approves_within_budgets() -> None:
    diff = build_regression_diff(
        _snapshot("v1", 0.90, 0.10, 200.0),
        _snapshot("v2", 0.95, 0.11, 210.0),
    )
    decision = evaluate_release_gate(
        diff=diff,
        min_pass_rate=0.90,
        max_pass_rate_drop=0.02,
        max_cost_increase_ratio=0.20,
        max_p95_latency_increase_ratio=0.20,
    )
    assert decision.approved is True
    assert decision.reasons == []


def test_release_gate_blocks_on_regression_and_cost_or_latency_breach() -> None:
    diff = build_regression_diff(
        _snapshot("v1", 0.95, 0.10, 200.0),
        _snapshot("v2", 0.85, 0.15, 300.0),
    )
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
        _snapshot("v1", 1.0, 0.0, 0.0),
        _snapshot("v2", 1.0, 0.0, 0.0),
    )
    ok_decision = evaluate_release_gate(zero_base_ok, 0.9, 0.0, 0.1, 0.1)
    assert ok_decision.approved is True

    zero_base_cost_spike = build_regression_diff(
        _snapshot("v1", 1.0, 0.0, 100.0),
        _snapshot("v2", 1.0, 0.01, 100.0),
    )
    blocked = evaluate_release_gate(zero_base_cost_spike, 0.9, 0.0, 0.1, 0.1)
    assert blocked.approved is False

    with pytest.raises(ValueError):
        evaluate_release_gate(zero_base_ok, 1.5, 0.0, 0.1, 0.1)
    with pytest.raises(ValueError):
        evaluate_release_gate(zero_base_ok, 0.9, -0.01, 0.1, 0.1)
