"""Module 01.4: Prompt Versioning, Regression Diffs & Release Gates."""

from fde_01_4.diffing import build_regression_diff
from fde_01_4.gate import evaluate_release_gate
from fde_01_4.schemas import (
    CaseOutcome,
    EvalSnapshot,
    GateDecision,
    PromptVersion,
    RegressionDiff,
)

__all__ = [
    "CaseOutcome",
    "EvalSnapshot",
    "GateDecision",
    "PromptVersion",
    "RegressionDiff",
    "build_regression_diff",
    "evaluate_release_gate",
]
