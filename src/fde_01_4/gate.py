"""Release gate evaluation logic for candidate prompt or model rollouts."""

from __future__ import annotations

import math

from fde_01_4.schemas import GateDecision, RegressionDiff


def _relative_increase_ratio(baseline_value: float, candidate_value: float) -> float:
    """Compute relative increase ratio safely when baseline may be zero."""
    if baseline_value == 0.0:
        return 0.0 if candidate_value == 0.0 else math.inf
    return (candidate_value - baseline_value) / baseline_value


def evaluate_release_gate(
    diff: RegressionDiff,
    min_pass_rate: float,
    max_pass_rate_drop: float,
    max_cost_increase_ratio: float,
    max_p95_latency_increase_ratio: float,
) -> GateDecision:
    """Evaluate whether a candidate passes pass-rate, cost, and latency gates."""
    if not math.isfinite(min_pass_rate):
        raise ValueError("min_pass_rate must be finite")
    if min_pass_rate < 0.0 or min_pass_rate > 1.0:
        raise ValueError("min_pass_rate must be within [0.0, 1.0]")
    for name, val in (
        ("max_pass_rate_drop", max_pass_rate_drop),
        ("max_cost_increase_ratio", max_cost_increase_ratio),
        ("max_p95_latency_increase_ratio", max_p95_latency_increase_ratio),
    ):
        if not math.isfinite(val) or val < 0.0:
            raise ValueError(f"{name} must be finite and non-negative")

    reasons: list[str] = []
    candidate = diff.candidate
    baseline = diff.baseline

    if candidate.pass_rate < min_pass_rate:
        reasons.append(
            f"Candidate pass rate {candidate.pass_rate:.4f} is below minimum {min_pass_rate:.4f}"
        )

    pass_rate_drop = max(0.0, baseline.pass_rate - candidate.pass_rate)
    if pass_rate_drop > max_pass_rate_drop:
        reasons.append(
            f"Pass rate drop {pass_rate_drop:.4f} exceeds max allowed {max_pass_rate_drop:.4f}"
        )

    cost_ratio = _relative_increase_ratio(baseline.total_cost_usd, candidate.total_cost_usd)
    if cost_ratio > max_cost_increase_ratio:
        reasons.append(
            f"Cost increase ratio {cost_ratio:.4f} exceeds max allowed {max_cost_increase_ratio:.4f}"
        )

    latency_ratio = _relative_increase_ratio(
        baseline.p95_latency_ms,
        candidate.p95_latency_ms,
    )
    if latency_ratio > max_p95_latency_increase_ratio:
        reasons.append(
            f"P95 latency increase ratio {latency_ratio:.4f} exceeds max allowed {max_p95_latency_increase_ratio:.4f}"
        )

    return GateDecision(approved=(len(reasons) == 0), reasons=reasons)
