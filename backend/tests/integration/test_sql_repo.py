"""Postgres repository tests. Skipped unless TEST_DATABASE_URL is set (the Compose test profile sets it)."""

import uuid

import pytest
from sqlalchemy.ext.asyncio import create_async_engine

from app.config import Settings
from app.contracts import AssessmentIn, Principal
from app.db import initialize_schema
from app.evaluate import evaluate, payload_hash
from app.repository import AssessmentRecord, IdempotencyCollision
from app.service import create_assessment
from app.store import SqlRepository
from tests.conftest import full_answers

pytestmark = pytest.mark.postgres


@pytest.fixture
async def sql_repo(test_database_url):
    if not test_database_url:
        pytest.skip("TEST_DATABASE_URL not set")
    engine = create_async_engine(test_database_url)
    await initialize_schema(engine)
    yield SqlRepository(engine)
    await engine.dispose()


def make(tenant: str, key: str | None) -> AssessmentRecord:
    answers = full_answers(2)
    return AssessmentRecord(
        id=str(uuid.uuid4()), tenant_id=tenant, caller_id="c", name="Pilot", purpose="Readiness",
        idempotency_key=key, payload_hash=payload_hash("Pilot", "Readiness", answers), answers=answers,
        result=evaluate(answers), created_at="2026-12-03T00:00:00+00:00", request_id="r",
    )


async def test_round_trip_and_tenant_scope(sql_repo):
    tenant = f"t-{uuid.uuid4().hex[:10]}"
    record = make(tenant, None)
    await sql_repo.add(record)
    assert (await sql_repo.get(tenant, record.id)).name == "Pilot"
    assert await sql_repo.get(f"other-{tenant}", record.id) is None
    assert len(await sql_repo.list_for_tenant(tenant, 10)) == 1


async def test_unique_tenant_and_key_rejects_second_row(sql_repo):
    tenant = f"t-{uuid.uuid4().hex[:10]}"
    await sql_repo.add(make(tenant, "same-key"))
    with pytest.raises(IdempotencyCollision):
        await sql_repo.add(make(tenant, "same-key"))


async def test_service_replays_identical_request_against_postgres(sql_repo):
    tenant = f"t-{uuid.uuid4().hex[:10]}"
    principal = Principal(tenant_id=tenant, caller_id="c", role="assessor")
    body = AssessmentIn(name="Pilot", purpose="Readiness", answers=full_answers(2))
    settings = Settings(database_url="unused")
    first, outcome_one = await create_assessment(sql_repo, settings, principal, body, "pg-key-1", "r1")
    second, outcome_two = await create_assessment(sql_repo, settings, principal, body, "pg-key-1", "r2")
    assert (outcome_one, outcome_two) == ("created", "replayed")
    assert first.id == second.id
