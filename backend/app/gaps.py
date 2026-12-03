"""Gap generation: every question below its target level becomes a gap with a priority and a playbook action.

Priority rules (deterministic, first match wins):
- P1: level 0, or a gate question below GATE_THRESHOLD. Phase 1, days 0-30.
- P2: level 1, or a weight of 2 or more below target. Phase 2, days 31-60.
- P3: everything else below target. Phase 3, days 61-90.
Severity = question weight * (target level - current level). Gaps sort by priority, then severity (highest
first), then domain and question order, so the output is stable across runs.
"""

from dataclasses import dataclass

from .model import GATE_THRESHOLD, TARGET_LEVEL, Domain, Question

PRIORITY_RANK = {"P1": 1, "P2": 2, "P3": 3}


@dataclass(frozen=True)
class Gap:
    domain_key: str
    domain_title: str
    owner: str
    question_id: str
    prompt: str
    current_level: int
    target_level: int
    weight: int
    gate: bool
    severity: int
    priority: str
    action: str
    evidence: str


def priority_for(question: Question, level: int) -> str | None:
    if level >= TARGET_LEVEL:
        return None
    if level == 0 or (question.gate and level < GATE_THRESHOLD):
        return "P1"
    if level == 1 or question.weight >= 2:
        return "P2"
    return "P3"


def build_gaps(domains: tuple[Domain, ...], answers: dict[str, int]) -> list[Gap]:
    gaps: list[tuple[tuple[int, int, int, int], Gap]] = []
    for domain_index, domain in enumerate(domains):
        for question_index, question in enumerate(domain.questions):
            level = answers[question.id]
            priority = priority_for(question, level)
            if priority is None:
                continue
            severity = question.weight * (TARGET_LEVEL - level)
            gap = Gap(
                domain_key=domain.key,
                domain_title=domain.title,
                owner=domain.owner,
                question_id=question.id,
                prompt=question.prompt,
                current_level=level,
                target_level=TARGET_LEVEL,
                weight=question.weight,
                gate=question.gate,
                severity=severity,
                priority=priority,
                action=question.action,
                evidence=question.evidence,
            )
            sort_key = (PRIORITY_RANK[priority], -severity, domain_index, question_index)
            gaps.append((sort_key, gap))
    return [gap for _, gap in sorted(gaps, key=lambda item: item[0])]
