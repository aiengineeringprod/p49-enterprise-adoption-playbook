"""Use cases: create (idempotent, deadline-bounded, retried), read, list and export.

Write path: validate, replay-check the Idempotency-Key, score, then persist under a deadline. A deadline that
passes after the write may already have committed, so the response is 504 UNKNOWN_OUTCOME and the caller retries
with the same Idempotency-Key. Replays return the stored result and never add a second row.
"""

import asyncio
import json
import time
from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy.exc import OperationalError

from .config import Settings
from .contracts import QUESTIONNAIRE_VERSION, AssessmentIn, AssessmentView, DomainError, Principal
from .evaluate import evaluate, payload_hash, validate_answers
from .plan import DISCLAIMER, render_markdown
from .repository import AssessmentRecord, AssessmentRepository, IdempotencyCollision
from .scoring import SCORING_VERSION
from .telemetry import assessments_total, gaps_total, score_seconds, tracer

CONFLICT_MESSAGE = "This Idempotency-Key was already used with a different payload"


async def create_assessment(repo: AssessmentRepository, settings: Settings, principal: Principal, body: AssessmentIn,
                            idempotency_key: str | None, request_id: str) -> tuple[AssessmentRecord, str]:
    """Return (record, outcome) where outcome is 'created' or 'replayed'."""
    validate_answers(body.answers)
    digest = payload_hash(body.name, body.purpose, body.answers)
    if idempotency_key:
        existing = await repo.get_by_key(principal.tenant_id, idempotency_key)
        if existing is not None:
            if existing.payload_hash == digest:
                return existing, "replayed"
            raise DomainError(409, "IDEMPOTENCY_CONFLICT", CONFLICT_MESSAGE)
    started = time.perf_counter()
    with tracer.start_as_current_span("assessment.score"):
        result = evaluate(body.answers)
    score_seconds.observe(time.perf_counter() - started)
    record = AssessmentRecord(
        id=str(uuid4()), tenant_id=principal.tenant_id, caller_id=principal.caller_id, name=body.name,
        purpose=body.purpose, idempotency_key=idempotency_key, payload_hash=digest, answers=dict(body.answers),
        result=result, created_at=datetime.now(UTC).isoformat(timespec="seconds"), request_id=request_id,
    )
    replayed = await _persist(repo, settings, record)
    if replayed is not None:
        return replayed, "replayed"
    for gap in result["gaps"]:
        gaps_total.labels(priority=gap["priority"]).inc()
    assessments_total.labels(outcome="created").inc()
    return record, "created"


async def _persist(repo: AssessmentRepository, settings: Settings, record: AssessmentRecord) -> AssessmentRecord | None:
    """Store the record. Return the already-stored twin when a concurrent identical request won the race."""
    attempt = 0
    while True:
        attempt += 1
        try:
            with tracer.start_as_current_span("assessment.persist"):
                await asyncio.wait_for(repo.add(record), timeout=settings.write_deadline_seconds)
            return None
        except TimeoutError as exc:
            assessments_total.labels(outcome="unknown").inc()
            raise DomainError(504, "UNKNOWN_OUTCOME",
                              "The write did not confirm within the deadline. Its outcome is unknown: retry with "
                              "the same Idempotency-Key.") from exc
        except IdempotencyCollision as exc:
            if record.idempotency_key:
                existing = await repo.get_by_key(record.tenant_id, record.idempotency_key)
                if existing is not None and existing.payload_hash == record.payload_hash:
                    return existing
            raise DomainError(409, "IDEMPOTENCY_CONFLICT", CONFLICT_MESSAGE) from exc
        except OperationalError as exc:
            if attempt > settings.max_retries:
                raise DomainError(503, "DEPENDENCY_UNAVAILABLE",
                                  "The database is unavailable. Retry with the same Idempotency-Key.") from exc
            await asyncio.sleep(0.05 * attempt)


def to_view(record: AssessmentRecord, outcome: str) -> AssessmentView:
    result = record.result
    return AssessmentView(
        id=record.id, outcome=outcome, name=record.name, purpose=record.purpose, tenant_id=record.tenant_id,
        caller_id=record.caller_id, questionnaire_version=QUESTIONNAIRE_VERSION, scoring_version=SCORING_VERSION,
        created_at=record.created_at, request_id=record.request_id, answers=record.answers,
        scorecard=result["scorecard"], gaps=result["gaps"], plan=result["plan"],
    )


def export_plan(record: AssessmentRecord, fmt: str) -> tuple[str, str, str]:
    """Return (media type, file name, body) for the adoption plan export."""
    scorecard = record.result["scorecard"]
    if fmt == "json":
        body = {
            "schema": "adoption-plan/1",
            "assessment_id": record.id,
            "name": record.name,
            "purpose": record.purpose,
            "questionnaire_version": QUESTIONNAIRE_VERSION,
            "scoring_version": SCORING_VERSION,
            "scorecard": scorecard,
            "plan": record.result["plan"],
            "disclaimer": DISCLAIMER,
        }
        return "application/json", f"adoption-plan-{record.id}.json", json.dumps(body, indent=2)
    body = render_markdown(
        name=record.name, purpose=record.purpose, assessment_id=record.id,
        overall=f"{scorecard['overall_score']:.1f}", band=scorecard["band"], readiness=scorecard["readiness"],
        gate_failures=scorecard["gate_failures"], plan=record.result["plan"],
    )
    return "text/markdown; charset=utf-8", f"adoption-plan-{record.id}.md", body


def sample_payloads(settings: Settings) -> list[AssessmentIn]:
    raw = json.loads((settings.fixtures_dir / "sample_assessments.json").read_text(encoding="utf-8"))
    return [AssessmentIn(name=item["name"], purpose=item["purpose"], answers=item["answers"]) for item in raw]
