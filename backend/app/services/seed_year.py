"""Idempotent 12-month operational data seeder for KampuFarm.

Populates 1 full year of realistic multi-province farms, seasons, forecasts,
listings, verified price bulletins, completed orders, issued/settled invoices,
and confirmed deposit + balance payments so Dashboard charts (TODAY/7D/MTD/YTD),
Reports, Double-Entry Journal, Public Storefront, and Mobile App have rich data.

Usage:
    python -m app.services.seed_year
"""
import asyncio
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal as D
import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import clock
from app.core.database import AsyncSessionLocal
from app.models.access import Organization
from app.models.auth import User
from app.models.farming import Crop, Farm, Plot, Season
from app.models.finance import Invoice, Payment
from app.models.harvest import Forecast, SupplyPool
from app.models.market import Listing, PriceBulletin
from app.models.search_copy import refresh as refresh_search_copy
from app.models.trade import Order, OrderLine, Reservation
from app.services.resource import next_doc_no

REGIONAL_FARMS = [
    ("Battambang Rice Collective", "Battambang", "Thma Koul", "Ta Pung"),
    ("Kampot Durian & Pepper Estate", "Kampot", "Tuek Chhou", "Makprang"),
    ("Kampong Cham Highland Orchard", "Kampong Cham", "Chamkar Leu", "Bos Khnor"),
]

# Monthly seasonal volume & price patterns across 12 months (index 0 = 11 months ago .. 11 = current month)
MONTHLY_PROFILES = [
    ("Keo Romeat", "Banteay Meanchey", "A", D("1800"), D("0.52"), 2),
    ("Phka Rumduol", "Battambang", "A", D("4200"), D("0.38"), 2),
    ("Keo Chen", "Kampong Cham", "A", D("1500"), D("0.78"), 2),
    ("Kampot", "Kampot", "A", D("950"), D("3.40"), 2),
    ("Kampot Black", "Kampot", "A", D("320"), D("8.50"), 2),
    ("Keo Romeat", "Banteay Meanchey", "B", D("2400"), D("0.44"), 2),
    ("Phka Rumduol", "Battambang", "B", D("5000"), D("0.35"), 2),
    ("Kampot", "Kampot", "A", D("1100"), D("3.25"), 2),
    ("Keo Chen", "Kampong Cham", "A", D("1750"), D("0.82"), 2),
    ("Kampot Black", "Kampot", "A", D("400"), D("8.80"), 2),
    ("Phka Rumduol", "Battambang", "A", D("4600"), D("0.40"), 3),
    ("Keo Romeat", "Banteay Meanchey", "A", D("2200"), D("0.55"), 3),
]


def _month_date(today: date, months_ago: int, day: int = 12) -> date:
    y = today.year
    m = today.month - months_ago
    while m <= 0:
        m += 12
        y -= 1
    return date(y, m, min(day, 28))


