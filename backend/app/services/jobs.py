"""Service worker (SRS role SERVICE_WORKER). Every job is idempotent and may run in several processes.

Deadlines never depend on this worker: commands evaluate expiry themselves. It only writes the result down.
"""
from datetime import datetime, timezone
from decimal import Decimal
import logging
from typing import Any, Awaitable, Callable

from sqlalchemy import func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import clock
from app.core.database import AsyncSessionLocal, engine
from app.models.access import Organization, Verification
from app.models.auth import BackgroundJobRun
from app.models.contract import Agreement
from app.models.farming import Certification, Farm, Season
from app.models.finance import Intent, Payment
from app.models.harvest import Forecast, Readiness, SupplyPool
from app.models.market import Listing
from app.models.search_copy import refresh as refresh_search_copy
from app.models.trade import Auction, Counter, Offer, Order, Reservation
from app.services import alerts, capacity, reconcile, retention
from app.services.common import record_audit_log

logger = logging.getLogger("app.worker")


async def _log(db: AsyncSession, action: str, row: Any, reason: str) -> None:
    await db.flush()
    await record_audit_log(db, user_id=None, role_code="SERVICE_WORKER", client_ip=None, endpoint="worker", action=action, entity_type=type(row).__name__,
                           entity_id=str(row.id), new_values={"status": getattr(row, "status", None)}, reason=reason)


async def expire_holds(db: AsyncSession) -> str:
    """FR-062"""
    due = (await db.execute(select(Reservation.pool_id, func.count()).where(Reservation.status == "HELD", Reservation.expires_at <= clock.now()).group_by(Reservation.pool_id))).all()
    n = 0
    for pool_id, count in sorted(due, key=lambda x: x[0]):
        pool = await capacity.lock_pool(db, pool_id)
        await capacity.reassess(db, pool)
        await db.commit()
        n += count
    return f"{n} holds expired" if n else ""


async def expire_offers(db: AsyncSession) -> str:
    last = select(func.max(Counter.revision)).where(Counter.offer_id == Offer.id).correlate(Offer).scalar_subquery()
    rows = (await db.execute(select(Offer).join(Counter, (Counter.offer_id == Offer.id) & (Counter.revision == last)).where(Offer.status == "SUBMITTED", Counter.expires_at <= clock.now()).with_for_update(of=Offer, skip_locked=True))).scalars().all()
    for o in rows:
        o.status = "EXPIRED"
        await _log(db, "EXPIRE", o, "Latest terms expired")
    return f"{len(rows)} offers expired" if rows else ""


async def expire_listings(db: AsyncSession) -> str:
    rows = (await db.execute(select(Listing).where(Listing.status == "PUBLISHED", Listing.expires_at <= clock.now()).with_for_update(skip_locked=True))).scalars().all()
    for r in rows:
        r.status = "EXPIRED"
        await _log(db, "EXPIRE", r, "Expiry reached")
    return f"{len(rows)} listings expired" if rows else ""


async def expire_verifications(db: AsyncSession) -> str:
    """The seller badge ends with its evidence (FR-008)."""
    rows = (await db.execute(select(Verification).where(Verification.status == "APPROVED", Verification.expires_on < clock.today()).with_for_update(skip_locked=True))).scalars().all()
    for v in rows:
        v.status = "EXPIRED"
        await _log(db, "EXPIRE", v, "Evidence expired")
        other = (await db.execute(select(Verification.id).where(Verification.organization_id == v.organization_id, Verification.status == "APPROVED"))).first()
        if not other:
            await db.execute(update(Organization).where(Organization.id == v.organization_id).values(verified_at=None).execution_options(synchronize_session=False))
            await db.execute(update(Farm).where(Farm.organization_id == v.organization_id).values(verified=False).execution_options(synchronize_session=False))
            await alerts.queue(db, await alerts.members(db, v.organization_id), kind="VERIFICATION", title=f"Verification {v.doc_no} expired", message="Submit new evidence to publish again.", entity=v, key=f"verification-expired:{v.id}")
    return f"{len(rows)} verifications expired" if rows else ""


