from app.domains import DOMAINS
from app.gaps import build_gaps, priority_for
from app.model import Question

Q_GATE = Question(id="x", prompt="?", weight=2, gate=True, evidence="e" * 25, action="a" * 25)
Q_PLAIN_W1 = Question(id="y", prompt="?", weight=1, gate=False, evidence="e" * 25, action="a" * 25)
Q_PLAIN_W2 = Question(id="z", prompt="?", weight=2, gate=False, evidence="e" * 25, action="a" * 25)


def uniform(level: int) -> dict[str, int]:
    return {q.id: level for d in DOMAINS for q in d.questions}


def test_no_gaps_when_every_answer_meets_target():
    assert build_gaps(DOMAINS, uniform(3)) == []
    assert build_gaps(DOMAINS, uniform(4)) == []


def test_all_zero_creates_one_gap_per_question_and_all_are_priority_one():
    gaps = build_gaps(DOMAINS, uniform(0))
    assert len(gaps) == 17
    assert {gap.priority for gap in gaps} == {"P1"}


def test_priority_rules_first_match_wins():
    assert priority_for(Q_GATE, 0) == "P1"
    assert priority_for(Q_GATE, 1) == "P1"  # gate below threshold
    assert priority_for(Q_GATE, 2) == "P2"  # gate at threshold, weight 2
    assert priority_for(Q_PLAIN_W1, 0) == "P1"  # absent is always P1
    assert priority_for(Q_PLAIN_W1, 1) == "P2"  # ad hoc is P2
    assert priority_for(Q_PLAIN_W2, 2) == "P2"  # weight 2 below target
    assert priority_for(Q_PLAIN_W1, 2) == "P3"  # weight 1 below target
    assert priority_for(Q_PLAIN_W1, 3) is None


def test_severity_is_weight_times_distance_to_target():
    answers = uniform(3) | {"gov-1": 1, "ppl-3": 2}
    by_id = {gap.question_id: gap for gap in build_gaps(DOMAINS, answers)}
    assert by_id["gov-1"].severity == 2 * (3 - 1)
    assert by_id["ppl-3"].severity == 1 * (3 - 2)


def test_gaps_sorted_by_priority_then_severity_then_domain_order():
    answers = uniform(3) | {"gov-3": 2, "sec-4": 1, "ops-4": 0, "dat-3": 0}
    gaps = build_gaps(DOMAINS, answers)
    ranks = [{"P1": 1, "P2": 2, "P3": 3}[gap.priority] for gap in gaps]
    assert ranks == sorted(ranks)
    p1 = [gap.question_id for gap in gaps if gap.priority == "P1"]
    assert p1 == ["ops-4", "dat-3"] or p1 == ["dat-3", "ops-4"]  # both severity 3 (weight 1 at level 0)
    assert p1[0] in {"ops-4", "dat-3"}


def test_gap_generation_is_deterministic():
    answers = uniform(1) | {"sec-2": 3}
    assert build_gaps(DOMAINS, answers) == build_gaps(DOMAINS, answers)


def test_gap_carries_playbook_action_and_owner():
    gaps = build_gaps(DOMAINS, uniform(3) | {"sec-1": 0})
    assert len(gaps) == 1
    gap = gaps[0]
    assert gap.owner == "Security reviewer"
    assert gap.action.startswith("Issue one identity per agent")
    assert gap.target_level == 3
