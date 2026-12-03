"""Data domain: classification, minimisation, retention and redaction of what the system keeps."""

from ..model import Domain, Question

DOMAIN = Domain(
    key="data",
    title="Data",
    weight=20,
    owner="Data owner",
    purpose="What data reaches models, how long it is kept, and whether logs and traces stay free of sensitive content.",
    questions=(
        Question(
            id="dat-1",
            prompt="Is data classified, and are model inputs limited to what each purpose needs?",
            weight=2,
            gate=True,
            evidence="Classification policy, data-flow diagram and a minimisation review per use case.",
            action="Classify the data each use case touches and remove any field the stated purpose does not need.",
        ),
        Question(
            id="dat-2",
            prompt="Are retention and deletion rules defined and enforced for prompts, traces and memories?",
            weight=2,
            gate=False,
            evidence="Retention schedule per store and a deletion job or runbook with its last test run.",
            action="Write a retention schedule for prompts, traces and memories, and test one deletion end to end.",
        ),
        Question(
            id="dat-3",
            prompt="Is sensitive content redacted before logs or traces are stored?",
            weight=1,
            gate=False,
            evidence="Redaction rules applied in the telemetry pipeline and a sample of redacted spans.",
            action="Add redaction at the telemetry boundary and check a sample of stored spans for personal data.",
        ),
    ),
)
