"""Security domain: identity, tenant isolation, untrusted input handling and threat review."""

from ..model import Domain, Question

DOMAIN = Domain(
    key="security",
    title="Security",
    weight=25,
    owner="Security reviewer",
    purpose="Whether agents act only within granted privileges, respect tenant boundaries and treat untrusted content as data.",
    questions=(
        Question(
            id="sec-1",
            prompt="Are agent and service identities least-privilege, with deny-by-default tool gating?",
            weight=3,
            gate=True,
            evidence="Identity inventory, tool allowlist per agent and a test showing an unlisted tool is refused.",
            action="Issue one identity per agent, grant an explicit tool allowlist and test that unlisted tools are denied.",
        ),
        Question(
            id="sec-2",
            prompt="Is tenant isolation enforced at the final enforcement point and tested with cross-tenant attempts?",
            weight=3,
            gate=True,
            evidence="Authorisation design at the data-access layer and passing cross-tenant negative tests.",
            action="Enforce tenant scope at the data-access layer, never from model output, and add cross-tenant negative tests.",
        ),
        Question(
            id="sec-3",
            prompt="Are retrieved content and tool metadata handled as untrusted data and mapped to OWASP LLM Top 10 controls?",
            weight=2,
            gate=False,
            evidence="Control mapping to the OWASP LLM Top 10 and adversarial test results for prompt injection.",
            action="Map each control to the OWASP LLM Top 10 and run prompt-injection tests on each untrusted source.",
        ),
        Question(
            id="sec-4",
            prompt="Is a threat model reviewed for spoofing, tampering, repudiation, disclosure, DoS and elevation?",
            weight=2,
            gate=False,
            evidence="Threat model document with residual risks and a named reviewer and review date.",
            action="Complete a STRIDE threat model per use case, record residual risks and schedule a re-review.",
        ),
    ),
)
