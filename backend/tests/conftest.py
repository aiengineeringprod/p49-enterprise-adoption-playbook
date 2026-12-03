"""Shared fixtures. Keys here are test constants, never real credentials."""

import os

import httpx
import pytest

from app.config import Settings
from app.contracts import Principal
from app.main import create_app
from app.repository import MemoryRepository

ASSESSOR_KEY = "test-assessor-key-learning-lab-000000000001"
READER_KEY = "test-reader-key-learning-lab-0000000000002"
OTHER_ASSESSOR_KEY = "test-assessor-key-other-tenant-00000003"
ALL_KEYS = {
    ASSESSOR_KEY: Principal(tenant_id="learning-lab", caller_id="assessor-1", role="assessor"),
    READER_KEY: Principal(tenant_id="learning-lab", caller_id="reader-1", role="reader"),
    OTHER_ASSESSOR_KEY: Principal(tenant_id="other-tenant", caller_id="assessor-2", role="assessor"),
}


def make_settings(**overrides) -> Settings:
    values = {"database_url": "postgresql+asyncpg://unused", "auth_keys": ALL_KEYS}
    values.update(overrides)
    return Settings(**values)


def full_answers(level: int = 3) -> dict[str, int]:
    from app.evaluate import question_ids

    return {question_id: level for question_id in question_ids()}


@pytest.fixture
def settings() -> Settings:
    return make_settings()


@pytest.fixture
def repo() -> MemoryRepository:
    return MemoryRepository()


@pytest.fixture
def app(settings: Settings, repo: MemoryRepository):
    application = create_app(settings, repository=repo)
    application.state.settings = settings
    return application


@pytest.fixture
async def client(app):
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as http:
        yield http


def auth(key: str = ASSESSOR_KEY, **extra: str) -> dict[str, str]:
    return {"X-API-Key": key, **extra}


@pytest.fixture
def test_database_url() -> str | None:
    return os.getenv("TEST_DATABASE_URL")
