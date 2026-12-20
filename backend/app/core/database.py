from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import event
from sqlalchemy.pool import NullPool

from app.core.config import get_settings

settings = get_settings()

connect_args = {}
# Each test runs in its own event loop, and asyncpg connections cannot move between loops.
pool_args = {"poolclass": NullPool} if settings.ENVIRONMENT == "test" else {"pool_pre_ping": True}
if settings.DATABASE_URL.startswith("postgresql") and settings.ENVIRONMENT != "test":
    share = max(4, min(30, settings.DB_CONNECTIONS // max(1, settings.WEB_PROCESSES)))
    pool_args |= {"pool_size": share // 2, "max_overflow": share - share // 2}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}
elif settings.DATABASE_URL.startswith("postgresql+asyncpg"):
    # Many short queries at the same time: compiling or spreading one over several cores costs more than it saves,
    # and on an SSD an index lookup is nearly as cheap as reading in sequence.
    connect_args = {"server_settings": {"jit": "off", "max_parallel_workers_per_gather": "0", "random_page_cost": "1.1"}}

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,
    future=True,
    connect_args=connect_args,
    **pool_args,
)

# Enable SQLite foreign keys for local dev/tests to match PostgreSQL strict FK behavior
if settings.DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine.sync_engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
