"""Persistence port for assessments, with an in-memory adapter for unit and API tests.

The SQL adapter lives in store.py. Both enforce one rule: a (tenant_id, idempotency_key) pair maps to at most one
assessment, so a retried write can never create a duplicate.
"""

from dataclasses import dataclass
from typing import Protocol


class IdempotencyCollision(Exception):
    """Raised by add() when another writer already stored the same (tenant, key)."""


@dataclass
class AssessmentRecord:
    id: str
    tenant_id: str
    caller_id: str
    name: str
    purpose: str
    idempotency_key: str | None
    payload_hash: str
    answers: dict[str, int]
    result: dict
    created_at: str
    request_id: str


class AssessmentRepository(Protocol):
    async def ping(self) -> bool: ...
    async def add(self, record: AssessmentRecord) -> None: ...
    async def get(self, tenant_id: str, assessment_id: str) -> AssessmentRecord | None: ...
    async def get_by_key(self, tenant_id: str, key: str) -> AssessmentRecord | None: ...
    async def list_for_tenant(self, tenant_id: str, limit: int) -> list[AssessmentRecord]: ...


class MemoryRepository:
    def __init__(self) -> None:
        self._rows: dict[str, AssessmentRecord] = {}

    async def ping(self) -> bool:
        return True

    async def add(self, record: AssessmentRecord) -> None:
        if record.idempotency_key and any(
            row.tenant_id == record.tenant_id and row.idempotency_key == record.idempotency_key
            for row in self._rows.values()
        ):
            raise IdempotencyCollision(record.idempotency_key)
        self._rows[record.id] = record

    async def get(self, tenant_id: str, assessment_id: str) -> AssessmentRecord | None:
        row = self._rows.get(assessment_id)
        return row if row and row.tenant_id == tenant_id else None

    async def get_by_key(self, tenant_id: str, key: str) -> AssessmentRecord | None:
        return next((row for row in self._rows.values() if row.tenant_id == tenant_id and row.idempotency_key == key),
                     None)

    async def list_for_tenant(self, tenant_id: str, limit: int) -> list[AssessmentRecord]:
        rows = [row for row in self._rows.values() if row.tenant_id == tenant_id]
        return sorted(rows, key=lambda row: (row.created_at, row.id), reverse=True)[:limit]
