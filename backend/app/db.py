"""Engine creation, schema initialisation and readiness probe."""

from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from .store import metadata


def create_engine_for(database_url: str) -> AsyncEngine:
    return create_async_engine(database_url, pool_size=5, max_overflow=5, pool_pre_ping=True, connect_args={"timeout": 3})


async def initialize_schema(engine: AsyncEngine) -> None:
    async with engine.begin() as connection:
        await connection.run_sync(metadata.create_all)
