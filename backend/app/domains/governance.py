"""Governance domain: ownership, risk tiering and measurable outcomes for each use case."""

from ..model import Domain, Question

DOMAIN = Domain(
    key="governance",
    title="Governance",
    weight=20,
    owner="Business owner",
    purpose="Who owns each use case, how risky it is, and how success is defined before build starts.",
    questions=(
        Question(
            id="gov-1",
            prompt="Does every AI use case have a named business owner accountable for its outcome?",
            weight=2,
            gate=True,
            evidence="Use-case register with owner, deputy and escalation contact per use case.",
            action="Name one accountable business owner per use case in the register and record their decision rights.",
        ),
        Question(
            id="gov-2",
            prompt="Are use cases risk-tiered (for example low, medium, high) with tier-specific controls?",
            weight=2,
            gate=True,
            evidence="Written risk-tier definitions and the tier assigned to each use case.",
            action="Adopt a three-tier risk scheme and map required controls (review, approval, monitoring) to each tier.",
        ),
        Question(
            id="gov-3",
            prompt="Are KPIs and acceptance conditions documented for each use case before build starts?",
            weight=1,
            gate=False,
            evidence="Signed acceptance conditions and the KPI definitions with measurement method.",
            action="Write acceptance conditions and KPI definitions, with the measurement method, before the build opens.",
        ),
    ),
)
