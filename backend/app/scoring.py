"""Deterministic scoring engine. Same answers always give the same scores; there is no randomness or model call.

Rules (version adoption-readiness/1, documented in docs/ADR/0001-deterministic-scoring.md):
- Domain score = 100 * sum(question.weight * level) / (LEVEL_MAX * sum(question.weight)), one decimal, half-up.
- Overall score = sum(domain.weight * domain score) / 100, one decimal, half-up. Domain weights sum to 100.
- Maturity band: Initial < 40 <= Developing < 60 <= Defined < 75 <= Managed < 90 <= Optimising.
- Gate failure: a gate question answered below GATE_THRESHOLD.
- Readiness: blocked if any gate failure; otherwise conditional if overall < 75 or any P1 gap exists;
  otherwise ready.
"""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from .model import GATE_THRESHOLD, LEVEL_MAX, Domain

SCORING_VERSION = "adoption-readiness/1"
ONE_DP = Decimal("0.1")
# (minimum score, band label, band level), highest first.
BANDS: tuple[tuple[int, str, int], ...] = (
    (90, "Optimising", 5),
    (75, "Managed", 4),
    (60, "Defined", 3),
    (40, "Developing", 2),
    (0, "Initial", 1),
)
READY_THRESHOLD = Decimal("75")


@dataclass(frozen=True)
class DomainResult:
    key: str
    title: str
    weight: int
    score: Decimal
    band: str
    level: int


@dataclass(frozen=True)
class Scorecard:
    overall: Decimal
    band: str
    level: int
    gate_failures: tuple[str, ...]
    domains: tuple[DomainResult, ...]


def _round1(value: Decimal) -> Decimal:
    return value.quantize(ONE_DP, rounding=ROUND_HALF_UP)


def band_for(score: Decimal) -> tuple[str, int]:
    for minimum, label, level in BANDS:
        if score >= minimum:
            return label, level
    raise ValueError("score must be non-negative")


def domain_score(domain: Domain, answers: dict[str, int]) -> Decimal:
    weighted = sum(question.weight * answers[question.id] for question in domain.questions)
    possible = LEVEL_MAX * sum(question.weight for question in domain.questions)
    return _round1(Decimal(100 * weighted) / Decimal(possible))


def gate_failures(domains: tuple[Domain, ...], answers: dict[str, int]) -> tuple[str, ...]:
    return tuple(
        question.id
        for domain in domains
        for question in domain.questions
        if question.gate and answers[question.id] < GATE_THRESHOLD
    )


def score_answers(domains: tuple[Domain, ...], answers: dict[str, int]) -> Scorecard:
    results = []
    weighted_total = Decimal(0)
    for domain in domains:
        score = domain_score(domain, answers)
        label, level = band_for(score)
        results.append(DomainResult(domain.key, domain.title, domain.weight, score, label, level))
        weighted_total += Decimal(domain.weight) * score
    overall = _round1(weighted_total / Decimal(100))
    label, level = band_for(overall)
    return Scorecard(overall, label, level, gate_failures(domains, answers), tuple(results))


def readiness(overall: Decimal, gate_failed: tuple[str, ...], priority_one_count: int) -> str:
    if gate_failed:
        return "blocked"
    if overall < READY_THRESHOLD or priority_one_count > 0:
        return "conditional"
    return "ready"
