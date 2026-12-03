from app.domains import DOMAIN_BY_KEY, DOMAINS
from app.model import GATE_THRESHOLD, LEVEL_ANCHORS, TARGET_LEVEL


def test_five_domains_in_fixed_order():
    assert [d.key for d in DOMAINS] == ["governance", "security", "data", "operations", "people"]


def test_domain_weights_sum_to_one_hundred():
    assert sum(d.weight for d in DOMAINS) == 100


def test_question_ids_are_unique_and_prefixed_by_domain():
    ids = [q.id for d in DOMAINS for q in d.questions]
    assert len(ids) == len(set(ids)) == 17
    prefixes = {"governance": "gov", "security": "sec", "data": "dat", "operations": "ops", "people": "ppl"}
    for domain in DOMAINS:
        assert all(q.id.startswith(prefixes[domain.key] + "-") for q in domain.questions)


def test_every_question_has_positive_weight_evidence_and_playbook_action():
    for domain in DOMAINS:
        for question in domain.questions:
            assert question.weight >= 1
            assert question.prompt.endswith("?")
            assert len(question.evidence) > 20
            assert len(question.action) > 20


def test_each_domain_has_a_gate_question_and_an_owner():
    for domain in DOMAINS:
        assert domain.owner
        assert domain.question(domain.questions[0].id) is not None
    assert any(q.gate for d in DOMAINS for q in d.questions)


def test_scale_constants_are_consistent():
    assert sorted(LEVEL_ANCHORS) == [0, 1, 2, 3, 4]
    assert GATE_THRESHOLD == 2
    assert TARGET_LEVEL == 3
    assert DOMAIN_BY_KEY["security"].title == "Security"
