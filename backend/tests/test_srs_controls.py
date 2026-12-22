"""Nightly ledger checks, exchange rates, retries, public supply, import and database row security."""
from datetime import timedelta
from decimal import Decimal
import json
import uuid

import pytest
from sqlalchemy import func, select, text, update
from sqlalchemy.exc import DBAPIError

from app.core import clock
from app.core.database import AsyncSessionLocal, engine
from app.models import row_security
from app.models.access import AlertTask, Organization
from app.models.auth import BackgroundJobRun, Notification, User
from app.models.contract import Agreement
from app.models.finance import Payment
from app.models.harvest import Lot
from app.models.oversight import Delivery, ReconciliationException, Subscription
from app.models.trade import Order
from app.services import alerts, reconcile, telegram
from app.tools import import_data
from tests.kit import admin, inbox, later, person, trade

pytestmark = pytest.mark.asyncio
PG = engine.dialect.name == "postgresql"


# ---------------------------------------------------------------- who sees what
async def test_journal_shows_only_your_own_trades(client):
    boss = await admin(client)
    everything = await boss.get("/reports/journal")
    assert everything["entry_count"] > 0 and everything["balanced"]
    assert {e["account"] for e in everything["entries"]} <= {"101", "110", "210", "220", "230", "400"}
    for role, kind in (("BUYER", "BUSINESS_BUYER"), ("FARMER", "HOUSEHOLD_FARMER")):
        assert (await (await person(client, role, kind)).get("/reports/journal"))["entry_count"] == 0
    assert (await (await person(client, "BUYER")).get("/reports/journal"))["entry_count"] == 0  # no organization at all
    # a real party still sees its own order
    async with AsyncSessionLocal() as db:
        ref = everything["entries"][0]["order"]
        o = (await db.execute(select(Order).where(Order.doc_no == ref))).scalar_one()
    mine = await (await person(client, "BUYER", org=str(o.buyer_id))).get("/reports/journal")
    assert 0 < mine["entry_count"] and ref in {e["order"] for e in mine["entries"]}


async def test_public_supply_is_complete_and_honest(client):
    t = await trade(client)
    old = (await client.get(f"/api/v1/public/storefront?crop_id={t.crop}")).json()["data"]
    assert [x["id"] for x in old["listings"]] == [t.listing] and old["stats"]["available_listings"] == 1
    # newer listings do not push an older one out of the search
    for _ in range(3):
        await trade(client)
    head = (await client.get("/api/v1/public/storefront?limit=1")).json()["data"]
    assert len(head["listings"]) == 1 and head["stats"]["available_listings"] >= 4
    word = (await t.farmer.get(f"/listings/{t.listing}"))["doc_no"]
    assert [x["id"] for x in (await client.get("/api/v1/public/storefront", params={"q": word})).json()["data"]["listings"]] == [t.listing]
    assert (await client.get("/api/v1/public/storefront", params={"q": "100%_"})).json()["data"]["listings"] == []
    pins = (await client.get("/api/v1/public/map")).json()["data"]["pins"]
    assert {"province", "latitude", "longitude", "listing_count", "available_kg", "crop_count"} == set(pins[0])
    async with AsyncSessionLocal() as db:
        await db.execute(update(Organization).where(Organization.id == uuid.UUID(t.farmer.org)).values(active=False))
        await db.commit()
    gone = (await client.get(f"/api/v1/public/storefront?crop_id={t.crop}")).json()["data"]
    assert gone["listings"] == [] and gone["stats"]["available_listings"] == 0


async def test_error_codes_of_section_18(client):
    r = await client.get("/api/v1/auth/me")
    assert (r.status_code, r.json()["error"]["code"]) == (401, "SESSION_EXPIRED")  # 412 VERSION_CHANGED is checked with FR-037


# ---------------------------------------------------------------- retries
async def test_deadlock_is_retried_with_the_same_key(client, monkeypatch):
    from app.services import capacity

    t = await trade(client)
    real, calls = capacity.lock_pools, []

    class Deadlock(Exception):
        sqlstate = "40P01"

    def failing(times):
        async def lock_pools(*a, **k):
            calls.append(1)
            if len(calls) <= times:
                raise DBAPIError("SELECT", {}, Deadlock())
            return await real(*a, **k)
        return lock_pools

    monkeypatch.setattr(capacity, "lock_pools", failing(2))
    h = await t.hold(500, key="deadlock-1")
    assert len(calls) == 3 and (await t.claims())["held"] == 500
    assert (await t.hold(500, key="deadlock-1"))["id"] == h["id"] and (await t.claims())["held"] == 500
    calls.clear()
    monkeypatch.setattr(capacity, "lock_pools", failing(99))
    await t.hold(500, key="deadlock-2", expect=(503, "TRY_AGAIN"))
    assert len(calls) == 3
    monkeypatch.setattr(capacity, "lock_pools", real)
    await t.hold(500, key="deadlock-2")  # the failed key is free again
    assert (await t.claims())["held"] == 1000


