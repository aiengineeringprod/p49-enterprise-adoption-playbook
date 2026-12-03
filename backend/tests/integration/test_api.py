"""API contract tests against the real FastAPI app with the in-memory repository."""

import asyncio
import json

import pytest
from sqlalchemy.exc import OperationalError

from app.main import create_app
from app.repository import MemoryRepository
from tests.conftest import ASSESSOR_KEY, OTHER_ASSESSOR_KEY, READER_KEY, auth, full_answers, make_settings

PAYLOAD = {"name": "Pilot review", "purpose": "Readiness check", "answers": full_answers(2)}


async def create(client, key=ASSESSOR_KEY, body=PAYLOAD, idem="k-1"):
    headers = auth(key, **({"Idempotency-Key": idem} if idem else {}))
    return await client.post("/api/v1/assessments", json=body, headers=headers)


async def test_missing_or_wrong_key_is_401(client):
    assert (await client.get("/api/v1/session")).status_code == 401
    response = await client.get("/api/v1/session", headers={"X-API-Key": "wrong-key-that-is-long-enough-000000"})
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTHENTICATION_REQUIRED"


async def test_session_reports_identity_and_versions(client):
    body = (await client.get("/api/v1/session", headers=auth(READER_KEY))).json()
    assert body["tenant_id"] == "learning-lab"
    assert body["role"] == "reader"
    assert body["questionnaire_version"] == "2026.1"


async def test_reader_cannot_create(client):
    response = await create(client, key=READER_KEY)
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "ROLE_REQUIRED"


async def test_assessor_creates_scored_assessment_with_gaps_and_plan(client):
    response = await create(client)
    assert response.status_code == 201
    body = response.json()
    assert body["outcome"] == "created"
    assert body["scorecard"]["overall_score"] == 50.0
    assert body["scorecard"]["band"] == "Developing"
    assert len(body["gaps"]) == 17
    assert len(body["plan"]) == 17
    assert body["tenant_id"] == "learning-lab"


async def test_same_key_and_payload_replays_with_200_and_same_id(client):
    first = (await create(client)).json()
    response = await create(client)
    assert response.status_code == 200
    assert response.json()["outcome"] == "replayed"
    assert response.json()["id"] == first["id"]


async def test_same_key_different_payload_is_409(client):
    await create(client)
    changed = PAYLOAD | {"purpose": "Different purpose"}
    response = await create(client, body=changed)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"


async def test_incomplete_unknown_and_out_of_range_answers_are_422(client):
    incomplete = {**PAYLOAD, "answers": {k: v for k, v in full_answers(2).items() if k != "ppl-3"}}
    response = await create(client, body=incomplete, idem=None)
    assert response.status_code == 422 and response.json()["error"]["code"] == "ANSWERS_INCOMPLETE"

    unknown = {**PAYLOAD, "answers": full_answers(2) | {"nope-9": 1}}
    response = await create(client, body=unknown, idem=None)
    assert response.json()["error"]["code"] == "UNKNOWN_QUESTION"

    out_of_range = {**PAYLOAD, "answers": full_answers(2) | {"gov-1": 5}}
    response = await create(client, body=out_of_range, idem=None)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_FAILED"


async def test_tenant_in_body_is_rejected(client):
    response = await create(client, body=PAYLOAD | {"tenant_id": "other-tenant"}, idem=None)
    assert response.status_code == 422


async def test_reader_reads_own_assessment_and_other_tenant_gets_404(client):
    created = (await create(client)).json()
    own = await client.get(f"/api/v1/assessments/{created['id']}", headers=auth(READER_KEY))
    assert own.status_code == 200
    other = await client.get(f"/api/v1/assessments/{created['id']}", headers=auth(OTHER_ASSESSOR_KEY))
    assert other.status_code == 404
    assert other.json()["error"]["code"] == "NOT_FOUND"
    missing = await client.get("/api/v1/assessments/00000000-0000-0000-0000-000000000000", headers=auth(READER_KEY))
    assert missing.json()["error"]["code"] == "NOT_FOUND"


async def test_list_is_tenant_scoped(client):
    await create(client, idem="a")
    mine = (await client.get("/api/v1/assessments", headers=auth(READER_KEY))).json()
    theirs = (await client.get("/api/v1/assessments", headers=auth(OTHER_ASSESSOR_KEY))).json()
    assert len(mine) == 1 and mine[0]["overall_score"] == 50.0
    assert theirs == []


async def test_markdown_export_is_attachment(client):
    created = (await create(client)).json()
    response = await client.get(f"/api/v1/assessments/{created['id']}/plan/export?format=markdown",
                                headers=auth(READER_KEY))
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/markdown")
    assert response.headers["content-disposition"].startswith("attachment; filename=")
    assert "# Adoption plan:" in response.text


async def test_json_export_parses_and_matches_assessment(client):
    created = (await create(client)).json()
    response = await client.get(f"/api/v1/assessments/{created['id']}/plan/export?format=json",
                                headers=auth(READER_KEY))
    data = json.loads(response.text)
    assert data["schema"] == "adoption-plan/1"
    assert data["scorecard"] == created["scorecard"]
    assert data["plan"] == created["plan"]


