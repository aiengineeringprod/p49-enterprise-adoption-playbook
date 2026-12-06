# Verification

## Current fixture/container release (2026-12-06)

The [source-matched release report](../../../quality/ci-checks/p49-browser-release/results.json)
records **97 backend, 29 frontend and 5 browser tests passing, with zero skips**.
Runtime/test image builds, fresh PostgreSQL/pgvector readiness, UI-proxied OpenAPI
(10 paths), Swagger and owned cleanup passed. The 10 README-linked screenshots
were refreshed and byte-compared with the release captures.

Run from this project directory after installing frontend dependencies and Chromium:

```bash
python3 .github/scripts/compose_ci.py --project-id p49 --browser
```

CI requires a learning-tenant assessor and generates random temporary credentials
from `.env.example`, without reading `.env`. Missing credentials fail rather than
skip. Browser checks load labelled illustrative samples, complete all 17
questionnaire answers at level four, require a 100-point ready score with five
domains and no gaps, and export JSON whose plan matches the scored assessment.
They also grade a quiz of at least seven questions, check API Explorer, and
require mobile questionnaire controls to stay within a one-pixel overflow allowance.
The screenshot helper is a mandatory hook, including live scoring source,
Knowledge Base sections and graded quiz content.

Named Knowledge Base icons fix the six-menu/five-icon initial-render crash, with
a component regression. The mobile test exposed 81 pixels of overflow from
invisible absolute radio inputs inheriting the global 100% input width. Explicit
one-pixel hidden-input dimensions fix the cause without clipping the questionnaire
or weakening the assertion. Browser actions click visible labels and confirm the
native radio selection; connection readiness uses the main heading, not the
sidebar session text hidden on mobile. Earlier build/test assertion failures and
the failing mobile measurements remain archived alongside the final report.
Exact namespace checks confirm no owned containers or volumes remain.

All 97 backend tests, including the PostgreSQL cases, ran in the container.
Jaeger starts in the fixture stack, but end-to-end trace delivery was not
independently asserted. This is a source-fingerprinted working-tree fixture
release, **not** clean-checkout reproduction, hosted Actions, live Azure, SSO,
enterprise adoption outcomes or independent acceptance. Existing databases and
volumes were not migrated; production retention, identity and workload limits
remain open.

## Historical native report

Everything below describes the earlier native verification. Its Docker-unavailable
statements and smaller browser/frontend counts are historical.

Status as of this build. Each row says how it was checked and what was not.

## Environment and runs
| Check | Result |
| --- | --- |
| Docker engine (`timeout 15 docker info`) | Did not respond (error, one check). Per the brief it was not restarted. **`docker compose config` and `docker compose up --build -d` were NOT run.** |
| Native PostgreSQL 17 on 127.0.0.1:55473 | Used for the API and the Postgres tests. Started for this session and stopped before the final reply. |
| API native on 127.0.0.1:8249 (uvicorn, one worker) | Ran; `/health/live`, `/health/ready`, `/metrics`, `/openapi.json` checked. |
| UI native on 127.0.0.1:5249 (`vite preview`, proxies /api to 8249) | Ran; Playwright used it. |
| Azure | **Not reachable. Live Azure was not verified.** Fixture mode only: no model or Azure calls exist in this project. |
| Vitest location | Run from a colon-free mirror in the scratch folder, because the workspace path contains a colon. |

## Test totals
| Suite | Count | Result |
| --- | --- | --- |
| Backend pytest (unit, integration, adversarial, regression) | 97 (94 without Postgres + 3 Postgres) | 97 passed |
| Frontend Vitest (logic, quiz, components) | 28 | 28 passed |
| Frontend `tsc --noEmit` | - | passed |
| Frontend `npm run build` | - | passed |
| Playwright end-to-end (`frontend/e2e/project.spec.ts`) | 4 | 4 passed |
| Playwright screenshots | 10 | captured |