async def test_operations_hear_about_a_failed_chat_message(client, monkeypatch):
    async def refused(*_a, **_k):
        return telegram.Result(False, permanent=True, error="bot was blocked")

    monkeypatch.setattr(telegram, "send", refused)
    boss, p = await admin(client), await person(client, "BUYER")
    async with AsyncSessionLocal() as db:
        s = Subscription(user_id=uuid.UUID(p.user_id), channel="TELEGRAM", destination_ref=uuid.uuid4().hex[:12], consent_at=clock.now())
        db.add(s)
        await db.flush()
        for i in range(2):
            n = Notification(user_id=s.user_id, title="x", message="", event_type="ORDER")
            db.add(n)
            await db.flush()
            db.add(Delivery(notification_id=n.id, subscription_id=s.id, channel="TELEGRAM", optional=False, next_at=clock.now()))
        await db.commit()
        await alerts.send_deliveries(db)
        n = (await db.execute(select(func.count(AlertTask.id)).where(AlertTask.dedupe_key == f"delivery-failed:{s.id}:{clock.today()}:{boss.user_id}"))).scalar_one()
        assert n == 1
    assert await inbox(boss, "could not be delivered")


# ---------------------------------------------------------------- nightly checks
async def test_nightly_check_finds_each_difference_once(client):
    t = await trade(client)
    lot = await t.lot(1000)
    o = await t.order(500)
    async with AsyncSessionLocal() as db:
        clean = {x[1] for x in [*await reconcile.check_lots(db), *await reconcile.check_money(db)]}
        assert uuid.UUID(lot["id"]) not in clean and uuid.UUID(o["id"]) not in clean
        await db.execute(update(Lot).where(Lot.id == uuid.UUID(lot["id"])).values(usable=990))
        await db.execute(update(Order).where(Order.id == uuid.UUID(o["id"])).values(advance_received=25))
        await db.execute(BackgroundJobRun.__table__.delete().where(BackgroundJobRun.job_name == "reconcile_ledgers"))
        await db.commit()
    finance = await person(client, "FINANCE_OFFICER")
    assert await inbox(finance, "nightly check")
    rows = {(x["kind"], x["source_id"]): x for x in await finance.get("/reconciliations", page_size=100)}
    x = rows["LOT", lot["id"]]
    assert (x["expected"], x["actual"], x["difference"], x["state"]) == ("1000", "990", "-10", "OPEN") and ("ADVANCE", o["id"]) in rows
    async with AsyncSessionLocal() as db:
        assert (await reconcile.run(db))[1] == 0
        await db.rollback()
    await t.farmer.get(f"/reconciliations/{x['id']}", (404, "RESOURCE_UNAVAILABLE"))
    await t.farmer.post(f"/reconciliations/{x['id']}/resolve", {"resolution": "looks fine"}, 403)
    done = await finance.post(f"/reconciliations/{x['id']}/resolve", {"resolution": "Scale corrected with a new reading"})
    assert done["state"] == "RESOLVED"
    await finance.post(f"/reconciliations/{x['id']}/resolve", {"resolution": "again"}, (409, "INVALID_STATE"))
    async with AsyncSessionLocal() as db:
        await db.execute(update(Lot).where(Lot.id == uuid.UUID(lot["id"])).values(usable=1000))
        await db.execute(update(Order).where(Order.id == uuid.UUID(o["id"])).values(advance_received=0))
        await db.commit()


