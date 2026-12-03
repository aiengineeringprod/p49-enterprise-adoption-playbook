"""People domain: training, human intervention paths and how adoption is measured."""

from ..model import Domain, Question

DOMAIN = Domain(
    key="people",
    title="People",
    weight=15,
    owner="Enablement lead",
    purpose="Whether the people who build, review and operate agents know the failure modes and can intervene.",
    questions=(
        Question(
            id="ppl-1",
            prompt="Are engineers, reviewers and operators trained on agent failure modes and escalation paths?",
            weight=2,
            gate=False,
            evidence="Training record for each role and the completion rate against the target population.",
            action="Run role-based training on agent failure modes and escalation, and track completion per role.",
        ),
        Question(
            id="ppl-2",
            prompt="Is there a documented human intervention path with named approvers?",
            weight=2,
            gate=True,
            evidence="Approval matrix naming the approver for each risk tier and the time limit for a decision.",
            action="Publish an approval matrix that names approvers per risk tier and a maximum decision time.",
        ),
        Question(
            id="ppl-3",
            prompt="Is adoption measured against the KPIs that owners agreed to?",
            weight=1,
            gate=False,
            evidence="Adoption dashboard or report reconciled to the agreed KPI definitions.",
            action="Report adoption against the agreed KPIs each review cycle, using the definitions from the register.",
        ),
    ),
)
