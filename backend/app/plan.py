"""Adoption plan: gaps become dated, owned actions. Export as Markdown or JSON.

The plan is derived only from gaps and domain owners. It makes no claim about outcomes, costs or timelines
beyond the phase windows below, which are planning windows, not commitments.
"""

import re
from dataclasses import asdict, dataclass

from .gaps import Gap
from .model import Domain

PHASES: dict[str, tuple[str, str]] = {
    "P1": ("Phase 1", "Days 0-30"),
    "P2": ("Phase 2", "Days 31-60"),
    "P3": ("Phase 3", "Days 61-90"),
    "SUSTAIN": ("Sustain", "Ongoing"),
}
DISCLAIMER = (
    "Illustrative planning output from the P49 readiness rules. It is not a certification, a benchmark, "
    "an audit opinion or a claim of measured outcomes."
)
_MD_SPECIAL = re.compile(r"([\\`*_{}\[\]#<>|~])")


@dataclass(frozen=True)
class PlanItem:
    priority: str
    phase: str
    window: str
    domain_key: str
    owner: str
    question_id: str | None
    action: str
    evidence: str

    def as_dict(self) -> dict:
        return asdict(self)


def escape_markdown(text: str) -> str:
    """Neutralise Markdown and HTML in user-supplied text. Newlines collapse so a cell cannot break a table."""
    return _MD_SPECIAL.sub(r"\\\1", " ".join(text.split()))


def build_plan(domains: tuple[Domain, ...], gaps: list[Gap]) -> list[PlanItem]:
    if not gaps:
        return [
            PlanItem(
                priority="SUSTAIN",
                phase=PHASES["SUSTAIN"][0],
                window=PHASES["SUSTAIN"][1],
                domain_key=domain.key,
                owner=domain.owner,
                question_id=None,
                action=f"Sustain {domain.title.lower()}: refresh evidence and re-check at every review cycle.",
                evidence="Dated evidence for each question in this domain.",
            )
            for domain in domains
        ]
    return [
        PlanItem(
            priority=gap.priority,
            phase=PHASES[gap.priority][0],
            window=PHASES[gap.priority][1],
            domain_key=gap.domain_key,
            owner=gap.owner,
            question_id=gap.question_id,
            action=gap.action,
            evidence=gap.evidence,
        )
        for gap in gaps
    ]


def render_markdown(name: str, purpose: str, assessment_id: str, overall: str, band: str, readiness: str,
                    gate_failures: list[str], plan: list[dict]) -> str:
    lines = [
        f"# Adoption plan: {escape_markdown(name)}",
        "",
        f"> {DISCLAIMER}",
        "",
        f"- Assessment ID: `{assessment_id}`",
        f"- Purpose: {escape_markdown(purpose)}",
        f"- Overall score: {overall} / 100 ({band})",
        f"- Readiness: {readiness}",
        f"- Gate failures: {', '.join(gate_failures) if gate_failures else 'none'}",
        "",
    ]
    for priority in ("P1", "P2", "P3", "SUSTAIN"):
        items = [item for item in plan if item["priority"] == priority]
        if not items:
            continue
        lines += [f"## {items[0]['phase']} ({items[0]['window']})", "",
                  "| Question | Domain | Owner | Action | Evidence to produce |", "| --- | --- | --- | --- | --- |"]
        for item in items:
            question = escape_markdown(item["question_id"] or "-")
            lines.append(
                f"| {question} | {escape_markdown(item['domain_key'])} | {escape_markdown(item['owner'])} | "
                f"{escape_markdown(item['action'])} | {escape_markdown(item['evidence'])} |"
            )
        lines.append("")
    return "\n".join(lines)
