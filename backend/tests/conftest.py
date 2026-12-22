import asyncio
from datetime import datetime, timezone
import os
import tempfile
import uuid

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event

# SQLite by default, one file per test process. TEST_DATABASE_URL runs the same suite on PostgreSQL
# (the schema is dropped and recreated, so point it at a throw-away database only).
# With pytest -n, worker gw0 uses "<database>_gw0" and so on; create those databases first.
_tmp_db = None
if os.environ.get("TEST_DATABASE_URL"):
    _worker = os.environ.get("PYTEST_XDIST_WORKER")
    os.environ["DATABASE_URL"] = os.environ["TEST_DATABASE_URL"] + (f"_{_worker}" if _worker else "")
else:
    _tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    _tmp_db.close()
    os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_tmp_db.name}"
os.environ["ENVIRONMENT"] = "test"
os.environ["USER_REQUESTS_PER_MINUTE"] = "0"  # one test user may send hundreds of requests in a second
os.environ["MARKET_CACHE_SECONDS"] = "0"  # tests write and read within the same second
os.environ["UPLOAD_DIR"] = tempfile.mkdtemp(prefix="kf-test-uploads-")

from app.core import clock  # noqa: E402
from app.core.database import AsyncSessionLocal, Base, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.services.seed import seed_initial_data  # noqa: E402

if _tmp_db is not None:
    @event.listens_for(engine.sync_engine, "connect")
    def _no_fsync(dbapi_connection, _record):
        """The file is thrown away after the run, so it does not need to survive a power cut."""
        dbapi_connection.execute("PRAGMA synchronous=OFF")


# 19 December 2026, 10:00 in Phnom Penh: before the Appendix I harvest window.
T0 = datetime(2026, 12, 19, 3, 0, tzinfo=timezone.utc)
clock.freeze(T0)


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(autouse=True)
def reset_clock():
    clock.freeze(T0)
    yield
    clock.freeze(T0)


@pytest_asyncio.fixture(scope="session", autouse=True)
async def setup_database():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncSessionLocal() as db:
        await seed_initial_data(db)
    yield
    await engine.dispose()
    if _tmp_db is not None:
        try:
            os.unlink(_tmp_db.name)
        except OSError:
            pass


@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


async def login_as(client: AsyncClient, username: str, password: str) -> str:
    resp = await client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()["data"]["access_token"]


def new_key() -> str:
    return uuid.uuid4().hex
