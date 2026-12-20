"""Report catalogue (SRS "Report logic", RPT-01 to RPT-22) plus the trade comparison (FR-130) and the accounting journal (Appendix F).

A builder returns plain rows. The router stores them, so an export always matches the saved report (FR-136).
No report contains farm coordinates, phone numbers or other private contacts (FR-131).
"""
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal
from statistics import median
from typing import Any, Awaitable, Callable, Optional
import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import clock
from app.models.access import Organization, Verification
from app.models.auth import Notification, User
from app.models.contract import Agreement, Amendment, LotLink, Movement, Schedule
from app.models.farming import Crop, Farm, Plot, Season
from app.models.finance import Intent, Invoice, Payment, Refund
from app.models.fulfilment import Cargo, Decision, Dispute, Inspection, Proof, Shipment
from app.models.harvest import Forecast, Lot, Readiness, Shortfall, SupplyPool
from app.models.kf_base import ZERO
from app.models.market import BuyerRequest, Listing, PriceSample
from app.models.oversight import Delivery, Review
from app.models.trade import Auction, Bid, Order, OrderLine, Reservation
from app.services.prices import per_kg

D = Decimal


@dataclass
class Run:
    db: AsyncSession
    start: Optional[date]
    cutoff: datetime
    org: Optional[uuid.UUID] = None
    crop: Optional[uuid.UUID] = None

    @property
    def today(self) -> date:
        return self.cutoff.astimezone(clock.LOCAL_TZ).date()

    def during(self, column: Any) -> list[Any]:
        """Records of the period, never later than the cutoff."""
        w = [column <= self.cutoff]
        if self.start:
            w.append(column >= datetime(self.start.year, self.start.month, self.start.day, tzinfo=clock.LOCAL_TZ))
        return w

    def party(self, o: Any = Order) -> list[Any]:
        return [or_(o.buyer_id == self.org, o.seller_id == self.org)] if self.org else []

    async def rows(self, stmt: Any) -> list[Any]:
        return list((await self.db.execute(stmt)).all())

    async def names(self, ids: Any) -> dict[uuid.UUID, str]:
        got = {i for i in ids if i}
        return {i: n for i, n in (await self.db.execute(select(Organization.id, Organization.name_en).where(Organization.id.in_(got)))).all()} if got else {}


@dataclass
class Report:
    title: str
    module: str  # the runner needs "view" on it as well
    columns: list[tuple[str, str, str]]  # key, label, text | date | datetime | kg | money | number | percent
    build: Callable[[Run], Awaitable[list[dict[str, Any]]]]
    sums: tuple[str, ...] = ()
    per: str = ""  # money is never added across currencies
    public: bool = False
    extra: Optional[Callable[[list[dict[str, Any]]], dict[str, Any]]] = None
    tags: dict[str, Any] = field(default_factory=dict)


CATALOGUE: dict[str, Report] = {}


def report(code: str, title: str, module: str, columns: str, **kw: Any) -> Callable[[Any], Any]:
    """columns: "key:Label:type, …" """
    cols = [tuple(c.strip().split(":")) for c in columns.split(",")]

    def wrap(fn: Any) -> Any:
        CATALOGUE[code] = Report(title, module, [(k, label, kind) for k, label, kind in cols], fn, **kw)
        return fn

    return wrap