async def expire_certifications(db: AsyncSession) -> str:
    """SEC-13: a badge never outlives its certificate. The badge itself checks the date too."""
    rows = (await db.execute(select(Certification).where(Certification.status == "APPROVED", Certification.valid_until < clock.today()).with_for_update(skip_locked=True))).scalars().all()
    for c in rows:
        c.status = "EXPIRED"
        await _log(db, "EXPIRE", c, "Certificate expired")
        await alerts.queue(db, [c.submitted_by], kind="CERTIFICATION", title=f"Certificate {c.certificate_no} expired", message="Submit the new certificate to show the badge again.", href=f"/far/certifications?open={c.id}", entity=c, key=f"certification-expired:{c.id}")
    return f"{len(rows)} certificates expired" if rows else ""


async def close_auctions(db: AsyncSession) -> str:
    """FR-056: close at the declared instant and tell the seller to award."""
    from app.api.v1.negotiation import close_auction_now

    rows = (await db.execute(select(Auction).where(Auction.status == "OPEN", Auction.closes_at <= clock.now()).with_for_update(skip_locked=True))).scalars().all()
    for x in rows:
        await close_auction_now(db, x)
        await _log(db, "CLOSE", x, "Closing time reached")
        seller = (await db.execute(select(Listing.seller_id).where(Listing.id == x.listing_id))).scalar_one()
        await alerts.queue(db, await alerts.members(db, seller), kind="AUCTION", title=f"Auction {x.doc_no} closed", message="Award the winning bid." if x.status == "CLOSED" else "No bid met the reserve.",
                           href=f"/neg/auctions?open={x.id}", entity=x, key=f"auction-closed:{x.id}")
    return f"{len(rows)} auctions closed" if rows else ""


async def expire_agreements(db: AsyncSession) -> str:
    """A signed agreement without its deposit lapses; the order stays open for a new one."""
    rows = (await db.execute(select(Agreement).where(Agreement.status == "SIGNED", Agreement.expires_at <= clock.now()).with_for_update(skip_locked=True))).scalars().all()
    for g in rows:
        g.status = "EXPIRED"
        await _log(db, "EXPIRE", g, "Deposit not received in time")
        o = (await db.execute(select(Order).where(Order.id == g.order_id))).scalar_one()
        await alerts.queue(db, await alerts.members(db, o.buyer_id, o.seller_id), kind="AGREEMENT", title=f"{g.doc_no} expired", message="The deposit did not arrive in time.", href=f"/agr/agreements?open={g.id}", entity=g, key=f"agreement-expired:{g.id}")
    return f"{len(rows)} agreements expired" if rows else ""


async def expire_intents(db: AsyncSession) -> str:
    """FR-105: a request with a recorded but unconfirmed receipt stays open for finance."""
    claimed = select(Payment.id).where(Payment.intent_id == Intent.id, Payment.confirmed_at.is_(None)).correlate(Intent).exists()
    rows = (await db.execute(select(Intent).where(Intent.status == "PENDING", Intent.expires_at <= clock.now(), ~claimed).with_for_update(skip_locked=True))).scalars().all()
    for i in rows:
        i.status = "EXPIRED"
        await _log(db, "EXPIRE", i, "No transfer before the deadline")
    return f"{len(rows)} payment requests expired" if rows else ""


async def prompt_stale_forecasts(db: AsyncSession) -> str:
    """The window opened without a confirmation: ask the grower. Buyers get nothing (FR-031)."""
    ready = select(Readiness.id).where(Readiness.forecast_id == Forecast.id, Readiness.confirmed_at.is_not(None), Readiness.withdrawn_at.is_(None)).correlate(Forecast).exists()
    rows = (await db.execute(
        select(Forecast, Season).join(Season, Season.id == Forecast.season_id).join(SupplyPool, SupplyPool.season_id == Season.id)
        .where(Forecast.status == "PUBLISHED", Forecast.start_on <= clock.today(), SupplyPool.phase != "FINAL", Season.status != "CLOSED", ~ready))).all()
    n = 0
    for f, s in rows:
        n += await alerts.queue(db, [s.owner_id], kind="READINESS_PROMPT", title=f"{s.doc_no}: is the harvest ready?", message="The window has opened. Confirm readiness or revise the forecast.",
                                href=f"/hvt/forecasts?open={f.id}", entity=f, key=f"ready-prompt:{f.id}")
    return f"{n} growers prompted" if n else ""