async def seed_one_year(db: AsyncSession) -> dict[str, int]:
    # Idempotency guard: skip if 1-year historical invoices already exist
    existing_yr = (
        await db.execute(select(func.count(Payment.id)).where(Payment.transfer_ref.like("YR26-%")))
    ).scalar_one()
    if existing_yr and existing_yr >= 20:
        return {"skipped": 1, "existing_payments": int(existing_yr)}

    now = clock.now()
    today = clock.today()

    users = {u.username: u for u in (await db.execute(select(User))).scalars().all()}
    orgs = {o.name_en: o for o in (await db.execute(select(Organization))).scalars().all()}
    crops = {c.variety: c for c in (await db.execute(select(Crop))).scalars().all()}

    farmer_org = orgs.get("Sok Lina Family Farm")
    coop_org = orgs.get("Phnom Srok Fruit Cooperative")
    buyer_org = orgs.get("Dara Fresh Wholesale")
    finance_user = users.get("finance") or users["admin"]
    farmer_user = users.get("farmer") or users["admin"]
    coop_user = users.get("coop") or users["admin"]
    buyer_user = users.get("buyer") or users["admin"]

    if not (farmer_org and coop_org and buyer_org and crops):
        raise RuntimeError("Base demo seed must run before seed_one_year")

    # 1. Create additional verified farms across 3 more provinces
    farms_by_province: dict[str, Farm] = {}
    for f in (await db.execute(select(Farm))).scalars().all():
        farms_by_province.setdefault(f.province, f)

    for idx, (name, prov, dist, comm) in enumerate(REGIONAL_FARMS):
        if prov in farms_by_province:
            continue
        owner_org = coop_org if idx % 2 == 0 else farmer_org
        owner_user = coop_user if idx % 2 == 0 else farmer_user
        farm = Farm(
            organization_id=owner_org.id,
            display_name=name,
            province=prov,
            district=dist,
            commune=comm,
            public_area=f"{dist}, {prov}",
            verified=True,
            published_at=now - timedelta(days=360),
            created_by=owner_user.id,
        )
        db.add(farm)
        await db.flush()
        farms_by_province[prov] = farm

    # 2. Seed 6 upcoming monthly forecasts + live published listings across all 5 crops & 4 provinces
    live_specs = [
        ("Battambang", "Phka Rumduol", "A", D("14000"), D("0.40"), "FORWARD", 20, 45, "Premium Battambang Phka Rumduol Jasmine Rice"),
        ("Kampot", "Kampot", "A", D("3200"), D("3.45"), "READY", 2, 22, "Kampot Mon Thong Durian, orchard select"),
        ("Kampot", "Kampot Black", "A", D("1200"), D("8.60"), "READY", 1, 30, "GI Kampot Black Pepper, sun-dried"),
        ("Kampong Cham", "Keo Chen", "A", D("6500"), D("0.82"), "FORWARD", 55, 85, "Kampong Cham Keo Chen Mango, next wave"),
        ("Banteay Meanchey", "Keo Romeat", "A", D("11500"), D("0.54"), "FORWARD", 85, 115, "Late-season Keo Romeat Mango export lot"),
        ("Battambang", "Phka Rumduol", "A", D("18000"), D("0.39"), "FORWARD", 120, 150, "Mid-year Battambang fragrant paddy harvest"),
        ("Kampot", "Kampot", "A", D("4500"), D("3.30"), "FORWARD", 155, 185, "Peak-season Kampot Durian forward allocation"),
    ]
    created_listings = 0
    for i, (prov, variety, grade, est_kg, rate, mode, start_off, end_off, headline) in enumerate(live_specs, 1):
        crop_obj = crops.get(variety)
        farm_obj = farms_by_province.get(prov)
        if not crop_obj or not farm_obj:
            continue
        plot = Plot(
            farm_id=farm_obj.id,
            plot_code=f"YR-{i:02d}",
            area_ha=D("3.50"),
            created_by=coop_user.id,
        )
        db.add(plot)
        await db.flush()

        season = Season(
            doc_no=await next_doc_no(db, "SEA"),
            status="OPEN",
            farm_id=farm_obj.id,
            plot_id=plot.id,
            crop_id=crop_obj.id,
            owner_id=coop_user.id,
            planted_on=today - timedelta(days=90),
            area_ha=D("3.50"),
            created_by=coop_user.id,
        )
        db.add(season)
        await db.flush()

        start_on = today + timedelta(days=start_off)
        end_on = today + timedelta(days=end_off)
        fc = Forecast(
            doc_no=await next_doc_no(db, "FCT"),
            status="PUBLISHED",
            season_id=season.id,
            revision=1,
            start_on=start_on,
            end_on=end_on,
            estimate=est_kg,
            reserve_rate=D("0.10"),
            source="FARMER",
            confirmed_at=now - timedelta(days=5),
            created_by=coop_user.id,
        )
        db.add(fc)
        await db.flush()

        cap = (est_kg * D("0.90")).quantize(D("0.01"))
        pool = SupplyPool(
            code=await next_doc_no(db, "SP"),
            season_id=season.id,
            forecast_id=fc.id,
            cap=cap,
            phase="FORECAST",
            revision=1,
            created_by=coop_user.id,
        )
        db.add(pool)
        await db.flush()

        lst = Listing(
            doc_no=await next_doc_no(db, "LST"),
            status="PUBLISHED",
            seller_id=farm_obj.organization_id,
            pool_id=pool.id,
            crop_id=crop_obj.id,
            headline=headline,
            mode=mode,
            minimum=D("100"),
            step=D("50"),
            rate=rate,
            currency="USD",
            grade=grade,
            expires_at=datetime(end_on.year, end_on.month, end_on.day, 17, tzinfo=timezone.utc),
            terms={"fulfillment": ["PICKUP", "DELIVERY"]},
            created_by=coop_user.id,
        )
        db.add(lst)
        created_listings += 1

    await db.flush()

    # 3. Seed 12 months of historical settled orders, invoices, payments, and price bulletins
    first_pool = (await db.execute(select(SupplyPool).limit(1))).scalar_one()
    first_listing = (await db.execute(select(Listing).limit(1))).scalar_one()

    created_invoices = 0
    created_payments = 0
    created_bulletins = 0

    for idx, (variety, prov, grade, base_qty, rate, tx_count) in enumerate(MONTHLY_PROFILES):
        months_ago = 11 - idx
        crop_obj = crops.get(variety) or next(iter(crops.values()))
        farm_obj = farms_by_province.get(prov) or next(iter(farms_by_province.values()))

        # Monthly verified price bulletin
        period_on = _month_date(today, months_ago, day=15)
        existing_b = (
            await db.execute(
                select(PriceBulletin.id).where(
                    PriceBulletin.crop_id == crop_obj.id,
                    PriceBulletin.area == prov,
                    PriceBulletin.grade == grade,
                    PriceBulletin.currency == "USD",
                    PriceBulletin.unit == "kg",
                    PriceBulletin.period_on == period_on,
                )
            )
        ).first()
        if not existing_b:
            db.add(
                PriceBulletin(
                    crop_id=crop_obj.id,
                    area=prov,
                    grade=grade,
                    currency="USD",
                    unit="kg",
                    period_on=period_on,
                    median=rate,
                    sample_count=5 + (idx % 4),
                    published_at=datetime(period_on.year, period_on.month, period_on.day, 9, tzinfo=timezone.utc),
                    created_by=finance_user.id,
                )
            )
            created_bulletins += 1

        # Create 2–3 settled orders/invoices/payments per month (including recent 7D and TODAY for the last month)
        for t in range(tx_count):
            if months_ago == 0 and t == tx_count - 1:
                tx_dt = now - timedelta(hours=2)
            elif months_ago == 0 and t == tx_count - 2:
                tx_dt = now - timedelta(days=3)
            else:
                d = _month_date(today, months_ago, day=5 + t * 8)
                tx_dt = datetime(d.year, d.month, d.day, 10, 30, tzinfo=timezone.utc)

            qty = (base_qty * (D("0.85") + D("0.15") * D(t))).quantize(D("0.01"))
            merch = (qty * rate).quantize(D("0.01"))
            freight = D("35.00")
            tax = D("0.00")
            deposit = (merch * D("0.20")).quantize(D("0.01"))
            due = (merch + freight + tax - deposit).quantize(D("0.01"))
            # Leave the newest TODAY invoice partially paid so dashboard shows realistic AR vs Collected
            is_today_open = (months_ago == 0 and t == tx_count - 1)
            paid_amt = (due * D("0.50")).quantize(D("0.01")) if is_today_open else due

            rsv = Reservation(
                doc_no=await next_doc_no(db, "RSV"),
                status="CONFIRMED",
                listing_id=first_listing.id,
                pool_id=first_pool.id,
                buyer_id=buyer_org.id,
                seller_id=farm_obj.organization_id,
                quantity=qty,
                unit_price=rate,
                currency="USD",
                expires_at=tx_dt + timedelta(minutes=15),
                source_kind="LISTING",
                source_ref=first_listing.doc_no,
                source_revision=1,
                operation_key=f"yr26-rsv-{idx}-{t}-{uuid.uuid4().hex[:6]}",
                created_at=tx_dt,
                updated_at=tx_dt,
                created_by=buyer_user.id,
            )
            db.add(rsv)
            await db.flush()

            order = Order(
                doc_no=await next_doc_no(db, "KF"),
                status="CONFIRMED" if is_today_open else "COMPLETED",
                reservation_id=rsv.id,
                buyer_id=buyer_org.id,
                seller_id=farm_obj.organization_id,
                kind="FORWARD",
                total=merch,
                currency="USD",
                placed_at=tx_dt,
                advance_received=deposit,
                created_at=tx_dt,
                updated_at=tx_dt,
                created_by=buyer_user.id,
            )
            db.add(order)
            await db.flush()

            db.add(
                OrderLine(
                    order_id=order.id,
                    reservation_id=rsv.id,
                    listing_id=first_listing.id,
                    qty=qty,
                    unit="kg",
                    unit_price=rate,
                    amount=merch,
                    grade=grade,
                    state="CURRENT",
                    revision=1,
                    snapshot={"crop_en": crop_obj.name_en, "variety": crop_obj.variety, "farm": farm_obj.display_name, "province": prov},
                    created_at=tx_dt,
                    updated_at=tx_dt,
                    created_by=buyer_user.id,
                )
            )

            inv = Invoice(
                doc_no=await next_doc_no(db, "INV"),
                status="ISSUED" if is_today_open else "SETTLED",
                order_id=order.id,
                accepted_qty=qty,
                merchandise=merch,
                freight=freight,
                tax=tax,
                deposit=deposit,
                due=due,
                paid=paid_amt,
                currency="USD",
                lines=[{"crop": crop_obj.name_en, "variety": variety, "qty": float(qty), "rate": float(rate), "amount": float(merch)}],
                revision=1,
                issued_at=tx_dt,
                settled_at=None if is_today_open else tx_dt + timedelta(hours=4),
                created_at=tx_dt,
                updated_at=tx_dt,
                created_by=finance_user.id,
            )
            db.add(inv)
            created_invoices += 1

            # Deposit payment
            db.add(
                Payment(
                    order_id=order.id,
                    purpose="DEPOSIT",
                    method="TRANSFER",
                    amount=deposit,
                    currency="USD",
                    transfer_ref=f"YR26-DEP-{idx:02d}-{t}",
                    receiver_ref="KAMPUFARM-PILOT",
                    provider="KHQR",
                    actor_id=buyer_user.id,
                    received_at=tx_dt,
                    confirmed_at=tx_dt + timedelta(minutes=20),
                    verified_by=finance_user.id,
                    statement_ref=f"STMT-{tx_dt.strftime('%Y%m')}-{idx:02d}{t}D",
                    result="APPLIED",
                    created_at=tx_dt,
                    created_by=finance_user.id,
                )
            )
            created_payments += 1

            # Balance payment
            db.add(
                Payment(
                    order_id=order.id,
                    purpose="BALANCE",
                    method="TRANSFER" if t % 2 == 0 else "CASH",
                    amount=paid_amt,
                    currency="USD",
                    transfer_ref=f"YR26-BAL-{idx:02d}-{t}",
                    receiver_ref="KAMPUFARM-PILOT",
                    provider="KHQR" if t % 2 == 0 else "CASH",
                    actor_id=buyer_user.id,
                    received_at=tx_dt + timedelta(hours=3),
                    confirmed_at=tx_dt + timedelta(hours=4),
                    verified_by=finance_user.id,
                    statement_ref=f"STMT-{tx_dt.strftime('%Y%m')}-{idx:02d}{t}B",
                    result="APPLIED",
                    created_at=tx_dt + timedelta(hours=3),
                    created_by=finance_user.id,
                )
            )
            created_payments += 1

    await db.execute(refresh_search_copy())
    await db.commit()
    return {
        "listings_created": created_listings,
        "bulletins_created": created_bulletins,
        "invoices_created": created_invoices,
        "payments_created": created_payments,
    }


async def main() -> None:
    async with AsyncSessionLocal() as db:
        summary = await seed_one_year(db)
        print("1-Year Seed Summary:", summary)


if __name__ == "__main__":
    asyncio.run(main())
