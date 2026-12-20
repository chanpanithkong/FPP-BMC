"""Demo marketplace, built through the real command handlers so it always obeys the business rules.

Contains the SRS Appendix I fixture: Sok Lina, farm F17, plot P01, season S17, listing L17, buyer Chan Dara.
"""
from datetime import date, datetime, timedelta
from decimal import Decimal as D
from types import SimpleNamespace
from typing import Any, Optional
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.v1 import agreements as agr, farming as far, grading as qlt, harvest as hvt, logistics as log, lots as lot_api, market as mkt, negotiation as neg, orders as res, reputation as rat, settlement as pay
from app.core import clock
from app.core.act import Act
from app.core.deps import CurrentUser, role_permissions
from app.core.security import hash_password
from app.models.access import Membership, Organization, Verification
from app.models.auth import Role, User
from app.services import identity
from app.services.resource import next_doc_no

# (username, password, role_code, full_name_en, full_name_km, email)
# Keep in sync with DEMO_ACCOUNTS in frontend/src/app/login/page.tsx and README.md.
DEMO_USERS = [
    ("platform", "Platform@2026!", "PLATFORM_ADMINISTRATOR", "Keo Sophea", "កែវ សុភា", "platform@example.com"),
    ("moderator", "Moderator@2026!", "MARKETPLACE_MODERATOR", "Ly Vanna", "លី វណ្ណា", "moderator@example.com"),
    ("moderator2", "Moderator@2026!", "MARKETPLACE_MODERATOR", "Chea Sokha", "ជា សុខា", "moderator2@example.com"),
    ("farmer", "Farmer@2026!", "FARMER", "Sok Lina", "សុខ លីណា", "farmer@example.com"),
    ("coop", "Coop@2026!", "COOPERATIVE_AGENT", "Pich Rithy", "ពេជ្រ ឫទ្ធី", "coop@example.com"),
    ("buyer", "Buyer@2026!", "BUYER", "Chan Dara", "ចាន់ ដារ៉ា", "buyer@example.com"),
    ("household", "Household@2026!", "BUYER", "Meas Sreymom", "មាស ស្រីមុំ", "household@example.com"),
    ("inspector", "Inspector@2026!", "QUALITY_INSPECTOR", "Heng Bopha", "ហេង បុប្ផា", "inspector@example.com"),
    ("dispatcher", "Dispatcher@2026!", "DISPATCHER", "Nov Samnang", "នៅ សំណាង", "dispatcher@example.com"),
    ("finance", "Finance@2026!", "FINANCE_OFFICER", "Ros Chenda", "រស់ ចិន្តា", "finance@example.com"),
    ("auditor", "Auditor@2026!", "MARKETPLACE_AUDITOR", "Tep Monika", "ទេព មុនីកា", "auditor@example.com"),
    ("driver", "Driver@2026!", "DELIVERY_DRIVER", "Yim Sarath", "យឹម សារ៉ាត់", "driver@example.com"),
]
ORGS = {
    "farmer": ("HOUSEHOLD_FARMER", "Sok Lina Family Farm", "កសិដ្ឋានគ្រួសារ សុខ លីណា", "Banteay Meanchey"),
    "coop": ("COOPERATIVE", "Phnom Srok Fruit Cooperative", "សហគមន៍ផ្លែឈើភ្នំស្រុក", "Banteay Meanchey"),
    "buyer": ("BUSINESS_BUYER", "Dara Fresh Wholesale", "លក់ដុំ ដារ៉ា ហ្វ្រេស", "Phnom Penh"),
    "household": ("INDIVIDUAL", "Meas Sreymom", "មាស ស្រីមុំ", "Phnom Penh"),
}
GRADES = {"A": "Export, uniform size", "B": "Domestic market", "C": "Processing"}
CROPS = [
    ("Mango", "ស្វាយ", "Keo Romeat"), ("Mango", "ស្វាយ", "Keo Chen"), ("Rice", "ស្រូវ", "Phka Rumduol"), ("Durian", "ធុរេន", "Kampot"), ("Pepper", "ម្រេច", "Kampot Black"),
]


