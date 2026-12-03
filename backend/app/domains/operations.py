"""Operations domain: observability, failure handling, release control and recovery."""

from ..model import Domain, Question

DOMAIN = Domain(
    key="operations",
    title="Operations",
    weight=20,
    owner="Platform operator",
    purpose="Whether the service can be run, observed, rolled back and recovered without its builders present.",
    questions=(
        Question(
            id="ops-1",
            prompt="Are health, readiness and metrics exposed, monitored, and wired to alerts?",
            weight=2,
            gate=False,
            evidence="Health endpoints, dashboard links and the alert rules with their owners.",
            action="Expose liveness, readiness and metrics, then add alerts for readiness failures and error-rate spikes.",
        ),
        Question(
            id="ops-2",
            prompt="Do all side effects have deadlines, bounded retries and idempotency keys?",
            weight=2,
            gate=False,
            evidence="Timeout and retry settings per dependency and the idempotency design for each write.",
            action="Set a deadline and a bounded retry count per dependency and require an idempotency key on every write.",
        ),
        Question(
            id="ops-3",
            prompt="Is there a tested rollback and incident runbook with a named owner?",
            weight=2,
            gate=False,
            evidence="Runbook with rollback steps, the owner's name and the date of the last rehearsal.",
            action="Write a rollback and incident runbook with a named owner and rehearse it once before go-live.",
        ),
        Question(
            id="ops-4",
            prompt="Are configuration and API contracts versioned and released through a controlled process?",
            weight=1,
            gate=False,
            evidence="Versioned OpenAPI contract and a release record that links each version to its change.",
            action="Version the API contract and configuration together and require a recorded review for each release.",
        ),
    ),
)
