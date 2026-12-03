"""SQLAlchemy Core adapter for the assessment repository (PostgreSQL 16)."""

from sqlalchemy import JSON, Column, Index, Integer, MetaData, String, Table, UniqueConstraint, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncEngine

from .repository import AssessmentRecord, IdempotencyCollision

metadata = MetaData()
assessments = Table(
    "assessments",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(64), nullable=False),
    Column("caller_id", String(64), nullable=False),
    Column("name", String(120), nullable=False),
    Column("purpose", String(240), nullable=False),
    Column("idempotency_key", String(128), nullable=True),
    Column("payload_hash", String(64), nullable=False),
    Column("answers", JSON, nullable=False),
    Column("result", JSON, nullable=False),
    Column("created_at", String(40), nullable=False),
    Column("request_id", String(64), nullable=False),
    Column("schema_version", Integer, nullable=False, default=1),
    UniqueConstraint("tenant_id", "idempotency_key", name="uq_assessments_tenant_key"),
    Index("ix_assessments_tenant_created", "tenant_id", "created_at"),
)


def _to_record(row) -> AssessmentRecord:
    return AssessmentRecord(
        id=row.id, tenant_id=row.tenant_id, caller_id=row.caller_id, name=row.name, purpose=row.purpose,
        idempotency_key=row.idempotency_key, payload_hash=row.payload_hash, answers=row.answers,
        result=row.result, created_at=row.created_at, request_id=row.request_id,
    )


class SqlRepository:
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def ping(self) -> bool:
        async with self._engine.connect() as connection:
            await connection.exec_driver_sql("SELECT 1")
        return True

    async def add(self, record: AssessmentRecord) -> None:
        values = {
            "id": record.id, "tenant_id": record.tenant_id, "caller_id": record.caller_id, "name": record.name,
            "purpose": record.purpose, "idempotency_key": record.idempotency_key,
            "payload_hash": record.payload_hash, "answers": record.answers, "result": record.result,
            "created_at": record.created_at, "request_id": record.request_id,
        }
        try:
            async with self._engine.begin() as connection:
                await connection.execute(assessments.insert().values(**values))
        except IntegrityError as exc:
            raise IdempotencyCollision(record.idempotency_key or "") from exc

    async def get(self, tenant_id: str, assessment_id: str) -> AssessmentRecord | None:
        query = select(assessments).where(assessments.c.id == assessment_id, assessments.c.tenant_id == tenant_id)
        async with self._engine.connect() as connection:
            row = (await connection.execute(query)).first()
        return _to_record(row) if row else None

    async def get_by_key(self, tenant_id: str, key: str) -> AssessmentRecord | None:
        query = select(assessments).where(assessments.c.tenant_id == tenant_id,
                                          assessments.c.idempotency_key == key)
        async with self._engine.connect() as connection:
            row = (await connection.execute(query)).first()
        return _to_record(row) if row else None

    async def list_for_tenant(self, tenant_id: str, limit: int) -> list[AssessmentRecord]:
        query = (select(assessments).where(assessments.c.tenant_id == tenant_id)
                 .order_by(assessments.c.created_at.desc(), assessments.c.id.desc()).limit(limit))
        async with self._engine.connect() as connection:
            rows = (await connection.execute(query)).all()
        return [_to_record(row) for row in rows]
