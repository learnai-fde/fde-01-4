"""Tests for regression diffing between baseline and candidate runs."""

import pytest

from fde_01_4.diffing import build_regression_diff
from fde_01_4.schemas import CaseOutcome, EvalSnapshot, PromptVersion


def test_build_regression_diff_tracks_flips_and_deltas() -> None:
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
