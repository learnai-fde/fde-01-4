"""Regression diff helpers for comparing baseline and candidate evaluation runs."""

from __future__ import annotations

from fde_01_4.schemas import EvalSnapshot, RegressionDiff


def build_regression_diff(
    baseline: EvalSnapshot,
    candidate: EvalSnapshot,
) -> RegressionDiff:
    """Compare baseline and candidate snapshots on identical golden case IDs."""
    base_map = {item.case_id: item.passed for item in baseline.outcomes}
    cand_map = {item.case_id: item.passed for item in candidate.outcomes}

    if set(base_map.keys()) != set(cand_map.keys()):
        raise ValueError("Baseline and candidate snapshots must have identical case IDs")

    ordered_ids = sorted(base_map.keys())
    newly_failed = [
        cid for cid in ordered_ids if base_map[cid] is True and cand_map[cid] is False
    ]
    newly_passed = [
        cid for cid in ordered_ids if base_map[cid] is False and cand_map[cid] is True
    ]
    unchanged = [
        cid for cid in ordered_ids if base_map[cid] == cand_map[cid]
    ]

    return RegressionDiff(
        baseline_version_id=baseline.prompt_version_id,
        candidate_version_id=candidate.prompt_version_id,
        baseline=baseline,
        candidate=candidate,
        pass_rate_delta=candidate.pass_rate - baseline.pass_rate,
        cost_delta_usd=candidate.total_cost_usd - baseline.total_cost_usd,
        p95_latency_delta_ms=candidate.p95_latency_ms - baseline.p95_latency_ms,
        newly_failed_case_ids=newly_failed,
        newly_passed_case_ids=newly_passed,
        unchanged_case_ids=unchanged,
    )