class _Keys(dict):
    """Request headers with a new operation key for every command."""

    def get(self, key: str, default: Any = None) -> Any:
        return uuid.uuid4().hex if key.lower() == "idempotency-key" else default


async def _act(db: AsyncSession, username: str) -> Act:
    user = (await db.execute(select(User).options(selectinload(User.role).selectinload(Role.permissions)).where(User.username == username))).scalar_one()
    org = (await db.execute(select(Organization).join(Membership, Membership.organization_id == Organization.id).where(Membership.user_id == user.id))).scalar_one_or_none()
    request: Any = SimpleNamespace(headers=_Keys(), method="SEED", url=SimpleNamespace(path="seed"), client=None, query_params={})
    return Act(request, CurrentUser(user, user.role.code, role_permissions(user.role), org), db)


async def seed_users(db: AsyncSession, roles: dict[str, Role], branch_id: Optional[uuid.UUID]) -> None:
    for i, (username, password, role_code, en, km, email) in enumerate(DEMO_USERS, 1):
        phone = f"0120000{i:02d}"
        db.add(User(username=username, email=email, password_hash=hash_password(password), full_name_en=en, full_name_km=km, phone=identity.mask_phone(phone),
                    phone_hash=identity.phone_hash(phone), verified_at=clock.now(), role_id=roles[role_code].id, branch_id=branch_id))
    await db.flush()


async def seed_demo(db: AsyncSession, roles: dict[str, Role], branch_id: Optional[uuid.UUID]) -> None:
    """All or nothing: handlers flush, and the caller commits once at the end."""
    if (await db.execute(select(User.id).where(User.username == "farmer"))).first():
        return
    await seed_users(db, roles, branch_id)
    real_commit = db.commit
    db.commit = db.flush  # type: ignore[method-assign]
    try:
        await _market(db)
    finally:
        db.commit = real_commit  # type: ignore[method-assign]


