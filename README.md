# P49 | Enterprise Adoption Playbook

## Run with Docker Compose (primary path)
```bash
cp .env.example .env                       # then replace every value, e.g. openssl rand -hex 32
docker compose up --build -d
open http://127.0.0.1:5249                 # the UI; press "Connect" with P49_ASSESSOR_KEY from .env
curl -s http://127.0.0.1:5249/health/ready # {"status":"ready"} through nginx to the API
```
Tests in containers: `docker compose --profile test run --rm tests` (backend) and `docker compose --profile test run --rm ui-tests` (frontend).
Jaeger UI for traces: http://127.0.0.1:16749.

> **Status:** Docker Compose was **not run** in the environment that built this project, because the Docker engine did
> not respond. The commands above are written but not executed. The native run below is the verified path. See
> [docs/verification.md](docs/verification.md).

## What it does
Teams answer 17 questions across five domains (governance, security, data, operations, people). The engine:
- scores each domain and the whole programme from 0 to 100, with a maturity band and a readiness state (blocked, conditional or ready);
- lists every answer below the target level as a gap, with a priority, an owner role, a playbook action and the evidence to produce;
- builds a phased adoption plan (days 0-30, 31-60, 61-90) and exports it as Markdown or JSON.

Scoring is deterministic and documented in [ADR 0001](docs/ADR/0001-deterministic-scoring.md). No model is called.
All sample assessments are labelled ILLUSTRATIVE and are not customer data. No outcome claims are made.

## Screenshots
| | |
| --- | --- |
| ![Questionnaire](docs/screenshots/01-assessment-form.png) | ![Maturity radar](docs/screenshots/02-maturity-radar.png) |
| ![Gap list](docs/screenshots/03-gap-list.png) | ![Adoption plan](docs/screenshots/04-adoption-plan.png) |
| ![About](docs/screenshots/05-about-project.png) | ![Code explained](docs/screenshots/06-code-explained.png) |
| ![Tools](docs/screenshots/07-tools-frameworks.png) | ![Glossary](docs/screenshots/08-term-glossary.png) |
| ![API explorer](docs/screenshots/09-api-explorer.png) | ![Check my understanding](docs/screenshots/10-check-my-understanding.png) |

## Native run (verified here)
Needs Python 3.11+, Node 22+ and PostgreSQL 16 (this build used PostgreSQL 17 on 127.0.0.1:55473).
```bash
# database: create role p49 and databases p49, p49_test (password from .env)
cd backend && python -m venv .venv && . .venv/bin/activate && pip install -e '.[test]'
# API on 127.0.0.1:8249, reading .env (export DATABASE_URL and AUTH_KEYS as in compose.yaml)
python -m uvicorn app.main:app --host 127.0.0.1 --port 8249
# UI on 127.0.0.1:5249 (proxies /api to 8249)
cd ../frontend && npm ci && npm run build && node node_modules/vite/bin/vite.js preview --host 127.0.0.1 --port 5249 --strictPort
```

## Tests
```bash
cd backend && TEST_DATABASE_URL=postgresql+asyncpg://p49@127.0.0.1:55473/p49_test python -m pytest -q   # 97 tests
cd frontend && node node_modules/typescript/bin/tsc --noEmit && node node_modules/vitest/vitest.mjs run  # 28 tests
cd frontend && P49_E2E_KEY=<assessor key> node node_modules/@playwright/test/cli.js test                  # 4 browser tests
```
Without `TEST_DATABASE_URL` the three Postgres tests skip. Vitest is run from a path without a colon, because the
workspace path contains one and jsdom suites fail there.

## Architecture and API
- [docs/architecture.md](docs/architecture.md): components, backend layout, request path, deferred work.
- OpenAPI: `GET /openapi.json` (live). Export committed as [api/openapi.json](api/openapi.json). Swagger at `/docs`. The UI's
  **API Explorer** lists every operation.
- Main endpoints: `POST /api/v1/assessments` (assessor, optional `Idempotency-Key`), `GET /api/v1/assessments/{id}`,
  `GET /api/v1/assessments/{id}/plan/export?format=markdown|json`, `GET /api/v1/questionnaire`, `POST /api/v1/assessments/samples`.

## Security and privacy
- Every API call needs `X-API-Key`. Keys map to a tenant and a role (`assessor` writes and reads, `reader` reads and exports).
- The tenant comes only from the key. Request bodies with a tenant field are rejected, and a forged tenant header is ignored.
- Another tenant's assessment returns 404, the same as a missing one.
- Free text (name, purpose) is treated as data: it never changes a score, and exports escape it.
- The purpose field must hold no personal data. Error bodies never echo submitted values.
- Keys live in `.env` (mode 600, never committed). The UI keeps the key in memory only.

## Troubleshooting
- **401 AUTHENTICATION_REQUIRED:** the key is missing, wrong, or shorter than 32 characters.
- **403 ROLE_REQUIRED:** the key has the reader role. Use the assessor key to score.
- **422 ANSWERS_INCOMPLETE / UNKNOWN_QUESTION:** every question id needs one answer from 0 to 4.
- **409 IDEMPOTENCY_CONFLICT:** the key was used with a different payload. Use a new key for a new payload.
- **504 UNKNOWN_OUTCOME:** the write may have committed. Retry with the same `Idempotency-Key`. The response will be the stored result.
- **503 DEPENDENCY_UNAVAILABLE:** the database is down or slow. Check `/health/ready`, then retry with the same key.
- **Compose: `POSTGRES_PASSWORD` or a key is unset:** `.env` is missing values. Compose refuses to start with a clear message.

## Known limitations and deferred controls
- No Azure OpenAI or model calls. Live Azure was not verified; `deploy/azure/main.bicep` is a skeleton and was not validated.
- One role per API key. No SSO, no per-user identity, no per-assessor rights within a tenant.
- No deletion or retention job yet. Rows persist until the database is reset.
- No rate limiting or quotas. The write deadline and retry are bounded, but there is no load test and no latency figures.
- Traces need an OTLP endpoint (`OTEL_EXPORTER_OTLP_ENDPOINT`). Their Jaeger view was not verified in this build.
- The questionnaire is fixed in code (version 2026.1). Changing it means changing the domain files and bumping versions.
- The sample assessments are illustrative. The rubric measures documented evidence, not whether a programme works.

<!-- COMPOSE_CI:START -->
## Portable Compose CI

The [Compose CI workflow](.github/workflows/compose-ci.yml) runs on pull requests,
pushes to `main`/`master`, and manual dispatch. It builds images, executes backend
and frontend tests, starts a fresh fixture stack, and checks readiness, OpenAPI
and Swagger through the UI proxy.
Browser scenarios are not part of this project's baseline CI gate.

Run the same checks from this project directory:

```bash
python3 .github/scripts/compose_ci.py --project-id p49
```

CI generates temporary credentials from `.env.example`; it does not read or
overwrite your `.env`. It removes only its own temporary Compose stack and volumes.
Safe summaries, redacted logs and available browser screenshots are written to
`ci-artifacts/` (git-ignored). No Azure credentials or paid model calls are required.

Workflow presence/configuration validation is not a hosted CI success claim,
live Azure verification or production certification.
<!-- COMPOSE_CI:END -->
