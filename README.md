# fde-01-4: Prompt Versioning, Regression Diffs & Release Gates

Companion repository for LearnAI.dev: FDE Roadmap, Module 01.4.

## What This Project Demonstrates

- Versioned prompt metadata: Tracks prompt versions, templates, and changelog notes alongside evaluation snapshots.
- Regression diffs: Computes pass-rate, cost, and P95 latency deltas plus newly failed and newly passed case IDs.
- Release gate checks: Evaluates candidate runs against pass-rate floors, regression limits, and cost/latency increase ratios.

## Project Structure

```text
fde-01-4/
├── .github/
│   └── workflows/
│       └── pytest.yml
├── .env.example
├── .gitignore
├── pyproject.toml
├── README.md
├── src/
│   └── fde_01_4/
│       ├── __init__.py
│       ├── diffing.py
│       ├── gate.py
│       └── schemas.py
└── tests/
    ├── test_diffing.py
    └── test_gate.py
