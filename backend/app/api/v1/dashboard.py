from datetime import timedelta
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import clock
from app.core.database import get_db
from app.core.memo import remember
from app.core.deps import CurrentUser, require_permission
from app.models.access import Organization, Verification
from app.models.auth import AuditLog, User
from app.models.farming import Crop, Farm, Season
from app.models.contract import Acceptance, Agreement
from app.models.finance import Invoice, Payment, Refund
from app.models.fulfilment import Dispute, Inspection, Shipment
from app.models.harvest import Forecast, Shortfall, SupplyPool
from app.models.market import Listing, PriceSample
from app.models.oversight import Complaint
from app.models.trade import COMMITTED_ORDER_STATES, Order, OrderLine, Reservation
from app.schemas.common import ok
from app.services.capacity import my_farm_ids, my_season_ids
from app.services.resource import jsonable

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


def _period_start(period: str):
    now = clock.now()
    if period == "TODAY":
        return now.replace(hour=0, minute=0, second=0, microsecond=0)
    if period == "7D":
        return now - timedelta(days=7)
    if period == "MTD":
        return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)


@router.get("/summary")
async def dashboard_summary(
    period: str = Query(default="YTD", pattern="^(TODAY|7D|MTD|YTD)$"),
    current_user: CurrentUser = Depends(require_permission("dashboard", "view")),
    db: AsyncSession = Depends(get_db),
):
    """KPI cards for the selected organization. Staff see market totals inside the modules they are granted."""
    cu, org = current_user, current_user.org_id
    since = _period_start(period)
    kpis: list[dict[str, Any]] = []

    async def one(stmt: Any) -> Decimal:
        return Decimal(str((await db.execute(stmt)).scalar() or 0))

    def card(key: str, label: str, value: Any, href: str, fmt: str = "number") -> None:
        kpis.append({"key": key, "label": label, "value": float(value), "format": fmt, "href": href})

    def can(module: str) -> bool:
        return cu.has_permission(module, "view")

    if org is not None and can("forecasts"):
        pools = (await db.execute(select(SupplyPool).where(SupplyPool.season_id.in_(my_season_ids(org))))).scalars().all()
        if pools:
            card("available_kg", "Available to sell", sum((Decimal(0) if p.frozen else p.available for p in pools), Decimal(0)), "/hvt/supply-pools", "kg")
            card("at_risk_kg", "Promised but at risk", sum((p.at_risk for p in pools), Decimal(0)), "/hvt/shortfalls", "kg")
    if org is not None and can("orders"):
        mine = or_(Order.buyer_id == org, Order.seller_id == org)
        card("active_orders", "Active orders", await one(select(func.count(Order.id)).where(mine, Order.status.in_(COMMITTED_ORDER_STATES))), "/res/orders")
        card("committed_kg", "Committed quantity", await one(select(func.sum(OrderLine.qty)).join(Order, Order.id == OrderLine.order_id).where(mine, Order.status.in_(COMMITTED_ORDER_STATES), OrderLine.state == "CURRENT")), "/res/workspace", "kg")
        card("live_holds", "Holds to act on", await one(select(func.count(Reservation.id)).where(or_(Reservation.buyer_id == org, Reservation.seller_id == org), or_(Reservation.status == "CONFIRMED", (Reservation.status == "HELD") & (Reservation.expires_at > clock.now())))), "/res/reservations")
        card("open_shortfalls", "Open shortfall reviews", await one(select(func.count(Shortfall.id)).join(Order, Order.id == Shortfall.order_id).where(mine, Shortfall.status != "RESOLVED")), "/hvt/shortfalls")
    if org is not None:
        mine = or_(Order.buyer_id == org, Order.seller_id == org)
        if can("agreements"):
            signed = select(Acceptance.agreement_id).where(Acceptance.party_id == org, Acceptance.withdrawn_at.is_(None), Acceptance.revision == Agreement.revision, Acceptance.agreement_id == Agreement.id)
            card("to_sign", "Agreements to sign", await one(select(func.count(Agreement.id)).join(Order, Order.id == Agreement.order_id).where(mine, Agreement.status == "SUBMITTED", ~signed.exists())), "/agr/agreements?status=SUBMITTED")
        if can("logistics"):
            card("deliveries", "Deliveries under way", await one(select(func.count(Shipment.id)).join(Order, Order.id == Shipment.order_id).where(mine, Shipment.status == "DISPATCHED")), "/log/shipments?status=DISPATCHED")
        if can("settlement"):
            card("unpaid_invoices", "Invoices to settle", await one(select(func.count(Invoice.id)).join(Order, Order.id == Invoice.order_id).where(mine, Invoice.status == "ISSUED", Invoice.due > Invoice.paid)), "/pay/invoices?status=ISSUED")
    if cu.is_staff:
        if can("settlement"):
            card("payments_to_check", "Transfers to check", await one(select(func.count(Payment.id)).where(or_(Payment.confirmed_at.is_(None), Payment.result.in_(("REVIEW", "MISMATCH")) & Payment.resolution.is_(None)))), "/pay/payments")
            card("refunds_open", "Refunds to pay", await one(select(func.count(Refund.id)).where(Refund.status.not_in(("PAID", "FAILED")))), "/pay/refunds")
        if can("logistics") and cu.role_code != "SERVICE_WORKER":
            card("shipments_open", "Shipments under way", await one(select(func.count(Shipment.id)).where(Shipment.status.in_(("PLANNED", "DISPATCHED", "FAILED")))), "/log/shipments")
        if can("grading"):
            card("inspections_open", "Inspections in progress", await one(select(func.count(Inspection.id)).where(Inspection.status != "FINALIZED")), "/qlt/inspections")
            card("disputes_open", "Open disputes", await one(select(func.count(Dispute.id)).where(Dispute.status != "RESOLVED")), "/qlt/disputes")
        if can("reputation"):
            card("complaints_open", "Open complaints", await one(select(func.count(Complaint.id)).where(Complaint.status != "CLOSED", *([Complaint.owner_id == cu.id] if cu.role_code == "MARKETPLACE_MODERATOR" else []))), "/rat/complaints")
        if can("users"):
            card("pending_verifications", "Verifications to review", await one(select(func.count(Verification.id)).where(Verification.status == "SUBMITTED")), "/iam/verifications")
            card("organizations", "Active organizations", await one(select(func.count(Organization.id)).where(Organization.active.is_(True))), "/iam/organizations")
            card("active_users", "Active users", await one(select(func.count(User.id)).where(User.is_active.is_(True))), "/iam/users")
        if can("demand"):
            card("pending_samples", "Price samples to review", await one(select(func.count(PriceSample.id)).where(PriceSample.review_state == "SUBMITTED")), "/src/price-samples")
        if can("listings"):
            card("published_listings", "Published listings", await one(select(func.count(Listing.id)).where(Listing.status == "PUBLISHED")), "/mkt/listings")
        if can("orders"):
            card("market_orders", "Orders in progress", await one(select(func.count(Order.id)).where(Order.status.in_(COMMITTED_ORDER_STATES))), "/res/orders")

    # Expected harvest by month (current forecasts that the caller may see)
    series: list[dict[str, Any]] = []
    if can("forecasts"):
        # The database adds up each day; only those day totals travel here (at most a few hundred).
        daily = (select(Forecast.start_on, func.sum(Forecast.estimate)).join(Season, Season.id == Forecast.season_id).join(Farm, Farm.id == Season.farm_id)
                 .where(Forecast.status == "PUBLISHED", Forecast.end_on >= clock.today()).group_by(Forecast.start_on))

        async def market() -> list[Any]:
            return [tuple(r) for r in (await db.execute(daily.where(Farm.published_at.is_not(None)))).all()]

        own = (await db.execute(daily.where(Farm.published_at.is_(None), Farm.id.in_(my_farm_ids(org))))).all() if org is not None else []
        rows = sorted([*await remember(("harvest", clock.today()), market), *own], key=lambda r: r[0])
        months: dict[str, Decimal] = {}
        for d, q in rows:
            months[d.strftime("%b %Y")] = months.get(d.strftime("%b %Y"), Decimal(0)) + Decimal(str(q))
        series = [{"label": k, "expected_kg": float(v)} for k, v in months.items()]

    # Dual-series financial/volume trend & crop mix for Recharts executive cards
    revenue_series: list[dict[str, Any]] = []
    if can("settlement") or can("orders"):
        inv_rows = (
            await db.execute(
                select(Invoice.created_at, Invoice.due, Invoice.paid)
                .where(Invoice.created_at >= since)
                .order_by(Invoice.created_at.asc())
                .limit(500)
            )
        ).all()
        buckets: dict[str, dict[str, Decimal]] = {}
        fmt_key = "%d %b" if period in ("TODAY", "7D", "MTD") else "%b %Y"
        for dt, due, paid in inv_rows:
            k = dt.strftime(fmt_key)
            b = buckets.setdefault(k, {"invoiced": Decimal(0), "collected": Decimal(0)})
            b["invoiced"] += Decimal(str(due or 0))
            b["collected"] += Decimal(str(paid or 0))
        revenue_series = [
            {"label": k, "invoiced_usd": float(v["invoiced"]), "collected_usd": float(v["collected"])}
            for k, v in buckets.items()
        ]

    mix: list[dict[str, Any]] = []
    if can("listings"):
        crop_mix_rows = (
            await db.execute(
                select(Crop.name_en, func.count(Listing.id))
                .join(Crop, Crop.id == Listing.crop_id)
                .where(Listing.status == "PUBLISHED")
                .group_by(Crop.name_en)
                .order_by(func.count(Listing.id).desc())
                .limit(5)
            )
        ).all()
        mix = [{"name": str(name), "value": int(cnt)} for name, cnt in crop_mix_rows]

    # Own actions only. The full audit trail belongs to administrators.
    stmt = select(AuditLog).order_by(AuditLog.created_at.desc()).limit(10)
    if cu.role_code != "SUPER_ADMIN":
        stmt = stmt.where(AuditLog.user_id == cu.id)
    recent = (await db.execute(stmt)).scalars().all()
    return ok(
        {
            "period": period,
            "kpis": kpis,
            "series": series,
            "revenue_series": revenue_series,
            "mix": mix,
            "recent_activity": [
                {"action": a.action, "entity_type": a.entity_type, "entity_id": a.entity_id, "created_at": jsonable(a.created_at)}
                for a in recent
            ],
        }
    )