async def test_export_rejects_unknown_format_and_other_tenant(client):
    created = (await create(client)).json()
    assert (await client.get(f"/api/v1/assessments/{created['id']}/plan/export?format=pdf",
                             headers=auth(READER_KEY))).status_code == 422
    other = await client.get(f"/api/v1/assessments/{created['id']}/plan/export", headers=auth(OTHER_ASSESSOR_KEY))
    assert other.status_code == 404


async def test_questionnaire_lists_five_domains_and_17_questions(client):
    body = (await client.get("/api/v1/questionnaire", headers=auth(READER_KEY))).json()
    assert [d["key"] for d in body["domains"]] == ["governance", "security", "data", "operations", "people"]
    assert sum(len(d["questions"]) for d in body["domains"]) == 17
    assert body["target_level"] == 3 and body["gate_threshold"] == 2


async def test_health_and_metrics_are_public_and_ready(client):
    assert (await client.get("/health/live")).json()["status"] == "alive"
    assert (await client.get("/health/ready")).json()["status"] == "ready"
    metrics = await client.get("/metrics")
    assert metrics.status_code == 200 and b"p49_assessments" in metrics.content


async def test_samples_load_as_illustrative_and_replay_on_repeat(client):
    first = (await client.post("/api/v1/assessments/samples", headers=auth())).json()
    assert len(first) == 2
    assert all(item["name"].startswith("ILLUSTRATIVE") for item in first)
    second = (await client.post("/api/v1/assessments/samples", headers=auth())).json()
    assert [item["id"] for item in second] == [item["id"] for item in first]
    assert all(item["outcome"] == "replayed" for item in second)


async def test_learning_source_is_allowlisted(client):
    ok = await client.get("/api/v1/learning/source", params={"module": "scoring"}, headers=auth(READER_KEY))
    assert ok.status_code == 200 and "def score_answers" in ok.json()["source"]
    bad = await client.get("/api/v1/learning/source", params={"module": "../config"}, headers=auth(READER_KEY))
    assert bad.status_code == 404 and bad.json()["error"]["code"] == "MODULE_NOT_ALLOWED"


async def test_openapi_has_summaries_tags_and_examples(client):
    spec = (await client.get("/openapi.json")).json()
    operations = [op for path in spec["paths"].values() for op in path.values()]
    assert operations and all("summary" in op for op in operations)
    assert "AssessmentIn" in spec["components"]["schemas"]
    assert any("examples" in s for s in spec["components"]["schemas"]["AssessmentIn"].values() if isinstance(s, dict)) \
        or "examples" in spec["components"]["schemas"]["AssessmentIn"]


class SlowAfterCommit(MemoryRepository):
    """Stores the row, then never answers in time: the classic unknown-outcome case."""

    async def add(self, record):
        await super().add(record)
        await asyncio.sleep(1)


class Flaky(MemoryRepository):
    def __init__(self, failures: int):
        super().__init__()
        self.failures = failures

    async def add(self, record):
        if self.failures > 0:
            self.failures -= 1
            raise OperationalError("INSERT", {}, Exception("connection reset"))
        await super().add(record)


async def _client_for(repository, **settings_overrides):
    import httpx

    settings = make_settings(write_deadline_seconds=0.05, **settings_overrides)
    app = create_app(settings, repository=repository)
    app.state.settings = settings
    transport = httpx.ASGITransport(app=app)
    return httpx.AsyncClient(transport=transport, base_url="http://test")


async def test_unknown_outcome_then_retry_with_same_key_is_safe():
    repository = SlowAfterCommit()
    async with await _client_for(repository) as client:
        timed_out = await create(client, idem="retry-1")
        assert timed_out.status_code == 504
        assert timed_out.json()["error"]["code"] == "UNKNOWN_OUTCOME"
        await asyncio.sleep(1.1)  # the write did land
        retry = await create(client, idem="retry-1")
        assert retry.status_code == 200 and retry.json()["outcome"] == "replayed"
        assert len(repository._rows) == 1


async def test_transient_database_errors_are_retried_a_bounded_number_of_times():
    async with await _client_for(Flaky(failures=2), max_retries=2) as client:
        assert (await create(client, idem="flaky-1")).status_code == 201


async def test_persistent_database_errors_return_503_after_bounded_retries():
    async with await _client_for(Flaky(failures=99), max_retries=2) as client:
        response = await create(client, idem="flaky-2")
        assert response.status_code == 503
        assert response.json()["error"]["code"] == "DEPENDENCY_UNAVAILABLE"


async def test_rejects_invalid_idempotency_key_format(client):
    response = await create(client, idem="bad key with spaces")
    assert response.status_code == 422


def test_app_factory_has_module_level_app():
    from app.main import app as module_app

    assert module_app.title.startswith("P49")
    assert pytest is not None
