# Data Integrity Rules

## No Hallucinated Facts
- Never fabricate or hallucinate company interview information. All facts must be sourced.

## Provenance Tags
- Every company-specific claim must carry a provenance tag:
  - **`Verified`:** Official company source (Score: 0.98 - 1.00)
  - **`Reported`:** Real candidate account (Score: 0.85)
  - **`Inferred`:** AI-derived pattern across multiple Reported sources (Score: 0.80)
  - **`Unknown`:** No reliable evidence. Never used to assert a fact.

- **UI Requirement:** No component may present an `Inferred` or `Unknown` fact visually as `Verified`.

## Pre-Computation
- Never block the interview UI on slow company research. Research must be pre-computed before the interview starts.
