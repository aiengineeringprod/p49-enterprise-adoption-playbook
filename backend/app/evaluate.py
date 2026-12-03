"""Pure evaluation of one assessment: validate answers, score, generate gaps and the plan.

No I/O happens here, so every rule can be tested with known inputs.
"""

import hashlib
import json
from dataclasses import asdict

from .contracts import DomainError
from .domains import DOMAINS
from .gaps import build_gaps
from .model import LEVEL_MAX, LEVEL_MIN
from .plan import build_plan
from .scoring import readiness, score_answers


def question_ids() -> list[str]:
    return [question.id for domain in DOMAINS for question in domain.questions]


def validate_answers(answers: dict[str, int]) -> None:
    known = set(question_ids())
    unknown = sorted(set(answers) - known)
    if unknown:
        raise DomainError(422, "UNKNOWN_QUESTION", f"Unknown question ids: {', '.join(unknown[:5])}")
    missing = sorted(known - set(answers))
    if missing:
        raise DomainError(422, "ANSWERS_INCOMPLETE", f"Missing answers for {len(missing)} question(s)")
    for level in answers.values():
        if type(level) is not int or not LEVEL_MIN <= level <= LEVEL_MAX:
            raise DomainError(422, "ANSWER_OUT_OF_RANGE", "Every answer must be an integer from 0 to 4")


def payload_hash(name: str, purpose: str, answers: dict[str, int]) -> str:
    canonical = json.dumps({"name": name, "purpose": purpose, "answers": answers}, sort_keys=True,
                           separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def evaluate(answers: dict[str, int]) -> dict:
    """Return the scorecard, gaps and plan as plain JSON-compatible values."""
    validate_answers(answers)
    card = score_answers(DOMAINS, answers)
    gaps = build_gaps(DOMAINS, answers)
    plan = build_plan(DOMAINS, gaps)
    priority_one = sum(1 for gap in gaps if gap.priority == "P1")
    return {
        "scorecard": {
            "overall_score": float(card.overall),
            "band": card.band,
            "level": card.level,
            "readiness": readiness(card.overall, card.gate_failures, priority_one),
            "gate_failures": list(card.gate_failures),
            "domains": [
                {"key": d.key, "title": d.title, "weight": d.weight, "score": float(d.score), "band": d.band,
                 "level": d.level}
                for d in card.domains
            ],
        },
        "gaps": [asdict(gap) for gap in gaps],
        "plan": [item.as_dict() for item in plan],
    }
