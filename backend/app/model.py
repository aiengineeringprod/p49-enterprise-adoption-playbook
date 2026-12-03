"""Domain model for the adoption-readiness questionnaire. Pure data, no I/O."""

from dataclasses import dataclass

LEVEL_MIN = 0
LEVEL_MAX = 4
TARGET_LEVEL = 3  # Level 3 = "Managed": applied and checked with evidence. Gaps are measured against it.
GATE_THRESHOLD = 2  # A gate question below this level blocks readiness.

# One shared five-point scale for every question. Anchors are deliberately generic: they name the evidence
# a reviewer should look for, not an outcome.
LEVEL_ANCHORS: dict[int, str] = {
    0: "Absent: nothing exists, or nobody owns it.",
    1: "Ad hoc: exists for some teams, not written down.",
    2: "Defined: written and owned, not consistently applied.",
    3: "Managed: applied across use cases and checked with evidence.",
    4: "Optimised: measured, reviewed on a cadence and improved from findings.",
}


@dataclass(frozen=True)
class Question:
    id: str
    prompt: str
    weight: int  # Positive integer. Relative importance inside its domain.
    gate: bool  # Gate questions block readiness when answered below GATE_THRESHOLD.
    evidence: str  # The artifact a reviewer should ask to see.
    action: str  # Recommended next step from the playbook when the answer is below target.


@dataclass(frozen=True)
class Domain:
    key: str
    title: str
    weight: int  # Share of the overall score in percent. Weights across all domains sum to 100.
    owner: str  # Accountable role for gaps in this domain.
    purpose: str
    questions: tuple[Question, ...]

    def question(self, question_id: str) -> Question | None:
        return next((item for item in self.questions if item.id == question_id), None)
