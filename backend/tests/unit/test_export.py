import json
import re
from datetime import UTC, datetime

from app.evaluate import evaluate, payload_hash
from app.repository import AssessmentRecord
from app.service import export_plan
from tests.conftest import full_answers


def record(answers: dict[str, int], name: str = "Pilot") -> AssessmentRecord:
    return AssessmentRecord(
        id="11111111-2222-3333-4444-555555555555", tenant_id="learning-lab", caller_id="a", name=name,
        purpose="Readiness", idempotency_key=None, payload_hash=payload_hash(name, "Readiness", answers),
        answers=answers, result=evaluate(answers), created_at=datetime.now(UTC).isoformat(), request_id="r1",
    )


def test_json_export_has_schema_scorecard_plan_and_disclaimer():
    media, filename, body = export_plan(record(full_answers(2)), "json")
    assert media == "application/json"
    assert filename.endswith(".json")
    data = json.loads(body)
    assert data["schema"] == "adoption-plan/1"
    assert data["scorecard"]["overall_score"] == 50.0
    assert len(data["plan"]) == 17
    assert "not a certification" in data["disclaimer"]


def test_markdown_export_is_attachment_ready_and_escapes_name():
    media, filename, body = export_plan(record(full_answers(3), name="<img src=x>"), "markdown")
    assert media.startswith("text/markdown")
    assert filename.endswith(".md")
    assert re.search(r"(?<!\\)<", body.splitlines()[0]) is None  # no unescaped angle bracket
    assert "SUSTAIN" not in body  # the Sustain label is shown as its phase heading
    assert "## Sustain (Ongoing)" in body


def test_export_is_deterministic_for_same_record():
    rec = record(full_answers(1))
    assert export_plan(rec, "json")[2] == export_plan(rec, "json")[2]
