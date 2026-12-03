"""Known inputs give known scores. Every expected value below was worked out by hand from the rules in
app/scoring.py, not copied from the program's output."""

from decimal import Decimal

import pytest

from app.domains import DOMAIN_BY_KEY, DOMAINS
from app.scoring import band_for, domain_score, gate_failures, readiness, score_answers


def uniform(level: int) -> dict[str, int]:
    return {q.id: level for d in DOMAINS for q in d.questions}


def test_all_four_scores_100_optimising_and_ready():
    card = score_answers(DOMAINS, uniform(4))
    assert card.overall == Decimal("100.0")
    assert card.band == "Optimising"
    assert readiness(card.overall, card.gate_failures, 0) == "ready"


def test_all_zero_scores_0_initial_and_blocked():
    card = score_answers(DOMAINS, uniform(0))
    assert card.overall == Decimal("0.0")
    assert card.band == "Initial"
    assert readiness(card.overall, card.gate_failures, 0) == "blocked"


def test_all_two_scores_50_developing_and_conditional():
    card = score_answers(DOMAINS, uniform(2))
    assert card.overall == Decimal("50.0")
    assert card.band == "Developing"
    assert card.gate_failures == ()
    assert readiness(card.overall, card.gate_failures, 0) == "conditional"


def test_all_three_scores_75_managed():
    card = score_answers(DOMAINS, uniform(3))
    assert card.overall == Decimal("75.0")
    assert card.band == "Managed"


def test_governance_weighted_example_is_80():
    # gov-1 w2 level 4, gov-2 w2 level 4, gov-3 w1 level 0 -> (8+8+0) / (4*5) = 80.0
    answers = uniform(3) | {"gov-1": 4, "gov-2": 4, "gov-3": 0}
    assert domain_score(DOMAIN_BY_KEY["governance"], answers) == Decimal("80.0")


def test_overall_weighted_example_is_76():
    # Governance 80 (w20), the other four domains 75 each: (20*80 + 25*75 + 20*75 + 20*75 + 15*75) / 100 = 76.0
    answers = uniform(3) | {"gov-1": 4, "gov-2": 4, "gov-3": 0}
    card = score_answers(DOMAINS, answers)
    assert card.overall == Decimal("76.0")


def test_domain_rounding_is_half_up_to_one_decimal():
    # ops-4 (w1) at level 1: 100 * 1 / (4 * 7) = 3.5714... -> 3.6
    answers = uniform(0) | {"ops-4": 1}
    assert domain_score(DOMAIN_BY_KEY["operations"], answers) == Decimal("3.6")


@pytest.mark.parametrize(
    ("score", "band"),
    [("0", "Initial"), ("39.9", "Initial"), ("40", "Developing"), ("59.9", "Developing"), ("60", "Defined"),
     ("74.9", "Defined"), ("75", "Managed"), ("89.9", "Managed"), ("90", "Optimising"), ("100", "Optimising")],
)
def test_band_thresholds(score, band):
    assert band_for(Decimal(score))[0] == band


def test_gate_failure_blocks_even_with_high_overall_score():
    answers = uniform(4) | {"gov-1": 1}
    card = score_answers(DOMAINS, answers)
    assert card.overall >= Decimal("75")
    assert card.gate_failures == ("gov-1",)
    assert readiness(card.overall, card.gate_failures, 1) == "blocked"


def test_priority_one_gap_makes_high_score_conditional():
    # ppl-3 is non-gate at level 0 -> P1 gap. People = 80.0, overall = 97.0
    answers = uniform(4) | {"ppl-3": 0}
    card = score_answers(DOMAINS, answers)
    assert card.overall == Decimal("97.0")
    assert readiness(card.overall, card.gate_failures, 1) == "conditional"


def test_gate_failures_list_only_gate_questions_below_threshold():
    answers = uniform(2) | {"sec-1": 1, "gov-3": 0, "dat-1": 1}
    assert gate_failures(DOMAINS, answers) == ("sec-1", "dat-1")


def test_domain_band_levels_match_bands():
    card = score_answers(DOMAINS, uniform(3))
    assert all(domain.level == 4 and domain.band == "Managed" for domain in card.domains)
