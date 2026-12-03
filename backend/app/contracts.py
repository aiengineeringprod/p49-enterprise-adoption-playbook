"""Versioned request and response schemas. Strict fields: unknown keys are rejected, so tenant identity can never
arrive in a request body."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

CONTRACT_VERSION = "adoption-readiness/1"
QUESTIONNAIRE_VERSION = "2026.1"
TENANT_PATTERN = r"^[a-z0-9][a-z0-9-]{1,62}$"
LevelValue = Annotated[int, Field(strict=True, ge=0, le=4, description="0 absent to 4 optimised")]
Roles = Literal["assessor", "reader"]


class DomainError(Exception):
    """An expected, client-visible failure. Mapped to the error envelope in main.py."""

    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


class Principal(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tenant_id: str = Field(pattern=TENANT_PATTERN)
    caller_id: str = Field(min_length=1, max_length=64)
    role: Roles


class ErrorBody(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorBody
    request_id: str


class AssessmentIn(BaseModel):
    model_config = ConfigDict(extra="forbid", json_schema_extra={"examples": [{
        "name": "Illustrative pilot review",
        "purpose": "Illustrative: quarterly readiness check for one internal assistant.",
        "answers": {"gov-1": 3, "gov-2": 2, "gov-3": 2, "sec-1": 3, "sec-2": 3, "sec-3": 2, "sec-4": 2,
                    "dat-1": 2, "dat-2": 2, "dat-3": 1, "ops-1": 3, "ops-2": 2, "ops-3": 2, "ops-4": 3,
                    "ppl-1": 2, "ppl-2": 2, "ppl-3": 1},
    }]})

    name: str = Field(min_length=3, max_length=120, description="Short label for the assessment. Not personal data.")
    purpose: str = Field(min_length=3, max_length=240,
                         description="Why the assessment is run. Do not enter personal data.")
    answers: dict[str, LevelValue] = Field(
        description="One level from 0 to 4 for every questionnaire question id. Every id is required.")


class DomainScoreView(BaseModel):
    key: str
    title: str
    weight: int
    score: float
    band: str
    level: int


class ScorecardView(BaseModel):
    overall_score: float
    band: str
    level: int
    readiness: Literal["blocked", "conditional", "ready"]
    gate_failures: list[str]
    domains: list[DomainScoreView]


class GapView(BaseModel):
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
    priority: Literal["P1", "P2", "P3"]
    action: str
    evidence: str


class PlanItemView(BaseModel):
    priority: Literal["P1", "P2", "P3", "SUSTAIN"]
    phase: str
    window: str
    domain_key: str
    owner: str
    question_id: str | None
    action: str
    evidence: str


class AssessmentView(BaseModel):
    id: str
    outcome: Literal["created", "replayed"]
    name: str
    purpose: str
    tenant_id: str
    caller_id: str
    questionnaire_version: str
    scoring_version: str
    created_at: str
    request_id: str
    answers: dict[str, int]
    scorecard: ScorecardView
    gaps: list[GapView]
    plan: list[PlanItemView]


class AssessmentSummary(BaseModel):
    id: str
    name: str
    overall_score: float
    band: str
    readiness: str
    created_at: str


class QuestionView(BaseModel):
    id: str
    prompt: str
    weight: int
    gate: bool
    evidence: str
    action: str


class DomainView(BaseModel):
    key: str
    title: str
    weight: int
    owner: str
    purpose: str
    questions: list[QuestionView]


class QuestionnaireView(BaseModel):
    questionnaire_version: str
    scoring_version: str
    level_anchors: dict[int, str]
    target_level: int
    gate_threshold: int
    domains: list[DomainView]