## PRD acceptance criteria (section 12)
| Criterion | Evidence | Status |
| --- | --- | --- |
| Setup and execution work from a clean checkout using documented commands | README commands; native path run here. Compose path not executed. | **Partly verified.** Compose not run. |
| API contracts and configuration are versioned | `test_session_reports_identity_and_versions`, `test_questionnaire_lists_five_domains_and_17_questions`, `test_shipped_samples_match_locked_results`; `api/openapi.json` exported; `questionnaire_version` and `scoring_version` in responses | Verified |
| At least 10 positive, negative and boundary test cases | 97 backend tests, including boundary levels (`test_answer_levels_must_be_strict_integers_in_range`), band edges (`test_band_thresholds`), length limits (`test_length_bounds_are_enforced`) | Verified |
| Authorization and tenant isolation tests pass | `test_reader_cannot_create`, `test_reader_reads_own_assessment_and_other_tenant_gets_404`, `test_list_is_tenant_scoped`, `test_forged_tenant_header_is_ignored`, `test_cross_tenant_probing_returns_identical_not_found`, `test_round_trip_and_tenant_scope` (`tests/integration/test_sql_repo.py`) | Verified |
| Timeout, retry and unknown-outcome behaviour demonstrated | `test_unknown_outcome_then_retry_with_same_key_is_safe` (504 then 200 replayed, one row), `test_transient_database_errors_are_retried_a_bounded_number_of_times`, `test_persistent_database_errors_return_503_after_bounded_retries` | Verified (in-memory and fault-injected repositories) |
| Traces and operational metrics are queryable | `/metrics` exposes `p49_assessments`, `p49_gaps`, `p49_score_seconds` (`test_health_and_metrics_are_public_and_ready`). Spans are created for scoring and persistence. | **Metrics verified. Traces not verified** against Jaeger (Compose not run; the native run had no OTLP endpoint). |
| README includes architecture, local run, test, security and troubleshooting | `README.md`, `docs/architecture.md` | Verified by review |
| Known limitations and deferred production controls documented | `README.md` "Known limitations", `docs/architecture.md` "Deferred", `deploy/azure/README.md` | Verified by review |

## Functional requirements (PRD section 5)
| Requirement | Evidence |
| --- | --- |
| 1. Validated request with tenant, caller, purpose, correlation | `AssessmentIn` strict schema; `X-Request-ID` middleware; `test_valid_payload_is_accepted`, `test_tenant_identity_in_body_is_rejected` |
| 2. Versioned contracts | `test_session_reports_identity_and_versions` |
| 3. Validate all model or external proposals before use | No model output exists. Answers are validated by `test_incomplete_unknown_and_out_of_range_answers_are_422` and `validate_answers`. |
| 4. Deadlines, budgets, retry limits, cancellation | `test_unknown_outcome_then_retry_with_same_key_is_safe`, `test_persistent_database_errors_return_503_after_bounded_retries` |
| 5. Persist state for idempotency, recovery and audit | `test_same_key_and_payload_replays_with_200_and_same_id`, `test_same_key_different_payload_is_409`, `test_unique_tenant_and_key_rejects_second_row` (Postgres) |
| 6. Structured result with status, evidence references and error codes | `test_assessor_creates_scored_assessment_with_gaps_and_plan`; every gap lists its evidence |
| 7. Health, readiness and metrics | `test_health_and_metrics_are_public_and_ready` |
| 8. Deterministic fixtures and replayable scenarios | `fixtures/sample_assessments.json`, `POST /api/v1/assessments/samples` replays, regression test |

## Scoring and gaps (PRD section 9 and the playbook brief)
- Known inputs give known scores: `tests/unit/test_scoring.py` (all-0, all-2, all-3, all-4, the governance example 80.0,
  the overall example 76.0, rounding 3.6, band edges). The expected values were worked out by hand.
- Gap generation: `tests/unit/test_gaps.py` (priority rules, severity, ordering, determinism).
- Plan export: `tests/unit/test_export.py`, `tests/integration/test_api.py::test_markdown_export_is_attachment`,
  `test_json_export_parses_and_matches_assessment`.

## Adversarial tests (PRD section 11)
`tests/adversarial/test_adversarial.py`: prompt injection in free text, forged headers, cross-tenant probing,
oversized and short fields, list-shaped answers, no echo of submitted values in errors, path traversal in the
allowlist, unauthenticated access, malformed Idempotency-Key, Markdown and HTML injection in exports.

## Not verified (explicit list)
- Docker Compose: `docker compose config`, `docker compose up --build -d`, `/health/ready` through the container, and the `test` profile.
- Jaeger traces: spans are emitted only when `OTEL_EXPORTER_OTLP_ENDPOINT` is set, and that was not verified end to end.
- Live Azure, Azure OpenAI, managed identity, Key Vault, and `deploy/azure/main.bicep` (`az bicep build` not run).
- Latency percentiles, throughput and load tests (no figures are reported).
- Cross-browser behaviour: Playwright ran with Chromium only.
- Accessibility audit beyond the labels and roles in the components.
