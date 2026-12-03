-- Reference DDL for the assessments table. The API also runs the same definition on start (store.metadata).
-- Applied once by the Postgres container through /docker-entrypoint-initdb.d.
CREATE TABLE IF NOT EXISTS assessments (
    id                VARCHAR(36)  PRIMARY KEY,
    tenant_id         VARCHAR(64)  NOT NULL,
    caller_id         VARCHAR(64)  NOT NULL,
    name              VARCHAR(120) NOT NULL,
    purpose           VARCHAR(240) NOT NULL,
    idempotency_key   VARCHAR(128),
    payload_hash      VARCHAR(64)  NOT NULL,
    answers           JSON         NOT NULL,
    result            JSON         NOT NULL,
    created_at        VARCHAR(40)  NOT NULL,
    request_id        VARCHAR(64)  NOT NULL,
    schema_version    INTEGER      NOT NULL DEFAULT 1,
    CONSTRAINT uq_assessments_tenant_key UNIQUE (tenant_id, idempotency_key)
);
CREATE INDEX IF NOT EXISTS ix_assessments_tenant_created ON assessments (tenant_id, created_at);
