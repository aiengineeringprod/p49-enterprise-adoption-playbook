# Evaluation report (scope of this build)

## What was evaluated
- **Scoring correctness:** hand-computed known inputs (`backend/tests/unit/test_scoring.py`), band boundaries, gate
  behaviour, and rounding.
- **Regression lock:** the two shipped illustrative samples must keep their scores, bands, readiness, gate failures
  and gap counts (`backend/tests/regression/test_fixture_regression.py`).
- **Gap and plan rules:** priority, severity, ordering and export (`tests/unit/test_gaps.py`, `test_plan.py`,
  `test_export.py`).
- **Adversarial inputs:** injected instructions in free text, forged tenant headers, cross-tenant probing, Markdown
  and HTML injection in names, path traversal in the source allowlist, oversized and malformed bodies.

## Results
- Backend: 97 tests, all passing (94 without Postgres, 3 Postgres tests run against a native PostgreSQL 17 cluster).
- Frontend: 28 Vitest tests, all passing (run from a colon-free mirror).
- Browser: 4 Playwright end-to-end tests, all passing against the running stack.

## Not measured
- Latency percentiles (p50, p95, p99), throughput and load under a declared workload. The PRD asks for these; they
  were not run, so no figures are reported.
- Cost, outcome or benefit of any adoption. The sample assessments are illustrative and prove nothing about a programme.
- Model behaviour: none is used.