async def dispatch_alerts(db: AsyncSession) -> str:
    """NFR-06: empties the queue in one run, however many buyers one harvest change concerns."""
    n = 0
    while batch := await alerts.dispatch_due(db):
        n += batch
        await db.commit()
    return f"{n} alerts delivered" if n else ""


async def send_chat_copies(db: AsyncSession) -> str:
    done = await alerts.send_deliveries(db)
    return f"Chat copies: {done}" if done else ""


async def reconcile_pools(db: AsyncSession) -> str:
    """Once per local day: rebuild claims from holds and orders."""
    midnight = datetime.combine(clock.today(), datetime.min.time(), tzinfo=clock.LOCAL_TZ).astimezone(timezone.utc)
    if (await db.execute(select(BackgroundJobRun.id).where(BackgroundJobRun.job_name == "reconcile_pools", BackgroundJobRun.ran_at >= midnight))).first():
        return ""
    await db.execute(refresh_search_copy())
    total = (await db.execute(select(func.count(SupplyPool.id)))).scalar_one()
    bad = []
    for pid in await capacity.drifted_pools(db):
        diff = await capacity.reconcile(db, pid)
        if diff:
            bad.append(diff)
            await reconcile.record(db, "POOL", pid, diff["pool"], "kg", *(sum(Decimal(diff[k].split(" / ")[i]) for k in ("held", "committed")) for i in (1, 0)), f"Pool frozen. Held {diff['held']}, committed {diff['committed']} (stored / rebuilt)")
        await db.commit()
    return f"{total} pools checked, {len(bad)} frozen for difference {bad or ''}".strip()


async def reconcile_ledgers(db: AsyncSession) -> str:
    """Once per local day: lot weights against movements, receipts against applied amounts (SRS 10.3.1)."""
    midnight = datetime.combine(clock.today(), datetime.min.time(), tzinfo=clock.LOCAL_TZ).astimezone(timezone.utc)
    if (await db.execute(select(BackgroundJobRun.id).where(BackgroundJobRun.job_name == "reconcile_ledgers", BackgroundJobRun.ran_at >= midnight))).first():
        return ""
    found, fresh = await reconcile.run(db)
    return f"{found} differences, {fresh} new"


async def clean_up(db: AsyncSession) -> str:
    """SEC-23, once per local day: old records with a set period, never those of an open case."""
    midnight = datetime.combine(clock.today(), datetime.min.time(), tzinfo=clock.LOCAL_TZ).astimezone(timezone.utc)
    if (await db.execute(select(BackgroundJobRun.id).where(BackgroundJobRun.job_name == "clean_up", BackgroundJobRun.ran_at >= midnight))).first():
        return ""
    if not any((await retention.periods(db)).values()):
        return ""
    return await retention.run(db)


JOBS: tuple[Callable[[AsyncSession], Awaitable[str]], ...] = (
    expire_holds, expire_offers, expire_listings, expire_verifications, expire_certifications, close_auctions, expire_agreements, expire_intents, prompt_stale_forecasts, reconcile_pools, reconcile_ledgers, clean_up, dispatch_alerts, send_chat_copies,
)


async def run_jobs() -> dict[str, str]:
    """Only one web process works through the jobs at a time; the others skip this round."""
    if engine.dialect.name != "postgresql":
        return await _run_all()
    async with engine.connect() as gate:
        if not (await gate.execute(text("SELECT pg_try_advisory_lock(7212)"))).scalar():
            return {}
        await gate.commit()  # the lock belongs to the connection, so no transaction stays open
        try:
            return await _run_all()
        finally:
            await gate.execute(text("SELECT pg_advisory_unlock(7212)"))


async def _run_all() -> dict[str, str]:
    """One transaction per job; a failing job does not stop the others."""
    done: dict[str, str] = {}
    for job in JOBS:
        async with AsyncSessionLocal() as db:
            try:
                summary = await job(db)
                if summary:
                    db.add(BackgroundJobRun(job_name=job.__name__, summary=summary, ran_at=clock.now()))
                    done[job.__name__] = summary
                await db.commit()
            except Exception as exc:
                await db.rollback()
                logger.exception("Job %s failed", job.__name__)
                db.add(BackgroundJobRun(job_name=job.__name__, status="FAILED", summary=str(exc)[:500], ran_at=clock.now()))
                await db.commit()
                done[job.__name__] = "FAILED"
    return done