# ---------------------------------------------------------------- exchange rates (LOC-06)
async def test_exchange_rate_has_source_period_and_needs_renewed_consent(client):
    finance, t = await person(client, "FINANCE_OFFICER"), await trade(client)
    body = {"rate": "4120", "source": "National Bank of Cambodia", "expires_at": (clock.now() + timedelta(hours=6)).isoformat()}
    await t.farmer.post("/settings/exchange-rates", body, 403)
    await finance.post("/settings/exchange-rates", {"rate": "4120"}, 422)
    await finance.post("/settings/exchange-rates", {**body, "effective_at": "2020-01-01T00:00:00Z"}, (422, "INVALID_WINDOW"))
    r = await finance.post("/settings/exchange-rates", body)
    assert (r["state"], r["direction"]) == ("ACTIVE", "USD/KHR") and r["approved_by"] == finance.user_id
    o = await t.order(500, confirm=False)
    assert Decimal(o["currency_rate"]) == 4120
    g = await t.farmer.post("/agreements", {"order_id": o["id"]})
    assert g["terms"]["exchange_rate"]["source"] == "National Bank of Cambodia"
    g = await t.farmer.post(f"/agreements/{g['id']}/submit")
    later(hours=7)
    assert (await t.buyer.get("/settings/public"))["exchange_rate_khr"] is None  # never an older rate
    await t.buyer.post("/acceptances/record", {"agreement_id": g["id"], "digest": g["digest"]}, (409, "QUOTE_EXPIRED"))
    await finance.post("/settings/exchange-rates", {"rate": "4100", "source": "National Bank of Cambodia"})
    g2 = await t.farmer.patch(f"/agreements/{g['id']}", {"row_version": g["row_version"]})
    assert g2["digest"] != g["digest"] and g2["revision"] == g["revision"] + 1
    for who in (t.buyer, t.farmer):
        x = await who.post("/acceptances/record", {"agreement_id": g["id"], "digest": g2["digest"]})
    assert x["agreement_status"] in ("SIGNED", "ACTIVE")
    assert Decimal((await t.buyer.get(f"/orders/{o['id']}"))["currency_rate"]) == 4120  # frozen
    async with AsyncSessionLocal() as db:  # the clock goes back for the next tests
        await db.execute(text("DELETE FROM exchange_rates WHERE source = 'National Bank of Cambodia'"))
        await db.commit()


# ---------------------------------------------------------------- import (Appendix L)
def _files(folder, **changes):
    files = {
        "organizations": "source_id,kind,name_en,name_km,province\nS1,COOPERATIVE,Srah Chik Coop,សហគមន៍ស្រះជីក,Banteay Meanchey\nB1,BUSINESS_BUYER,Fresh Export,ហ្វ្រេសអ៊ិចផត,Phnom Penh\n",
        "farms": "source_id,organization_id,name,province,district,commune\nF1,S1,Old Farm,Banteay Meanchey,Phnom Srok,Srah Chik\n",
        "plots": "source_id,farm_id,plot_code,area_ha\nP1,F1,A1,2\n",
        "seasons": "source_id,plot_id,crop,variety,planted_on,area_ha\nN1,P1,{crop},{variety},2026-08-01,2\n",
        "supply": "source_id,season_id,start_on,end_on,estimate,unit,reserve_rate\nU1,N1,2027-01-15,2027-01-20,១០,t,0.10\n",
        "commitments": "source_id,supply_id,buyer_id,grade,quantity,unit,unit_price,currency,ordered_on,advance,advance_reference\nC1,U1,B1,A,2,t,500,USD,2026-12-01,200,TRF-1\nC2,U1,B1,A,1500,kg,0.50,USD,2026-12-02,,\n",
        "controls": "seller_id,crop,currency,quantity_kg,amount,advance\nS1,{crop},USD,3500,1750,200\n",
    }
    crop = changes.pop("crop")
    for name, body in {**files, **changes}.items():
        (folder / f"{name}.csv").write_text(body.replace("{crop}", crop["name_en"]).replace("{variety}", crop["variety"]), encoding="utf-8")


