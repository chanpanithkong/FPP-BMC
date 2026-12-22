import asyncio
from contextlib import asynccontextmanager
import logging
import uuid
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import auth, dashboard, notifications, settings as settings_router, users
# __MODULE_ROUTER_IMPORTS__  (add: from app.api.v1 import customers, invoices, ...)
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm.exc import StaleDataError

from app.api.v1 import access, agreements, certifications, channels, farming, governance, grading, harvest, logistics, lots, market, negotiation, orders, public, reputation, settlement, system, workspace
from app.core.config import get_settings
from app.core.idempotency import IdempotencyMiddleware
from app.core.database import AsyncSessionLocal, Base, engine
from app.core.exceptions import AppException
from app.services.jobs import run_jobs
from app.services.seed import seed_initial_data
import app.models  # noqa: F401  (registers every table on Base.metadata)

settings = get_settings()
logger = logging.getLogger("app.worker")


async def _housekeeping_loop() -> None:
    """Periodic background jobs (reminders, overdue checks, notification sweeps).

    Put SRS 'System job' workflows here (e.g. WF "After-Service reminders"). Keep each job
    idempotent and record a BackgroundJobRun row.
    """
    interval = max(30, int(settings.HOUSEKEEPING_INTERVAL_SECONDS))
    try:
        await asyncio.sleep(3)
        while True:
            try:
                await run_jobs()  # __HOUSEKEEPING_JOBS__
            except Exception as exc:  # pragma: no cover
                logger.warning("Background housekeeping iteration failed: %s", exc)
            await asyncio.sleep(interval)
    except asyncio.CancelledError:
        return


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Dev convenience: create tables on start-up. Production schema changes go through Alembic.
    # Several web processes start together: one prepares the database while the others wait for the lock.
    async with engine.connect() as gate:
        if engine.dialect.name == "postgresql":
            await gate.execute(text("SELECT pg_advisory_lock(7211)"))
        try:
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
            async with AsyncSessionLocal() as db:
                await seed_initial_data(db)
        finally:
            if engine.dialect.name == "postgresql":
                await gate.execute(text("SELECT pg_advisory_unlock(7211)"))

    worker_task = None
    if settings.ENABLE_BACKGROUND_WORKER and settings.ENVIRONMENT != "test":
        worker_task = asyncio.create_task(_housekeeping_loop())
    try:
        yield
    finally:
        if worker_task is not None:
            worker_task.cancel()
            try:
                await worker_task
            except asyncio.CancelledError:
                pass


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
    docs_url="/docs",
    lifespan=lifespan,
)

app.add_middleware(IdempotencyMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_origin_regex=None if settings.ENVIRONMENT == "production" else r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_request_id_header(request: Request, call_next):
    req_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    response = await call_next(request)
    response.headers["X-Request-ID"] = req_id
    return response


@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException):
    return JSONResponse(status_code=exc.status_code, content=exc.detail, headers=exc.headers)


@app.exception_handler(StaleDataError)
async def stale_handler(request: Request, exc: StaleDataError):
    return JSONResponse(status_code=412, content={"success": False, "error": {
        "code": "VERSION_CHANGED", "message": "This record changed at the same time. Reload and try again.",
        "message_km": "កំណត់ត្រានេះបានផ្លាស់ប្តូរក្នុងពេលតែមួយ។ សូមផ្ទុកឡើងវិញ។", "details": None}})


@app.exception_handler(IntegrityError)
async def integrity_handler(request: Request, exc: IntegrityError):
    logger.info("Integrity conflict on %s: %s", request.url.path, exc.orig)
    return JSONResponse(status_code=409, content={"success": False, "error": {
        "code": "DUPLICATE_RECORD", "message": "A record with the same key already exists, or a linked record is missing.",
        "message_km": "កំណត់ត្រាដូចគ្នាមានរួចហើយ ឬកំណត់ត្រាពាក់ព័ន្ធបាត់។", "details": None}})


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errs = [
        {
            "field": ".".join(str(x) for x in e.get("loc", [])),
            "message_en": e.get("msg", "Invalid input"),
            "message_km": "ទិន្នន័យបញ្ចូលមិនត្រឹមត្រូវ",
        }
        for e in exc.errors()
    ]
    return JSONResponse(
        status_code=422,
        content={"success": False, "error": {"code": "ERR_VALIDATION_FAILED", "message": "Input validation failed", "details": errs}},
    )


@app.get("/health/live")
async def health_live():
    return {"status": "live", "service": "kampufarm-backend"}


@app.get("/health/ready")
async def health_ready():
    return {"status": "ready", "version": settings.APP_VERSION}


api_routers = [
    auth.router,
    users.router,
    dashboard.router,
    notifications.router,
    settings_router.router,
    access.router,
    farming.router,
    certifications.router,
    harvest.router,
    market.router,
    negotiation.router,
    orders.router,
    workspace.router,
    agreements.router,
    lots.router,
    grading.router,
    logistics.router,
    settlement.router,
    reputation.router,
    channels.router,
    system.router,
    governance.router,
    public.router,
    # __MODULE_ROUTERS__
]
for r in api_routers:
    app.include_router(r, prefix=settings.API_V1_PREFIX)