async def _market(db: AsyncSession) -> None:
    ids = {u.username: u.id for u in (await db.execute(select(User))).scalars().all()}
    now, today = clock.now(), clock.today()
    orgs: dict[str, Organization] = {}
    for username, (kind, en, km, region) in ORGS.items():
        seller = kind in ("HOUSEHOLD_FARMER", "COOPERATIVE")
        o = Organization(kind=kind, name_en=en, name_km=km, region=region, active=True, verified_at=now if kind != "INDIVIDUAL" else None, created_by=ids["platform"])
        db.add(o)
        await db.flush()
        orgs[username] = o
        db.add(Membership(user_id=ids[username], organization_id=o.id, role_code={"farmer": "FARMER", "coop": "COOPERATIVE_AGENT"}.get(username, "BUYER"), starts_at=now - timedelta(days=30), created_by=ids["platform"]))
        if kind != "INDIVIDUAL":
            db.add(Verification(doc_no=await next_doc_no(db, "VER"), status="APPROVED", organization_id=o.id, evidence_ref=f"demo:{'land-title' if seller else 'company-patent'}", submitted_by=ids["platform"], review_by=ids["moderator"], expires_on=today + timedelta(days=365), created_by=ids["platform"]))
    await db.flush()

    admin, farmer, coop, buyer, household, moderator = [await _act(db, u) for u in ("admin", "farmer", "coop", "buyer", "household", "moderator")]
    none = far.Empty()

    crop: dict[str, uuid.UUID] = {}
    for en, km, variety in CROPS:
        c = (await far.create_crop(far.CropNew(name_en=en, name_km=km, variety=variety, grade_scheme=GRADES), admin))["data"]
        crop[variety] = uuid.UUID(c["id"])
        await far.publish_crop(crop[variety], none, admin)

    async def season(a: Act, farm: Any, code: str, ha: str, variety: str, planted: date) -> uuid.UUID:
        plot = (await far.register_plot(far.PlotNew(farm_id=farm, plot_code=code, area_ha=D(ha)), a))["data"]
        return uuid.UUID((await far.open_season(far.SeasonNew(plot_id=plot["id"], crop_id=crop[variety], planted_on=planted, area_ha=D(ha)), a))["data"]["id"])

    async def supply(a: Act, season_id: uuid.UUID, start: date, end: date, kg: str, reserve: str = "0.10") -> tuple[uuid.UUID, uuid.UUID]:
        f = (await hvt.create_forecast(hvt.ForecastNew(season_id=season_id, start_on=start, end_on=end, estimate=D(kg), reserve_rate=D(reserve), source="FARMER", method_notes="Tree count and last season's yield"), a))["data"]
        await hvt.publish_forecast(uuid.UUID(f["id"]), none, a)
        pool = (await db.execute(select(hvt.SupplyPool).where(hvt.SupplyPool.season_id == season_id))).scalar_one()
        return uuid.UUID(f["id"]), pool.id

    async def listing(a: Act, pool_id: uuid.UUID, headline: str, rate: str, minimum: str, step: str, until: date, grade: str = "A", mode: str = "FORWARD", how: tuple[str, ...] = ("PICKUP", "DELIVERY")) -> uuid.UUID:
        r = (await mkt.create_listing(mkt.ListingNew(pool_id=pool_id, headline=headline, mode=mode, minimum=D(minimum), step=D(step), rate=D(rate), currency="USD", grade=grade,
                                                     expires_at=datetime(until.year, until.month, until.day, 17), terms=mkt.Terms(fulfillment=list(how))), a))["data"]
        await mkt.publish_listing(uuid.UUID(r["id"]), none, a)
        return uuid.UUID(r["id"])

    # ---- Appendix I: 10,000 kg at 10 % reserve, 15 to 20 January 2027 (later seeds move the window forward)
    start = max(date(2027, 1, 15), today + timedelta(days=27))
    f17 = uuid.UUID((await far.register_farm(far.FarmNew(display_name="F17", province="Banteay Meanchey", district="Phnom Srok", commune="Srah Chik"), farmer))["data"]["id"])
    await far.publish_farm(f17, far.PublishFarm(), farmer)
    loc = (await far.create_location(far.LocationNew(farm_id=f17, latitude=D("13.75410000"), longitude=D("103.33020000"), instructions="Blue gate, 300 m past the pagoda", consent_ref="demo:consent-f17"), farmer))["data"]
    await far.verify_location(uuid.UUID(loc["id"]), none, farmer)
    s17 = await season(farmer, f17, "P01", "2", "Keo Romeat", today - timedelta(days=110))
    for stage, ago, note in (("PLANTED", 110, "Flower induction started"), ("FLOWERING", 70, "Even flowering on the whole block"), ("FRUITING", 20, "Fruit set is good")):
        await far.record_observation(far.ObservationNew(season_id=s17, stage=stage, observed_on=today - timedelta(days=ago), note=note), farmer)
    await far.create_milestone(far.MilestoneNew(season_id=s17, kind="FORECAST_REVIEW", target_on=start - timedelta(days=7)), farmer)

    for owner, variety, area, qty, price in ((buyer, "Keo Romeat", ["Banteay Meanchey"], "500", "0.55"), (household, "Keo Chen", [], "5", "1.20")):
        await mkt.create_watch(mkt.WatchNew(crop_id=crop[variety], area=area, earliest=today, latest=start + timedelta(days=30), min_qty=D(qty), max_price=D(price)), owner)

    _, sp17 = await supply(farmer, s17, start, start + timedelta(days=5), "10000")
    l17 = await listing(farmer, sp17, "Keo Romeat mango, forward sale", "0.50", "500", "50", start + timedelta(days=5))

    # ---- the cooperative sells for F17 from the same pool (FR-027) and runs its own farm
    m = (await far.create_mandate(far.MandateNew(farm_id=f17, agent_id=orgs["coop"].id, crop_scope=[crop["Keo Romeat"]], starts_on=today, ends_on=start + timedelta(days=30), limits=far.Limits(max_quantity=D("3000"))), farmer))["data"]
    await far.approve_mandate(uuid.UUID(m["id"]), none, coop)
    await listing(coop, sp17, "Keo Romeat mango, cooperative lot", "0.52", "500", "50", start)

    c1 = uuid.UUID((await far.register_farm(far.FarmNew(display_name="Srah Chik Orchard", province="Banteay Meanchey", district="Phnom Srok", commune="Srah Chik"), coop))["data"]["id"])
    await far.publish_farm(c1, far.PublishFarm(), coop)
    s_chen = await season(coop, c1, "A1", "1.5", "Keo Chen", today - timedelta(days=150))
    s_rice = await season(coop, c1, "R1", "4", "Phka Rumduol", today - timedelta(days=100))
    f_chen, sp_chen = await supply(coop, s_chen, today - timedelta(days=3), today + timedelta(days=12), "4000", "0.15")
    r = (await hvt.create_readiness(hvt.ReadinessNew(forecast_id=f_chen, available_on=today), coop))["data"]
    await hvt.confirm_readiness(uuid.UUID(r["id"]), none, coop)
    lots: dict[str, Any] = {}
    for grade, gross, tare in (("A", "1240", "40"), ("B", "610", "10")):
        lot = (await lot_api.register_lot(lot_api.LotNew(season_id=s_chen, harvest_on=today, grade=grade, gross=D(gross), tare=D(tare), location="Srah Chik packing shed"), coop))["data"]
        lots[grade] = (await lot_api.release_lot(uuid.UUID(lot["id"]), none, coop))["data"]
    ready = await listing(coop, sp_chen, "Keo Chen mango, picked today", "0.80", "5", "1", today + timedelta(days=12), mode="READY")
    _, sp_rice = await supply(coop, s_rice, today + timedelta(days=40), today + timedelta(days=50), "12000")
    rice = await listing(coop, sp_rice, "Phka Rumduol paddy, new crop", "0.36", "1000", "100", today + timedelta(days=45), grade="B")

    # ---- prices: 0.45, 0.50, 0.60 -> median 0.50 (AC-050)
    for market, amount, ago in (("Serei Saophoan market", "0.45", 2), ("Poipet market", "0.50", 1), ("Phnom Srok market", "0.60", 1)):
        x = (await mkt.create_sample(mkt.SampleNew(crop_id=crop["Keo Romeat"], area="Banteay Meanchey", market=market, grade="A", amount=D(amount), observed_on=today - timedelta(days=ago), source="Trader interview"), buyer))["data"]
        await mkt.submit_sample(uuid.UUID(x["id"]), none, buyer)
        await mkt.review_sample(uuid.UUID(x["id"]), mkt.ReviewSample(), moderator)
    b = (await mkt.generate_bulletin(mkt.GenerateBulletin(crop_id=crop["Keo Romeat"], area="Banteay Meanchey", grade="A"), moderator))["data"]
    await mkt.publish_bulletin(uuid.UUID(b["id"]), none, moderator)
    x = (await mkt.create_sample(mkt.SampleNew(crop_id=crop["Keo Chen"], area="Banteay Meanchey", market="Poipet market", grade="A", unit="crate", amount=D("14"), observed_on=today, source="Phone call"), buyer))["data"]
    await mkt.submit_sample(uuid.UUID(x["id"]), none, buyer)

    # ---- demand, negotiation, auction, orders
    req = (await mkt.create_request(mkt.RequestNew(crop_id=crop["Keo Romeat"], grade="A", quantity=D("4000"), required_on=start, location="Phnom Penh", budget=D("0.55")), buyer))["data"]
    await mkt.publish_request(uuid.UUID(req["id"]), none, buyer)
    await mkt.generate_matches(mkt.GenerateMatches(request_id=req["id"]), buyer)

    h17 = (await res.create_reservation(res.ReservationNew(listing_id=l17, quantity=D("2000")), buyer))["data"]
    o17 = (await res.create_order(res.OrderNew(reservation_id=h17["id"]), buyer))["data"]
    await res.confirm_order(uuid.UUID(o17["id"]), none, farmer)

    offer = (await neg.create_offer(neg.OfferNew(listing_id=l17, request_id=req["id"], quantity=D("1000"), price=D("0.45"), currency="USD", expires_at=now + timedelta(days=5)), buyer))["data"]
    await neg.submit_offer(uuid.UUID(offer["id"]), neg.Versioned(), buyer)
    first = (await db.execute(select(neg.Counter).where(neg.Counter.offer_id == uuid.UUID(offer["id"])))).scalar_one()
    await neg.submit_counter(first.id, neg.CounterTerms(quantity=D("1000"), price=D("0.48"), due_on=start + timedelta(days=2), expires_at=now + timedelta(days=4)), farmer)

    auction = (await neg.open_auction(neg.AuctionOpen(listing_id=rice, closes_at=now + timedelta(days=6), minimum_rate=D("0.34"), increment=D("0.01"), reserve_rate=D("0.36")), coop))["data"]
    bid = (await neg.create_bid(neg.BidNew(auction_id=auction["id"], amount=D("0.37"), quantity=D("5000")), buyer))["data"]
    await neg.submit_bid(uuid.UUID(bid["id"]), neg.Versioned(), buyer)

    hh = (await res.create_reservation(res.ReservationNew(listing_id=ready, quantity=D("10")), household))["data"]
    await res.create_order(res.OrderNew(reservation_id=hh["id"]), household)

    # ---- after the order (M09 to M14)
    finance, dispatcher, driver, inspector = [await _act(db, u) for u in ("finance", "dispatcher", "driver", "inspector")]
    people = {a.cu.id: a for a in (moderator, await _act(db, "moderator2"))}

    async def signed(order: str, seller: Act, rate: str) -> Any:
        g = (await agr.create_agreement(agr.AgreementNew(order_id=order, deposit_rate=D(rate)), seller))["data"]
        g = (await agr.submit_agreement(uuid.UUID(g["id"]), none, seller))["data"]
        for a in (seller, buyer):
            await agr.record_acceptance(agr.AcceptanceNew(agreement_id=g["id"], digest=g["digest"]), a)
        return g

    async def paid(order: str, purpose: str, ref: str) -> None:
        i = (await pay.generate_intent(pay.Generate(order_id=order, purpose=purpose), buyer))["data"]
        p = (await pay.record_payment(pay.PaymentNew(intent_id=i["id"], method="TRANSFER", amount=D(i["amount"]), transfer_ref=ref), buyer))["data"]
        await pay.verify_payment(uuid.UUID(p["id"]), pay.VerifyPayment(statement_ref="Demo statement, line 1"), finance)

    async def bought(kg: str) -> str:
        h = (await res.create_reservation(res.ReservationNew(listing_id=ready, quantity=D(kg)), buyer))["data"]
        o = (await res.create_order(res.OrderNew(reservation_id=h["id"]), buyer))["data"]
        await res.confirm_order(uuid.UUID(o["id"]), none, coop)
        return o["id"]

    async def shipped(order: str, kg: str) -> Any:
        line = (await db.execute(select(res.Allocation).join(res.OrderLine, res.OrderLine.reservation_id == res.Allocation.reservation_id).where(res.OrderLine.order_id == uuid.UUID(order), res.Allocation.lot_id.is_(None), res.Allocation.released_at.is_(None)))).scalars().first()
        await res.assign_allocation(line.id, res.AssignLot(lot_id=lots["A"]["id"], quantity=D(kg)), coop)
        s = (await log.create_shipment(log.ShipmentNew(order_id=order, mode="CARRIER", fee=D("20"), carrier_id=ids["driver"], collect_from=now - timedelta(hours=1), collect_to=now + timedelta(hours=5)), dispatcher))["data"]
        await log.scan_cargo(log.Scan(shipment_id=s["id"], lot=lots["A"]["qr_ref"], quantity=D(kg), package_count=int(D(kg) / 10)), dispatcher)
        await log.plan_shipment(uuid.UUID(s["id"]), log.PlanAction(approve_fee=True), buyer)
        await log.dispatch_shipment(uuid.UUID(s["id"]), log.Dispatch(), driver)
        return s

    # The Appendix I order: signed, waiting for the deposit.
    await signed(o17["id"], farmer, "0.20")

    # A finished trade: 400 kg delivered, 380 kg accepted, invoiced, paid and reviewed.
    o1 = await bought("400")
    await signed(o1, coop, "0.20")
    await paid(o1, "DEPOSIT", "DEMO-DEP-0001")
    s1 = await shipped(o1, "400")
    proof = (await log.record_proof(log.ProofNew(shipment_id=s1["id"], result="DELIVERED", recipient_ref="Store keeper, gate 2", proof_ref="demo:arrival-photo"), driver))["data"]
    await log.verify_proof(uuid.UUID(proof["id"]), log.Verify(), buyer)
    i1 = (await qlt.open_inspection(qlt.InspectionOpen(order_id=o1, lot_id=lots["A"]["id"]), inspector))["data"]
    for c in i1["criteria"]:
        await qlt.record_finding(qlt.FindingNew(inspection_id=i1["id"], criterion=c["name"], observed="As agreed", outcome="PASS"), inspector)
    await qlt.submit_inspection(uuid.UUID(i1["id"]), qlt.InspectionSubmit(), inspector)
    d1 = (await qlt.create_decision(qlt.DecisionNew(inspection_id=i1["id"], accepted=D("380"), rejected=D("20"), reason="Two crates bruised in transport", disposition="RETURN", disposition_ref="Return note 1"), inspector))["data"]
    await qlt.submit_decision(uuid.UUID(d1["id"]), none, inspector)
    await qlt.finalize_decision(uuid.UUID(d1["id"]), none, buyer)
    v1 = (await pay.create_invoice(pay.InvoiceNew(order_id=o1), finance))["data"]
    await pay.issue_invoice(uuid.UUID(v1["id"]), none, finance)
    await paid(o1, "BALANCE", "DEMO-BAL-0001")
    await res.complete_order(uuid.UUID(o1), none, coop)
    for a, stars, text in ((buyer, 5, "Good fruit, honest weights"), (coop, 4, "Paid on time")):
        r = (await rat.create_review(rat.ReviewNew(order_id=o1, stars=stars, text=text), a))["data"]
        await rat.submit_review(uuid.UUID(r["id"]), none, a)

    # A trade on the road, so that the driver, the inspector and the buyer have work to do.
    o2 = await bought("300")
    await signed(o2, coop, "0.10")
    await paid(o2, "DEPOSIT", "DEMO-DEP-0002")
    await shipped(o2, "300")

    # A closed complaint with a warning, which the reported farm may appeal.
    c1_case = (await rat.open_complaint(rat.ComplaintOpen(category="MISLEADING_PRICE", description="The price on the phone differed from the listing", listing_id=l17), household))["data"]
    await rat.close_complaint(uuid.UUID(c1_case["id"]), rat.ComplaintClose(action="WARNING", outcome="Quote only the listed price"), people[uuid.UUID(c1_case["owner_id"])])
