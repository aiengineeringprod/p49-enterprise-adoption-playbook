# Architecture

## Components
```
browser ──> nginx (ui, 127.0.0.1:5249) ──/api,/health,/metrics──> FastAPI (api, internal :8000) ──> PostgreSQL 16 (db)
                                                                          └── OpenTelemetry OTLP ──> Jaeger (tracing)
```
- **UI** (React 19, Vite, nginx): questionnaire, animated radar, gap list, plan export, Knowledge Base, quiz.
- **API** (FastAPI, Pydantic v2, SQLAlchemy 2 async + asyncpg): authentication, roles, tenant scope, scoring.
- **Database**: one `assessments` table with a unique `(tenant_id, idempotency_key)` constraint.

## Backend layout
| Module | Responsibility | I/O |
| --- | --- | --- |
| `model.py` | Scale, target level, gate threshold, Question and Domain dataclasses | none |
| `domains/*.py` | One file per assessment domain: questions, weights, owner, playbook action, evidence | none |
| `scoring.py` | Domain score, overall score, bands, gate failures, readiness | none |
| `gaps.py` | Gap generation, priority rules, severity, stable sort | none |
| `plan.py` | Phases, sustain items, Markdown rendering with escaping | none |
| `evaluate.py` | Answer validation, payload hash, pure evaluation | none |
| `service.py` | Idempotent create, deadline, bounded retry, export | repository |
| `repository.py` / `store.py` | Persistence port, in-memory adapter, SQLAlchemy adapter | database |
| `main.py` | Routes, auth, roles, error envelope, OpenAPI, Code Explained allowlist | HTTP |

## Request path (create)
1. Authenticate the key; the tenant comes from the key only. Require the assessor role.
2. Validate answers: every id known, every id answered, every value an integer 0 to 4.
3. If `Idempotency-Key` matches a stored row: same payload returns it (200, replayed); different payload is 409.
4. Score, generate gaps and the plan (pure functions, traced as `assessment.score`).
5. Persist under `WRITE_DEADLINE_SECONDS`. A timeout returns 504 `UNKNOWN_OUTCOME`. Transient database errors are retried
   up to `MAX_RETRIES` with a short backoff, then 503 `DEPENDENCY_UNAVAILABLE`.
6. A unique-key collision from a concurrent identical request returns the stored row, never a second row.

## Data flow for export
The plan is derived from the stored result. Markdown escapes user-supplied name and purpose text. JSON carries the
schema `adoption-plan/1`, the scorecard, the plan and the disclaimer. Both are attachments.

## Deferred (not built here)
- Azure OpenAI, managed identity, Key Vault, private networking: the template in `deploy/azure` is a skeleton.
- Rate limiting, per-key quotas and an audit-event stream beyond logs and metrics.
- Multi-user identity (SSO) and per-assessor authorisation within a tenant. The API has one role per key.
- Retention and deletion jobs. The schema has no deletion endpoint yet.
- Load testing. No throughput or latency figures are claimed.