async def test_import_trial_quarantine_controls_and_rerun(client, tmp_path):
    boss = await admin(client)
    t = await trade(client, listing=False)
    crop = await boss.get(f"/crops/{t.crop}")
    source = f"OLD-{uuid.uuid4().hex[:6]}"

    async def go(commit):
        async with AsyncSessionLocal() as db:
            u = (await db.execute(select(User).where(User.username == "admin"))).scalar_one()
            return await import_data.run(db, tmp_path, source, u, commit)

    async def orgs():
        async with AsyncSessionLocal() as db:
            return (await db.execute(select(func.count(Organization.id)))).scalar_one()

    before = await orgs()
    bad = "source_id,farm_id,plot_code,area_ha\nP1,F1,A1,2\nP1,F1,A2,2\nP3,F9,A3,2\nP4,F1,A4,\"1,5\"\n"
    _files(tmp_path, crop=crop, plots=bad, controls="seller_id,crop,currency,quantity_kg,amount,advance\nS1,{crop},USD,3500,1751,200\n")
    r = await go(True)
    assert not r.saved and [(q["line"], q["file"]) for q in r.quarantine] == [(3, "plots.csv"), (4, "plots.csv"), (5, "plots.csv")]
    assert "more than once" in r.quarantine[0]["reason"] and "F9" in r.quarantine[1]["reason"]
    assert [(d["measure"], d["difference"]) for d in r.differences] == [("amount", "-1")]
    assert await orgs() == before
    (tmp_path / "plots.csv").write_bytes("source_id,farm_id,plot_code,area_ha\nP1,F1,é,2\n".encode("latin-1"))
    assert "UTF-8" in (await go(True)).quarantine[0]["reason"]

    _files(tmp_path, crop=crop)
    trial = await go(False)
    assert trial.clean and not trial.saved and await orgs() == before
    r = await go(True)
    assert r.saved and r.created == {"organizations": 2, "farms": 1, "plots": 1, "seasons": 1, "supply": 1, "commitments": 2} and await orgs() == before + 2
    again = await go(True)
    assert again.saved and not again.created and again.skipped["commitments"] == 2 and await orgs() == before + 2
    _files(tmp_path, crop=crop, farms="source_id,organization_id,name,province,district,commune\nF1,S1,New Name,Banteay Meanchey,Phnom Srok,Srah Chik\n")
    assert "changed after it was imported" in (await go(True)).quarantine[0]["reason"]
    async with AsyncSessionLocal() as db:  # the imported ledgers agree
        pay = (await db.execute(select(Payment).where(Payment.transfer_ref == f"{source}:TRF-1".upper()))).scalar_one()
        o = await db.get(Order, pay.order_id)
        assert (o.status, o.advance_received, o.total) == ("CONFIRMED", 200, 1000)
        assert o.id not in {x[1] for x in await reconcile.check_money(db)}
        from app.services.capacity import drifted_pools
        pool = (await db.execute(text("SELECT p.id FROM supply_pools p JOIN reservations r ON r.pool_id = p.id WHERE r.id = :r"), {"r": o.reservation_id if PG else o.reservation_id.hex})).scalar_one()
        assert uuid.UUID(str(pool)) not in await drifted_pools(db)
    import_data.write_result(tmp_path, r)
    assert json.loads((tmp_path / "result.json").read_text(encoding="utf-8"))["saved"] is True


# ---------------------------------------------------------------- row-level security (SRS 12.3)
@pytest.mark.skipif(not PG, reason="PostgreSQL only")
async def test_database_hides_other_organizations(client):
    t = await trade(client)
    o = await t.order(500, confirm=False)
    g = await t.farmer.post("/agreements", {"order_id": o["id"]})
    stranger = await person(client, "BUYER", "BUSINESS_BUYER")

    async def seen(who):
        async with AsyncSessionLocal() as db:
            await row_security.restrict(db, uuid.UUID(who.org), uuid.UUID(who.user_id))
            n = (await db.execute(select(func.count(Agreement.id)).where(Agreement.id == uuid.UUID(g["id"])))).scalar_one()
            await db.commit()  # the next transaction is restricted again
            assert (await db.execute(select(func.count(Agreement.id)).where(Agreement.id == uuid.UUID(g["id"])))).scalar_one() == n
            return n

    assert (await seen(t.buyer), await seen(t.farmer), await seen(stranger)) == (1, 1, 0)
    async with AsyncSessionLocal() as db:
        await row_security.restrict(db, uuid.UUID(stranger.org), uuid.UUID(stranger.user_id))
        assert (await db.execute(text("SELECT current_user"))).scalar_one() == row_security.ROLE
        for sql in ("UPDATE audit_logs SET action = 'x'", "DELETE FROM movements"):
            with pytest.raises(DBAPIError):
                await db.execute(text(sql))
            await db.rollback()
        async with row_security.unrestricted(db):
            assert (await db.execute(select(func.count(Agreement.id)).where(Agreement.id == uuid.UUID(g["id"])))).scalar_one() == 1
        assert (await db.execute(select(func.count(Agreement.id)))).scalar_one() == 0
    async with AsyncSessionLocal() as db:  # a pooled connection keeps nothing
        assert (await db.execute(text("SELECT current_user"))).scalar_one() != row_security.ROLE


@pytest.mark.skipif(not PG, reason="PostgreSQL only")
async def test_requests_of_traders_run_restricted(client, monkeypatch):
    seen = []
    real = row_security.restrict

    async def spy(db, org, user):
        await real(db, org, user)
        seen.append((await db.execute(text("SELECT current_user"))).scalar_one())

    monkeypatch.setattr(row_security, "restrict", spy)
    await (await person(client, "BUYER", "BUSINESS_BUYER")).get("/orders")
    await (await admin(client)).get("/orders")
    assert seen == [row_security.ROLE]