def totals(r: Report, rows: list[dict[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {"rows": len(rows)}
    for key in r.sums:
        label = next(c[1] for c in r.columns if c[0] == key)
        if r.per:
            for cur in sorted({x[r.per] for x in rows}):
                out[f"{label} ({cur})"] = sum((D(str(x[key] or 0)) for x in rows if x[r.per] == cur), ZERO)
        else:
            out[label] = sum((D(str(x[key] or 0)) for x in rows), ZERO)
    return {**out, **(r.extra(rows) if r.extra else {})}


def ratio(a: Any, b: Any) -> Optional[Decimal]:
    """A share between 0 and 1. A zero denominator is "not available", not zero."""
    return (D(str(a)) / D(str(b))).quantize(D("0.0001")) if b else None


# ---------------------------------------------------------------- farms and supply
@report("RPT-01", "Verified sellers and farms", "farms", "organization:Organization:text, kind:Type:text, region:Region:text, farms:Farms:number, verified_until:Evidence valid until:date", sums=("farms",))
async def _sellers(x: Run) -> list[dict[str, Any]]:
    farms = dict(await x.rows(select(Farm.organization_id, func.count(Farm.id)).where(Farm.created_at <= x.cutoff).group_by(Farm.organization_id)))
    until = dict(await x.rows(select(Verification.organization_id, func.max(Verification.expires_on)).where(Verification.status == "APPROVED").group_by(Verification.organization_id)))
    orgs = await x.rows(select(Organization).where(Organization.active.is_(True), Organization.verified_at.is_not(None), Organization.verified_at <= x.cutoff, Organization.id.in_(list(farms)), *([Organization.id == x.org] if x.org else [])).order_by(Organization.name_en))
    return [{"organization": o.name_en, "kind": o.kind, "region": o.region, "farms": farms[o.id], "verified_until": until.get(o.id)} for (o,) in orgs]


@report("RPT-02", "Crop area by season", "seasons", "season:Season:text, farm:Farm:text, plot:Plot:text, crop:Crop:text, planted_on:Planted on:date, area_ha:Area (ha):number, status:Status:text, overlap:Plot overlap:text", sums=("area_ha",))
async def _areas(x: Run) -> list[dict[str, Any]]:
    stmt = select(Season, Plot.plot_code, Farm, Crop).join(Plot, Plot.id == Season.plot_id).join(Farm, Farm.id == Season.farm_id).join(Crop, Crop.id == Season.crop_id).where(*x.during(Season.created_at), Season.status != "CANCELLED").order_by(Season.planted_on)
    if x.org:
        stmt = stmt.where(Farm.organization_id == x.org)
    if x.crop:
        stmt = stmt.where(Season.crop_id == x.crop)
    data = await x.rows(stmt)
    live = defaultdict(int)
    for s, *_ in data:
        live[s.plot_id] += s.status != "CLOSED"
    return [{"season": s.doc_no, "farm": f.display_name, "plot": plot, "crop": f"{c.name_en} {c.variety}", "planted_on": s.planted_on, "area_ha": s.area_ha, "status": s.status, "overlap": "Review" if s.status != "CLOSED" and live[s.plot_id] > 1 else ""} for s, plot, f, c in data]


@report("RPT-03", "Harvest calendar", "forecasts", "start_on:From:date, end_on:To:date, crop:Crop:text, farm:Farm:text, province:Province:text, revision:Revision:number, estimate:Projected (kg):kg, ready_on:Confirmed ready from:date", sums=("estimate",))
async def _calendar(x: Run) -> list[dict[str, Any]]:
    stmt = (select(Forecast, Season, Farm, Crop).join(Season, Season.id == Forecast.season_id).join(Farm, Farm.id == Season.farm_id).join(Crop, Crop.id == Season.crop_id)
            .where(Forecast.status == "PUBLISHED", Forecast.confirmed_at <= x.cutoff, Season.status != "CLOSED").order_by(Forecast.start_on))
    if x.org:
        stmt = stmt.where(Farm.organization_id == x.org)
    if x.crop:
        stmt = stmt.where(Season.crop_id == x.crop)
    ready = dict(await x.rows(select(Readiness.forecast_id, func.min(Readiness.available_on)).where(Readiness.confirmed_at.is_not(None), Readiness.withdrawn_at.is_(None)).group_by(Readiness.forecast_id)))
    return [{"start_on": f.start_on, "end_on": f.end_on, "crop": f"{c.name_en} {c.variety}", "farm": farm.display_name, "province": farm.province, "revision": f.revision, "estimate": f.estimate, "ready_on": ready.get(f.id)} for f, _, farm, c in await x.rows(stmt)]


def _accuracy(rows: list[dict[str, Any]]) -> dict[str, Any]:
    good = [r for r in rows if r["difference"] is not None]
    return {"Seasons with a baseline": len(good), "Average difference": (sum((r["difference"] for r in good), ZERO) / len(good)).quantize(D("0.0001")) if good else None}


@report("RPT-04", "Forecast accuracy", "forecasts", "season:Season:text, farm:Farm:text, crop:Crop:text, baseline:30-day baseline (kg):kg, measured:Measured (kg):kg, difference:Difference:percent", extra=_accuracy)
async def _forecast_accuracy(x: Run) -> list[dict[str, Any]]:
    stmt = select(Season, Farm, Crop).join(Farm, Farm.id == Season.farm_id).join(Crop, Crop.id == Season.crop_id).where(Season.status == "CLOSED", *x.during(Season.updated_at)).order_by(Season.doc_no)
    if x.org:
        stmt = stmt.where(Farm.organization_id == x.org)
    out = []
    for s, farm, c in await x.rows(stmt):
        revisions = [f for (f,) in await x.rows(select(Forecast).where(Forecast.season_id == s.id, Forecast.confirmed_at.is_not(None)).order_by(Forecast.revision))]
        split = select(LotLink.child_id).where(LotLink.state == "POSTED", LotLink.child_id.is_not(None))
        measured = (await x.db.execute(select(func.sum(Lot.measured)).where(Lot.season_id == s.id, Lot.state != "DRAFT", Lot.id.not_in(split)))).scalar()
        # The revision in force 30 days before the first picking.
        first = (await x.db.execute(select(func.min(Lot.harvest_on)).where(Lot.season_id == s.id))).scalar()
        base = [f for f in revisions if first and f.confirmed_at.astimezone(clock.LOCAL_TZ).date() <= first - timedelta(days=30)]
        b = base[-1].estimate if base else None
        out.append({"season": s.doc_no, "farm": farm.display_name, "crop": f"{c.name_en} {c.variety}", "baseline": b, "measured": measured, "difference": ratio(abs(D(str(measured)) - b), b) if b and measured is not None else None})
    return out


@report("RPT-05", "Capacity by supply pool", "forecasts", "pool:Pool:text, farm:Farm:text, crop:Crop:text, phase:Phase:text, cap:Released cap (kg):kg, held:Held (kg):kg, committed:Committed (kg):kg, consumed:Delivered (kg):kg, blocked:Blocked (kg):kg, available:Available (kg):kg",
        sums=("cap", "held", "committed", "consumed", "blocked", "available"))
async def _capacity(x: Run) -> list[dict[str, Any]]:
    stmt = select(SupplyPool, Farm, Crop).join(Season, Season.id == SupplyPool.season_id).join(Farm, Farm.id == Season.farm_id).join(Crop, Crop.id == Season.crop_id).where(Season.status != "CLOSED", SupplyPool.created_at <= x.cutoff).order_by(SupplyPool.code)
    if x.org:
        stmt = stmt.where(Farm.organization_id == x.org)
    if x.crop:
        stmt = stmt.where(Season.crop_id == x.crop)
    return [{"pool": p.code, "farm": f.display_name, "crop": f"{c.name_en} {c.variety}", "phase": p.phase, "cap": p.cap, "held": p.held, "committed": p.committed, "consumed": p.consumed, "blocked": p.blocked, "available": p.cap - p.held - p.committed - p.consumed - p.blocked} for p, f, c in await x.rows(stmt)]


@report("RPT-06", "Open shortfalls", "forecasts", "case:Case:text, order:Order:text, agreement:Agreement:text, deficit:Missing (kg):kg, due_at:Answer due:datetime, status:Status:text", sums=("deficit",))
async def _shortfalls(x: Run) -> list[dict[str, Any]]:
    stmt = select(Shortfall, Order.doc_no, Agreement.doc_no).join(Order, Order.id == Shortfall.order_id).outerjoin(Agreement, Agreement.id == Shortfall.agreement_id).where(Shortfall.status != "RESOLVED", *x.during(Shortfall.created_at), *x.party()).order_by(Shortfall.due_at)
    return [{"case": s.doc_no, "order": o, "agreement": g, "deficit": s.deficit, "due_at": s.due_at, "status": s.status} for s, o, g in await x.rows(stmt)]


# ---------------------------------------------------------------- market
@report("RPT-07", "Listing conversion", "listings", "seller:Seller:text, published:Published listings:number, reserved:With confirmed hold:number, conversion:Conversion:percent", sums=("published", "reserved"),
        extra=lambda rows: {"Conversion": ratio(sum(r["reserved"] for r in rows), sum(r["published"] for r in rows))})
async def _conversion(x: Run) -> list[dict[str, Any]]:
    cohort = select(Listing.id, Listing.seller_id).where(Listing.published_at.is_not(None), *x.during(Listing.published_at), *([Listing.seller_id == x.org] if x.org else []))
    hit = set((await x.db.execute(select(Reservation.listing_id).where(Reservation.status.in_(("CONFIRMED", "CONVERTED")), Reservation.created_at <= x.cutoff).distinct())).scalars().all())
    by: dict[uuid.UUID, list[int]] = defaultdict(lambda: [0, 0])
    for i, seller in await x.rows(cohort):
        by[seller][0] += 1
        by[seller][1] += i in hit
    names = await x.names(by)
    return sorted(({"seller": names[k], "published": n, "reserved": h, "conversion": ratio(h, n)} for k, (n, h) in by.items()), key=lambda r: r["seller"])


@report("RPT-08", "Open buyer demand", "demand", "crop:Crop:text, grade:Grade:text, area:Delivery area:text, week:Needed in week of:date, requests:Requests:number, requested:Requested (kg):kg, filled:Covered (kg):kg, open:Open (kg):kg", sums=("requested", "filled", "open"), public=True)
async def _demand(x: Run) -> list[dict[str, Any]]:
    stmt = select(BuyerRequest, Crop).join(Crop, Crop.id == BuyerRequest.crop_id).where(BuyerRequest.status == "PUBLISHED", *x.during(BuyerRequest.created_at), *([BuyerRequest.buyer_id == x.org] if x.org else []), *([BuyerRequest.crop_id == x.crop] if x.crop else []))
    by: dict[tuple, list[Any]] = defaultdict(lambda: [0, ZERO, ZERO])
    for r, c in await x.rows(stmt):
        # The buyer is not named, and the free-text place is cut to its last part (province).
        g = by[(f"{c.name_en} {c.variety}", r.grade, (r.location or "-").split(",")[-1].strip(), r.required_on - timedelta(days=r.required_on.weekday()))]
        g[0], g[1], g[2] = g[0] + 1, g[1] + r.quantity, g[2] + min(r.filled_quantity, r.quantity)
    return [{"crop": k[0], "grade": k[1], "area": k[2], "week": k[3], "requests": n, "requested": q, "filled": f, "open": q - f} for k, (n, q, f) in sorted(by.items(), key=lambda kv: (kv[0][3], kv[0][0]))]


@report("RPT-09", "Comparable market prices", "demand", "crop:Crop:text, area:Area:text, grade:Grade:text, currency:Currency:text, unit:Unit:text, median:Median price:money, sources:Sources:number, latest:Latest observation:date", public=True)
async def _prices(x: Run) -> list[dict[str, Any]]:
    stmt = select(PriceSample, Crop).join(Crop, Crop.id == PriceSample.crop_id).where(PriceSample.review_state == "APPROVED", PriceSample.observed_on <= x.today, *([PriceSample.observed_on >= x.start] if x.start else []), *([PriceSample.crop_id == x.crop] if x.crop else []))
    by: dict[tuple, dict[str, PriceSample]] = defaultdict(dict)
    for s, c in await x.rows(stmt.order_by(PriceSample.observed_on)):
        if per_kg(s) is not None:  # a unit without a verified conversion is not comparable
            by[(f"{c.name_en} {c.variety}", s.area, s.grade, s.currency)][f"{s.market}|{s.source}"] = s  # newest per source
    return [{"crop": k[0], "area": k[1], "grade": k[2], "currency": k[3], "unit": "kg", "median": median([per_kg(s) for s in v.values()]), "sources": len(v), "latest": max(s.observed_on for s in v.values())} for k, v in sorted(by.items())]


@report("RPT-10", "Auction ranking at close", "negotiations", "auction:Auction:text, closed_at:Closed:datetime, rank:Rank:number, bidder:Bidder:text, amount:Bid per kg:money, currency:Currency:text, quantity:Quantity (kg):kg, submitted_at:Submitted:datetime, awarded:Awarded:text")
async def _auctions(x: Run) -> list[dict[str, Any]]:
    stmt = (select(Auction, Bid, Listing).join(Bid, Bid.auction_id == Auction.id).join(Listing, Listing.id == Auction.listing_id).where(*x.during(Auction.closes_at), Auction.status != "OPEN", Bid.submitted_at < Auction.closes_at)
            .order_by(Auction.closes_at.desc(), Auction.id, Bid.amount.desc(), Bid.submitted_at, Bid.sequence))
    if x.org:
        stmt = stmt.where(Listing.seller_id == x.org)
    data = await x.rows(stmt)
    names = await x.names(b.buyer_id for _, b, _ in data)
    out, rank, seen = [], defaultdict(int), set()
    for a, b, listing in data:
        if (a.id, b.buyer_id) in seen:  # only the best bid of each bidder ranks
            continue
        seen.add((a.id, b.buyer_id))
        rank[a.id] += 1
        out.append({"auction": a.doc_no, "closed_at": a.closes_at, "rank": rank[a.id], "bidder": names[b.buyer_id], "amount": b.amount, "currency": listing.currency, "quantity": b.quantity, "submitted_at": b.submitted_at, "awarded": "Yes" if a.winning_bid_id == b.id else ""})
    return out


# ---------------------------------------------------------------- orders and agreements
@report("RPT-11", "Active holds", "orders", "hold:Hold:text, pool:Pool:text, buyer:Buyer:text, seller:Seller:text, quantity:Quantity (kg):kg, expires_at:Expires:datetime, minutes:Minutes left:number", sums=("quantity",))
async def _holds(x: Run) -> list[dict[str, Any]]:
    data = await x.rows(select(Reservation, SupplyPool.code).join(SupplyPool, SupplyPool.id == Reservation.pool_id).where(Reservation.status == "HELD", Reservation.expires_at > x.cutoff, Reservation.created_at <= x.cutoff, *x.party(Reservation)).order_by(Reservation.expires_at))
    names = await x.names(i for r, _ in data for i in (r.buyer_id, r.seller_id))
    return [{"hold": r.doc_no, "pool": p, "buyer": names[r.buyer_id], "seller": names[r.seller_id], "quantity": r.quantity, "expires_at": r.expires_at, "minutes": int((r.expires_at - x.cutoff).total_seconds() // 60)} for r, p in data]


@report("RPT-12", "Agreement obligations", "agreements", "agreement:Agreement:text, status:Status:text, seller:Seller:text, buyer:Buyer:text, original:Original (kg):kg, agreed:Agreed now (kg):kg, changes:Approved changes:number, value:Value:money, currency:Currency:text, due:Scheduled and due (kg):kg", sums=("value",), per="currency")
async def _obligations(x: Run) -> list[dict[str, Any]]:
    data = await x.rows(select(Agreement, Order).join(Order, Order.id == Agreement.order_id).where(Agreement.status.in_(("SIGNED", "ACTIVE", "FULFILLED")), *x.during(Agreement.created_at), *x.party()).order_by(Agreement.doc_no))
    names = await x.names(i for _, o in data for i in (o.buyer_id, o.seller_id))
    out = []
    for g, o in data:
        lines = [ln for (ln,) in await x.rows(select(OrderLine).where(OrderLine.order_id == o.id))]
        n = (await x.db.execute(select(func.count(Amendment.id)).where(Amendment.agreement_id == g.id, Amendment.status == "APPROVED"))).scalar()
        due = (await x.db.execute(select(func.sum(Schedule.qty)).where(Schedule.agreement_id == g.id, Schedule.state == "SCHEDULED", Schedule.window_start <= x.cutoff))).scalar() or ZERO
        out.append({"agreement": g.doc_no, "status": g.status, "seller": names[o.seller_id], "buyer": names[o.buyer_id], "original": sum((ln.qty for ln in lines if ln.revision == 1), ZERO), "agreed": sum((ln.qty for ln in lines if ln.state == "CURRENT"), ZERO), "changes": n, "value": g.expected_value, "currency": g.currency, "due": due})
    return out


# ---------------------------------------------------------------- lots, grading, delivery
@report("RPT-13", "Lot reconciliation", "lots", "lot:Lot:text, farm:Farm:text, grade:Grade:text, net:Measured net (kg):kg, split:Split to packages (kg):kg, farm_kg:At farm (kg):kg, transit_kg:In transit (kg):kg, buyer_kg:With buyer (kg):kg, out:Left custody (kg):kg, difference:Difference (kg):kg",
        sums=("farm_kg", "transit_kg", "buyer_kg", "difference"))
async def _lots(x: Run) -> list[dict[str, Any]]:
    stmt = select(Lot, Farm).join(Season, Season.id == Lot.season_id).join(Farm, Farm.id == Season.farm_id).where(*x.during(Lot.created_at)).order_by(Lot.lot_code)
    if x.org:
        stmt = stmt.where(Farm.organization_id == x.org)
    out = []
    for lot, farm in await x.rows(stmt):
        at: dict[str, Decimal] = defaultdict(lambda: ZERO)
        came = gone = split = ZERO
        for m in (await x.db.execute(select(Movement).where(Movement.lot_id == lot.id, Movement.at_time <= x.cutoff))).scalars().all():
            at[m.custody] += m.delta
            if m.reason in ("HARVEST", "CORRECTION", "SPLIT_IN"):
                came += m.delta
            elif m.reason in ("SPLIT", "SPLIT_OUT"):
                split -= m.delta
            elif m.reason in ("LOSS", "SAMPLE", "DISPOSAL", "ACCEPTED", "REVERSAL"):
                gone -= m.delta
        here = sum(at.values(), ZERO)
        out.append({"lot": lot.lot_code, "farm": farm.display_name, "grade": lot.grade, "net": lot.measured, "split": split, "farm_kg": at["FARM"], "transit_kg": at["TRANSIT"], "buyer_kg": at["BUYER"], "out": lot.measured - split - here, "difference": came - split - gone - here})
    return out


@report("RPT-14", "Acceptance rate", "grading", "seller:Seller:text, inspections:Final decisions:number, presented:Presented (kg):kg, accepted:Accepted (kg):kg, rejected:Rejected (kg):kg, pending:Pending (kg):kg, rate:Accepted share:percent", sums=("presented", "accepted", "rejected", "pending"),
        extra=lambda rows: {"Accepted share": ratio(sum((r["accepted"] for r in rows), ZERO), sum((r["presented"] for r in rows), ZERO))})
async def _acceptance(x: Run) -> list[dict[str, Any]]:
    by: dict[uuid.UUID, list[Any]] = defaultdict(lambda: [0, ZERO, ZERO, ZERO, ZERO])
    for d, i, o in await x.rows(select(Decision, Inspection, Order).join(Inspection, Inspection.id == Decision.inspection_id).join(Order, Order.id == Inspection.order_id).where(Decision.state == "FINAL", *x.during(Decision.decided_at), *x.party())):
        g = by[o.seller_id]
        for k, v in enumerate((1, i.presented, d.accepted, d.rejected, d.pending)):
            g[k] += v
    names = await x.names(by)
    return [{"seller": names[k], "inspections": n, "presented": p, "accepted": a, "rejected": r, "pending": w, "rate": ratio(a, p)} for k, (n, p, a, r, w) in by.items()]


@report("RPT-15", "Open disputes", "grading", "case:Case:text, order:Order:text, reviewer:Reviewer:text, status:Status:text, quantity:On hold (kg):kg, hold_amount:Value on hold:money, currency:Currency:text, opened_at:Opened:datetime", sums=("hold_amount",), per="currency")
async def _disputes(x: Run) -> list[dict[str, Any]]:
    data = await x.rows(select(Dispute, Order.doc_no, User.full_name_en).join(Order, Order.id == Dispute.order_id).join(User, User.id == Dispute.owner_id).where(Dispute.status != "RESOLVED", *x.during(Dispute.created_at), *x.party()).order_by(Dispute.created_at))
    return [{"case": d.doc_no, "order": o, "reviewer": u, "status": d.status, "quantity": d.quantity, "hold_amount": d.hold_amount, "currency": d.currency, "opened_at": d.created_at} for d, o, u in data]


@report("RPT-16", "On-time delivery", "logistics", "shipment:Shipment:text, order:Order:text, mode:Mode:text, window_end:Agreed until:datetime, delivered_at:Arrived:datetime, on_time:On time:text, failed:Failed attempts:number", sums=("failed",),
        extra=lambda rows: {"Arrivals": sum(1 for r in rows if r["delivered_at"]), "On-time share": ratio(sum(1 for r in rows if r["on_time"] == "Yes"), sum(1 for r in rows if r["on_time"]))})
async def _on_time(x: Run) -> list[dict[str, Any]]:
    data = await x.rows(select(Shipment, Order.doc_no, Schedule.window_end).join(Order, Order.id == Shipment.order_id).outerjoin(Schedule, Schedule.id == Shipment.schedule_id).where(Shipment.attempt > 0, *x.during(Shipment.created_at), *x.party()).order_by(Shipment.doc_no))
    failed = dict(await x.rows(select(Proof.shipment_id, func.count(Proof.id)).where(Proof.result == "FAILED", Proof.captured_at <= x.cutoff).group_by(Proof.shipment_id)))
    return [{"shipment": s.doc_no, "order": o, "mode": s.mode, "window_end": w, "delivered_at": s.delivered_at, "on_time": ("Yes" if s.delivered_at <= w else "No") if s.delivered_at and w else "", "failed": failed.get(s.id, 0)} for s, o, w in data]


# ---------------------------------------------------------------- money
@report("RPT-17", "Advance balances", "settlement", "order:Order:text, buyer:Buyer:text, seller:Seller:text, currency:Currency:text, received:Received:money, applied:Applied:money, refunded:Refunded:money, open:Open balance:money, days:Days open:number", sums=("received", "applied", "refunded", "open"), per="currency")
async def _advances(x: Run) -> list[dict[str, Any]]:
    got: dict[uuid.UUID, list[Any]] = {}
    for p, o in await x.rows(select(Payment, Order).join(Order, Order.id == Payment.order_id).where(Payment.purpose == "DEPOSIT", or_(Payment.result == "APPLIED", Payment.resolution == "APPLIED"), *x.during(Payment.confirmed_at), *x.party()).order_by(Payment.confirmed_at)):
        g = got.setdefault(o.id, [o, ZERO, p.confirmed_at, []])
        g[1] += p.amount
        g[3].append(p.id)
    names = await x.names(i for o, *_ in got.values() for i in (o.buyer_id, o.seller_id))
    out = []
    for o, received, since, pays in got.values():
        used = (await x.db.execute(select(func.coalesce(func.sum(Invoice.deposit), 0)).where(Invoice.order_id == o.id, Invoice.status.in_(("ISSUED", "SETTLED")), Invoice.id.not_in(select(Invoice.adjusts_id).where(Invoice.adjusts_id.is_not(None))), Invoice.issued_at <= x.cutoff))).scalar()
        back = (await x.db.execute(select(func.coalesce(func.sum(Refund.amount), 0)).where(Refund.payment_id.in_(pays), Refund.status == "PAID", Refund.paid_at <= x.cutoff))).scalar()
        used, back = D(str(used)), D(str(back))
        left = received - used - back
        out.append({"order": o.doc_no, "buyer": names[o.buyer_id], "seller": names[o.seller_id], "currency": o.currency, "received": received, "applied": used, "refunded": back, "open": left, "days": (x.cutoff - since).days if left > 0 else 0})
    return out


@report("RPT-18", "Payment reconciliation", "settlement", "kind:Record:text, number:Number:text, order:Order:text, receiver:Receiver:text, reference:Reference:text, expected:Expected:money, received:Received:money, currency:Currency:text, at_time:Time:datetime, result:Result:text", sums=("received",), per="currency")
async def _reconciliation(x: Run) -> list[dict[str, Any]]:
    out = []
    for i, p, o in await x.rows(select(Intent, Payment, Order).join(Order, Order.id == Intent.order_id).outerjoin(Payment, Payment.intent_id == Intent.id).where(*x.during(Intent.created_at), *x.party()).order_by(Intent.created_at)):
        result = "No transfer" if p is None else "Not confirmed" if p.confirmed_at is None else {"APPLIED": "Matched", "REVIEW": "Late", "MISMATCH": "Does not match"}[p.result] + (f", {p.resolution.lower()}" if p.resolution else "")
        out.append({"kind": i.purpose.title(), "number": i.doc_no, "order": o.doc_no, "receiver": i.receiver_ref, "reference": p.transfer_ref if p else None, "expected": i.amount, "received": p.amount if p and p.confirmed_at else None, "currency": i.currency, "at_time": (p.confirmed_at or p.received_at) if p else i.created_at, "result": result})
    for r, o in await x.rows(select(Refund, Order).join(Order, Order.id == Refund.order_id).where(*x.during(Refund.created_at), *x.party()).order_by(Refund.created_at)):
        out.append({"kind": "Refund", "number": r.doc_no, "order": o.doc_no, "receiver": None, "reference": r.payout_ref, "expected": -r.amount, "received": -r.amount if r.status == "PAID" else None, "currency": r.currency, "at_time": r.paid_at or r.created_at, "result": "Check with the provider" if r.status == "UNCERTAIN" else r.status.title()})
    return out


@report("RPT-19", "Net sales and receivables", "settlement", "invoice:Invoice:text, order:Order:text, seller:Seller:text, buyer:Buyer:text, currency:Currency:text, accepted:Accepted (kg):kg, merchandise:Net merchandise:money, freight:Freight:money, tax:Tax:money, deposit:Deposit applied:money, paid:Paid:money, outstanding:Outstanding:money",
        sums=("merchandise", "freight", "tax", "deposit", "paid", "outstanding"), per="currency")
async def _sales(x: Run) -> list[dict[str, Any]]:
    data = await x.rows(select(Invoice, Order).join(Order, Order.id == Invoice.order_id).where(Invoice.status.in_(("ISSUED", "SETTLED")), *x.during(Invoice.issued_at), *x.party()).order_by(Invoice.doc_no))
    replaced = {v.adjusts_id for v, _ in data if v.adjusts_id}
    names = await x.names(i for _, o in data for i in (o.buyer_id, o.seller_id))
    return [{"invoice": v.doc_no, "order": o.doc_no, "seller": names[o.seller_id], "buyer": names[o.buyer_id], "currency": v.currency, "accepted": v.accepted_qty, "merchandise": v.merchandise, "freight": v.freight, "tax": v.tax, "deposit": v.deposit, "paid": v.paid, "outstanding": v.due - v.paid} for v, o in data if v.id not in replaced]


# ---------------------------------------------------------------- reputation, alerts, balance
@report("RPT-20", "Seller and buyer ratings", "reputation", "organization:Organization:text, reviews:Reviews:number, average:Average:money", sums=("reviews",))
async def _ratings(x: Run) -> list[dict[str, Any]]:
    data = await x.rows(select(Organization.name_en, func.count(Review.id), func.sum(Review.stars)).join(Review, Review.target_id == Organization.id).where(Review.moderation_state == "VISIBLE", *x.during(Review.submitted_at), *([Organization.id == x.org] if x.org else [])).group_by(Organization.id, Organization.name_en).order_by(Organization.name_en))
    return [{"organization": n, "reviews": c, "average": (D(int(s)) / c).quantize(D("0.01"))} for n, c, s in data]


@report("RPT-21", "Alert effectiveness", "alerts", "event:Event:text, alerts:Alerts:number, acknowledged:Acknowledged:number, share:Acknowledged share:percent, chat_sent:Chat copies sent:number, chat_failed:Chat copies failed:number", sums=("alerts", "acknowledged", "chat_sent", "chat_failed"),
        extra=lambda rows: {"Acknowledged share": ratio(sum(r["acknowledged"] for r in rows), sum(r["alerts"] for r in rows))})
async def _alerts(x: Run) -> list[dict[str, Any]]:
    by: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0, 0])
    for kind, ack in await x.rows(select(Notification.event_type, Notification.ack_at).where(Notification.event_type.is_not(None), *x.during(Notification.created_at))):
        by[kind][0] += 1
        by[kind][1] += ack is not None
    for kind, outcome, n in await x.rows(select(Notification.event_type, Delivery.outcome, func.count(Delivery.id)).join(Notification, Notification.id == Delivery.notification_id).where(Notification.event_type.is_not(None), *x.during(Notification.created_at)).group_by(Notification.event_type, Delivery.outcome)):
        by[kind][2] += n if outcome == "SENT" else 0
        by[kind][3] += n if outcome == "FAILED" else 0
    return [{"event": k.replace("_", " ").title(), "alerts": n, "acknowledged": a, "share": ratio(a, n), "chat_sent": s, "chat_failed": f} for k, (n, a, s, f) in sorted(by.items())]


@report("RPT-22", "Supply and demand by province and week", "governance", "week:Week of:date, province:Province:text, crop:Crop:text, projected:Projected free supply (kg):kg, measured:Measured free supply (kg):kg, demand:Open demand (kg):kg, gap:Supply less demand (kg):kg", sums=("projected", "measured", "demand", "gap"), public=True)
async def _balance(x: Run) -> list[dict[str, Any]]:
    by: dict[tuple, list[Decimal]] = defaultdict(lambda: [ZERO, ZERO, ZERO])
    week = lambda d: d - timedelta(days=d.weekday())  # noqa: E731
    crop = [Season.crop_id == x.crop] if x.crop else []
    for p, f, farm, c in await x.rows(select(SupplyPool, Forecast, Farm, Crop).join(Forecast, Forecast.id == SupplyPool.forecast_id).join(Season, Season.id == SupplyPool.season_id).join(Farm, Farm.id == Season.farm_id).join(Crop, Crop.id == Season.crop_id).where(Season.status != "CLOSED", Forecast.end_on >= x.today, SupplyPool.created_at <= x.cutoff, *crop)):
        by[(week(f.start_on), farm.province, f"{c.name_en} {c.variety}")][1 if p.phase == "FINAL" else 0] += max(ZERO, p.cap - p.held - p.committed - p.consumed - p.blocked)
    for r, c in await x.rows(select(BuyerRequest, Crop).join(Crop, Crop.id == BuyerRequest.crop_id).where(BuyerRequest.status == "PUBLISHED", BuyerRequest.required_on >= x.today, BuyerRequest.created_at <= x.cutoff, *([BuyerRequest.crop_id == x.crop] if x.crop else []))):
        by[(week(r.required_on), (r.location or "-").split(",")[-1].strip(), f"{c.name_en} {c.variety}")][2] += max(ZERO, r.quantity - r.filled_quantity)
    return [{"week": k[0], "province": k[1], "crop": k[2], "projected": p, "measured": m, "demand": d, "gap": p + m - d} for k, (p, m, d) in sorted(by.items())]


@report("TRADE", "Trade quantities from forecast to payment", "orders", "order:Order:text, seller:Seller:text, buyer:Buyer:text, forecast:Forecast of the pool (kg):kg, original:Ordered (kg):kg, committed:Agreed now (kg):kg, measured:Measured and assigned (kg):kg, delivered:Delivered (kg):kg, accepted:Accepted (kg):kg, currency:Currency:text, invoiced:Invoiced:money, paid:Paid:money",
        sums=("original", "committed", "measured", "delivered", "accepted"))
async def _trade(x: Run) -> list[dict[str, Any]]:
    """FR-130: five different quantities, never mixed into one."""
    from app.models.trade import Allocation

    orders = [o for (o,) in await x.rows(select(Order).where(*x.during(Order.placed_at), *x.party()).order_by(Order.doc_no))]
    names = await x.names(i for o in orders for i in (o.buyer_id, o.seller_id))

    async def one(stmt: Any) -> Decimal:
        return D(str((await x.db.execute(stmt)).scalar() or 0))

    out = []
    for o in orders:
        lines = [ln for (ln,) in await x.rows(select(OrderLine).where(OrderLine.order_id == o.id))]
        res = [ln.reservation_id for ln in lines]
        pools = select(Reservation.pool_id).where(Reservation.id.in_(res))
        paid = await one(select(func.sum(Payment.amount)).where(Payment.order_id == o.id, or_(Payment.result == "APPLIED", Payment.resolution == "APPLIED"), Payment.confirmed_at <= x.cutoff))
        out.append({
            "order": o.doc_no, "seller": names[o.seller_id], "buyer": names[o.buyer_id],
            "forecast": await one(select(func.sum(Forecast.estimate)).join(SupplyPool, SupplyPool.forecast_id == Forecast.id).where(SupplyPool.id.in_(pools))),
            "original": sum((ln.qty for ln in lines if ln.revision == 1), ZERO), "committed": sum((ln.qty for ln in lines if ln.state == "CURRENT"), ZERO),
            "measured": await one(select(func.sum(Allocation.quantity)).where(Allocation.reservation_id.in_(res), Allocation.lot_id.is_not(None), Allocation.released_at.is_(None))),
            "delivered": await one(select(func.sum(Cargo.quantity)).join(Shipment, Shipment.id == Cargo.shipment_id).where(Shipment.order_id == o.id, Shipment.status == "DELIVERED", Cargo.removed_at.is_(None))),
            "accepted": await one(select(func.sum(Decision.accepted)).join(Inspection, Inspection.id == Decision.inspection_id).where(Inspection.order_id == o.id, Decision.state == "FINAL")),
            "currency": o.currency, "invoiced": await one(select(func.sum(Invoice.merchandise + Invoice.freight + Invoice.tax)).where(Invoice.order_id == o.id, Invoice.status.in_(("ISSUED", "SETTLED")), Invoice.id.not_in(select(Invoice.adjusts_id).where(Invoice.adjusts_id.is_not(None))))),
            "paid": paid,
        })
    return out


ACCOUNTS = {"101": "Bank clearing", "110": "Buyer receivable", "210": "Customer advances", "220": "Carrier payable", "230": "Tax payable", "400": "Produce revenue"}


def _balanced(rows: list[dict[str, Any]]) -> dict[str, Any]:
    return {f"Balanced ({c})": "Yes" if sum((r["debit"] or ZERO for r in rows if r["currency"] == c), ZERO) == sum((r["credit"] or ZERO for r in rows if r["currency"] == c), ZERO) else "No" for c in sorted({r["currency"] for r in rows})}


@report("JOURNAL", "Accounting journal", "settlement", "at_time:Time:datetime, event:Event:text, document:Document:text, order:Order:text, account:Account:text, name:Account name:text, currency:Currency:text, debit:Debit:money, credit:Credit:money", sums=("debit", "credit"), per="currency", extra=_balanced)
async def _journal(x: Run) -> list[dict[str, Any]]:
    """Appendix F, EX-01 to EX-04 and EX-06. The carrier payout (EX-05) is made outside this system and is not posted."""
    out: list[dict[str, Any]] = []

    def post(at: datetime, event: str, doc: str, order: Order, cur: str, *lines: tuple[str, str, Decimal]) -> None:
        for side, acc, amount in lines:
            if amount:
                out.append({"at_time": at, "event": event, "document": doc, "order": order.doc_no, "account": acc, "name": ACCOUNTS[acc], "currency": cur, "debit": amount if side == "D" else None, "credit": amount if side == "C" else None})

    for p, o in await x.rows(select(Payment, Order).join(Order, Order.id == Payment.order_id).where(or_(Payment.result == "APPLIED", Payment.resolution == "APPLIED"), *x.during(Payment.confirmed_at), *x.party())):
        deposit = p.purpose == "DEPOSIT"
        post(p.confirmed_at, "Advance received" if deposit else "Settle buyer balance", p.transfer_ref, o, p.currency, ("D", "101", p.amount), ("C", "210" if deposit else "110", p.amount))
    for v, o in await x.rows(select(Invoice, Order).join(Order, Order.id == Invoice.order_id).where(Invoice.status != "DRAFT", *x.during(Invoice.issued_at), *x.party())):
        old = await x.db.get(Invoice, v.adjusts_id) if v.adjusts_id else None
        if old is not None:  # the linked adjustment reverses the old amounts first
            post(v.issued_at, "Reverse adjusted invoice", old.doc_no, o, old.currency, ("D", "400", old.merchandise), ("D", "220", old.freight), ("D", "230", old.tax), ("C", "110", old.merchandise + old.freight + old.tax))
            post(v.issued_at, "Reverse adjusted invoice", old.doc_no, o, old.currency, ("D", "110", old.deposit), ("C", "210", old.deposit))
        post(v.issued_at, "Accepted produce", v.doc_no, o, v.currency, ("D", "110", v.merchandise + v.freight + v.tax), ("C", "400", v.merchandise), ("C", "220", v.freight), ("C", "230", v.tax))
        post(v.issued_at, "Apply deposit", v.doc_no, o, v.currency, ("D", "210", v.deposit), ("C", "110", v.deposit))
    for r, p, o in await x.rows(select(Refund, Payment, Order).join(Payment, Payment.id == Refund.payment_id).join(Order, Order.id == Refund.order_id).where(Refund.status == "PAID", or_(Payment.result == "APPLIED", Payment.resolution == "APPLIED"), *x.during(Refund.paid_at), *x.party())):
        post(r.paid_at, "Deposit refunded", r.doc_no, o, r.currency, ("D", "210", r.amount), ("C", "101", r.amount))
    return sorted(out, key=lambda r: r["at_time"])
