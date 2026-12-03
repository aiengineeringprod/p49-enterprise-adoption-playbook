import pytest
from pydantic import ValidationError

from app.contracts import AssessmentIn, DomainError, Principal
from app.evaluate import validate_answers
from app.main import require_assessor
from tests.conftest import full_answers


def base(**overrides):
    data = {"name": "Pilot review", "purpose": "Readiness check", "answers": full_answers(2)}
    data.update(overrides)
    return data


def test_valid_payload_is_accepted():
    assert AssessmentIn.model_validate(base()).answers["gov-1"] == 2


@pytest.mark.parametrize("bad_level", [5, -1, True, "2", 2.5, None])
def test_answer_levels_must_be_strict_integers_in_range(bad_level):
    answers = full_answers(2) | {"gov-1": bad_level}
    with pytest.raises(ValidationError):
        AssessmentIn.model_validate(base(answers=answers))


def test_tenant_identity_in_body_is_rejected():
    with pytest.raises(ValidationError):
        AssessmentIn.model_validate(base(tenant_id="other-tenant"))


@pytest.mark.parametrize("field,value", [("name", "ab"), ("name", "x" * 121), ("purpose", "x" * 241)])
def test_length_bounds_are_enforced(field, value):
    with pytest.raises(ValidationError):
        AssessmentIn.model_validate(base(**{field: value}))


def test_unknown_question_id_is_refused():
    with pytest.raises(DomainError) as info:
        validate_answers(full_answers(2) | {"made-up-1": 2})
    assert info.value.code == "UNKNOWN_QUESTION"


def test_missing_answer_is_refused():
    answers = full_answers(2)
    del answers["ppl-3"]
    with pytest.raises(DomainError) as info:
        validate_answers(answers)
    assert info.value.code == "ANSWERS_INCOMPLETE"


def test_principal_role_is_closed_to_two_values():
    assert Principal(tenant_id="learning-lab", caller_id="a", role="reader").role == "reader"
    with pytest.raises(ValidationError):
        Principal(tenant_id="learning-lab", caller_id="a", role="admin")


def test_only_assessor_role_may_write():
    require_assessor(Principal(tenant_id="learning-lab", caller_id="a", role="assessor"))
    with pytest.raises(DomainError) as info:
        require_assessor(Principal(tenant_id="learning-lab", caller_id="a", role="reader"))
    assert info.value.status == 403
