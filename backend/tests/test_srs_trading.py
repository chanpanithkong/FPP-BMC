"""Acceptance criteria AC-052 to AC-069 (M07 negotiation, M08 reservations and orders) and platform rules."""
import asyncio
from decimal import Decimal as D
import glob
import re
import uuid

import pytest
from sqlalchemy import update

from app.core.database import AsyncSessionLocal
from app.models.harvest import SupplyPool
from app.models.trade import Order
from tests.kit import Api, admin, at, deliver_alerts, later, person, trade

pytestmark = pytest.mark.asyncio
TERMS = {"due_on": "2027-01-16", "expires_at": "2026-12-24T00:00:00Z"}


async def offer(t, qty="1000", price="0.45", submit=True, expect=200):
    o = await t.buyer.post("/offers", {"listing_id": t.listing, "quantity": qty, "price": price, "currency": "USD", "expires_at": "2026-12-25T00:00:00Z"})
    return await t.buyer.post(f"/offers/{o['id']}/submit", {}, expect) if submit else o


# ------------------------------------------------------------------ M07 offers
async def test_ac052_offer_validation(client):
    t = await trade(client)
    await offer(t, "400", expect=(422, "QUANTITY_BELOW_MINIMUM"))
    await offer(t, "525", expect=(422, "QUANTITY_STEP_INVALID"))
    good = {"listing_id": t.listing, "quantity": "500", "price": "1", "currency": "USD", "expires_at": "2026-12-25T00:00:00Z"}
    await t.buyer.post("/offers", {**good, "price": "0"}, 422)
    await t.buyer.post("/offers", {**good, "currency": "KHR"}, (422, "CURRENCY_MISMATCH"))
    await t.buyer.post("/offers", {**good, "expires_at": "2026-12-01T00:00:00Z"}, (422, "INVALID_EXPIRY"))
    d = await offer(t, submit=False)
    await t.farmer.get(f"/offers/{d['id']}", 404)  # a draft is private


async def test_ac053_accept_rechecks_capacity(client):
    t = await trade(client, estimate=1500, reserve="0")
    o = await offer(t)
    await t.order(1000)
    e = await t.farmer.post(f"/offers/{o['id']}/accept", {}, (409, "CAPACITY_CHANGED"))
    assert e["details"]["available"] == "500"
    assert (await t.farmer.get(f"/offers/{o['id']}"))["status"] == "SUBMITTED"


async def test_ac054_ac055_counter_revisions(client):
    t = await trade(client)
    o = await offer(t)
    first = (await t.farmer.get("/counters", offer_id=o["id"]))[0]
    await t.buyer.post(f"/counters/{first['id']}/submit", {"quantity": "1000", "price": "0.46", **TERMS}, (409, "NOT_YOUR_TURN"))
    c = await t.farmer.post(f"/counters/{first['id']}/submit", {"quantity": "1000", "price": "0.48", **TERMS})
    for side in (t.farmer, t.buyer):
        rows = await side.get("/counters", offer_id=o["id"], sort="revision")
        assert [(r["revision"], r["price"], r["state"]) for r in rows] == [(1, "0.45", "SUPERSEDED"), (2, "0.48", "OPEN")]
    await t.farmer.post(f"/offers/{o['id']}/accept", {}, (409, "OFFER_SUPERSEDED"))
    await t.farmer.post(f"/counters/{c['id']}/accept", {}, (403, "MANDATE_INVALID"))  # own terms
    await t.buyer.patch(f"/counters/{c['id']}", {"price": "0.40"}, (409, "INVALID_STATE"))
    await (await person(client, "BUYER", "BUSINESS_BUYER")).get(f"/counters/{c['id']}", 404)
    done = await t.buyer.post(f"/counters/{c['id']}/accept")
    r = await t.buyer.get(f"/reservations/{done['reservation_id']}")
    assert (r["unit_price"], r["quantity"], r["source_revision"], r["source_kind"]) == ("0.48", "1000", 2, "OFFER")
    order = await t.buyer.post("/orders", {"reservation_id": r["id"]})
    assert order["total"] == "480"


async def test_expired_terms_cannot_be_accepted(client):
    t = await trade(client)
    o = await offer(t)
    at("2026-12-25T00:00:00+00:00")
    await t.farmer.post(f"/offers/{o['id']}/accept", {}, (409, "OFFER_EXPIRED"))
    await deliver_alerts()
    assert (await t.farmer.get(f"/offers/{o['id']}"))["status"] == "EXPIRED"


async def test_self_trade_is_refused(client):
    t = await trade(client)
    insider = await person(client, "BUYER", org=t.farmer.org)
    await t.hold(500, insider, expect=(409, "SELF_TRADE"))


# ------------------------------------------------------------------ M07 auctions
async def auction(t, **kw):
    return await t.farmer.post("/auctions/open", {"listing_id": t.listing, "closes_at": "2026-12-22T10:00:00Z", "minimum_rate": "0.40", "increment": "0.01", "reserve_rate": "0.50", **kw})


async def bid(b: Api, x, amount, qty="1000", expect=200):
    r = await b.post("/bids", {"auction_id": x["id"], "amount": amount, "quantity": qty})
    return await b.post(f"/bids/{r['id']}/submit", {}, expect)


async def test_ac056_bid_at_the_closing_instant_is_refused(client):
    t = await trade(client)
    x = await auction(t)
    late = await t.buyer.post("/bids", {"auction_id": x["id"], "amount": "0.60", "quantity": "500"})
    await bid(t.buyer, x, "0.39", expect=(422, "BID_BELOW_FLOOR"))
    await bid(t.buyer, x, "0.455", expect=(422, "BID_INCREMENT_INVALID"))
    await t.farmer.post(f"/auctions/{x['id']}/close", {}, (409, "INVALID_STATE"))
    at("2026-12-22T09:59:59+00:00")
    await bid(t.buyer, x, "0.50")
    at("2026-12-22T10:00:00+00:00")
    await t.buyer.post(f"/bids/{late['id']}/submit", {}, (409, "AUCTION_CLOSED"))


async def test_ac057_ac058_ac059_ranking_privacy_and_award(client):
    t = await trade(client)
    b2, b3 = await person(client, "BUYER", "BUSINESS_BUYER"), await person(client, "BUYER", "BUSINESS_BUYER")
    x = await auction(t)
    low = await bid(b3, x, "0.51")
    later(minutes=1)
    first = await bid(t.buyer, x, "0.55")
    later(minutes=1)
    second = await bid(b2, x, "0.55")
    await b2.get(f"/bids/{first['id']}", 404)
    assert [r["id"] for r in await b2.get("/bids", auction_id=x["id"])] == [second["id"]]
    seen = await t.farmer.get("/bids", auction_id=x["id"])
    assert len(seen) == 3 and all("buyer_id" not in r and "buyer_label" not in r for r in seen)
    assert "reserve_rate" not in await b2.get(f"/auctions/{x['id']}")
    at("2026-12-22T10:00:00+00:00")
    closed = await t.farmer.post(f"/auctions/{x['id']}/close")
    assert [r["id"] for r in closed["ranking"]] == [first["id"], second["id"], low["id"]]
    await t.farmer.post(f"/bids/{second['id']}/award", {}, (409, "NOT_WINNING_BID"))
    w1 = await t.farmer.post(f"/bids/{first['id']}/award")
    w2 = await t.farmer.post(f"/bids/{first['id']}/award")
    assert w1["reservation_id"] == w2["reservation_id"]
    assert (await t.claims())["held"] == 1000
    await t.farmer.post(f"/bids/{second['id']}/award", {}, 409)


async def test_ac060_reserve_not_met_is_unfilled(client):
    t = await trade(client)
    x = await auction(t)
    b = await bid(t.buyer, x, "0.45")
    at("2026-12-22T10:00:00+00:00")
    await deliver_alerts()  # the worker closes it
    assert (await t.farmer.get(f"/auctions/{x['id']}"))["status"] == "UNFILLED"
    assert (await t.farmer.post(f"/bids/{b['id']}/award"))["reservation_id"] is None
    assert (await t.claims())["held"] == 0


async def test_award_skips_a_bid_that_no_longer_fits(client):
    t = await trade(client, estimate=1000, reserve="0")
    b2 = await person(client, "BUYER", "BUSINESS_BUYER")
    x = await auction(t)
    big, small = await bid(t.buyer, x, "0.60", "1000"), await bid(b2, x, "0.55", "500")
    h = await t.hold(500)
    await t.farmer.post(f"/reservations/{h['id']}/confirm")
    at("2026-12-22T10:00:00+00:00")
    await t.farmer.post(f"/bids/{big['id']}/award", {}, (409, "NOT_WINNING_BID"))
    assert (await t.farmer.post(f"/bids/{small['id']}/award"))["auction_status"] == "AWARDED"


# ------------------------------------------------------------------ M08 reservations
async def test_ac061_ac069_competing_claims_across_two_channels(client):
    t = await trade(client, estimate=500, reserve="0")
    other = (await t.new_listing())["id"]
    buyers = [await person(client, "BUYER", "BUSINESS_BUYER") for _ in range(4)]
    res = await asyncio.gather(*[b.raw("POST", "/reservations", {"listing_id": t.listing if i % 2 else other, "quantity": "500"}) for i, b in enumerate(buyers)])
    assert sorted(r.status_code for r in res) == [201, 409, 409, 409], [r.text for r in res]
    assert {r.json()["error"]["code"] for r in res if r.status_code == 409} == {"CAPACITY_CHANGED"}
    c = await t.claims()
    assert (c["held"], c["available"]) == (D(500), D(0))


async def test_ac062_hold_expires_exactly_once(client):
    from app.services.jobs import run_jobs

    t = await trade(client)
    h = await t.hold(500)
    later(minutes=15)
    assert (await t.buyer.get(f"/reservations/{h['id']}"))["status"] == "EXPIRED"
    await t.buyer.post("/orders", {"reservation_id": h["id"]}, (410, "HOLD_EXPIRED"))
    await asyncio.gather(run_jobs(), run_jobs())
    await run_jobs()
    c = await t.claims()
    assert (c["held"], c["available"]) == (D(0), D(9000))
    fresh = await t.buyer.post(f"/reservations/{h['id']}/reserve")
    assert fresh["id"] != h["id"] and (await t.claims())["held"] == 500


async def test_hold_confirmation_and_release(client):
    t = await trade(client)
    h = await t.hold(500)
    await t.buyer.post(f"/reservations/{h['id']}/confirm", {}, (403, "MANDATE_INVALID"))
    await t.farmer.post(f"/reservations/{h['id']}/release", {}, (403, "MANDATE_INVALID"))
    await t.buyer.patch(f"/reservations/{h['id']}", {"row_version": h["row_version"], "quantity": "700"})
    assert (await t.claims())["held"] == 700
    await t.farmer.post(f"/reservations/{h['id']}/confirm")
    later(hours=3)
    assert (await t.buyer.get(f"/reservations/{h['id']}"))["status"] == "CONFIRMED"
    await t.farmer.post(f"/reservations/{h['id']}/release")
    await t.buyer.post(f"/reservations/{h['id']}/release", {}, (409, "INVALID_STATE"))
    assert (await t.claims())["available"] == 9000
    r = await t.buyer.raw("GET", f"/reservations/{h['id']}/slip")
    assert r.status_code == 200 and r.content.startswith(b"%PDF")


# ------------------------------------------------------------------ M08 orders
async def test_ac063_ac065_one_order_per_hold(client):
    t = await trade(client)
    h = await t.hold(2000)
    o1 = await t.buyer.post("/orders", {"reservation_id": h["id"]})
    o2 = await t.buyer.post("/orders", {"reservation_id": h["id"]})
    o3 = await t.buyer.post(f"/orders/{h['id']}/place")
    o4 = await t.buyer.post(f"/orders/{o1['id']}/place")
    assert len({o["id"] for o in (o1, o2, o3, o4)}) == 1
    assert (o1["quantity"], o1["lines"][0]["unit_price"], o1["total"]) == ("2000", "0.5", "1000")
    c = await t.claims()
    assert (c["held"], c["committed"], c["available"]) == (D(0), D(2000), D(7000))
    assert (await t.buyer.post(f"/order-lines/{o1['lines'][0]['id']}/calculate"))["amount"] == "1000"


async def test_order_race_yields_one_order(client):
    t = await trade(client)
    h = await t.hold(1000)
    res = await asyncio.gather(*[t.buyer.raw("POST", "/orders", {"reservation_id": h["id"]}) for _ in range(4)])
    assert all(r.status_code == 201 for r in res), [r.text for r in res]
    assert len({r.json()["data"]["id"] for r in res}) == 1
    assert (await t.claims())["committed"] == 1000


async def set_order(order_id: str, **values) -> None:
    """Deposits are recorded by M13, which is not built yet."""
    async with AsyncSessionLocal() as db:
        await db.execute(update(Order).where(Order.id == uuid.UUID(order_id)).values(**values))
        await db.commit()


async def test_ac064_cancellation_terms(client):
    t = await trade(client)
    p = await t.order(500, confirm=False)
    assert (await t.buyer.post(f"/orders/{p['id']}/cancel", {"reason": "Changed plan"}))["status"] == "CANCELLED"
    o = await t.order(500)
    await t.buyer.post(f"/orders/{o['id']}/cancel", {"reason": "Changed plan"}, (409, "EVIDENCE_REQUIRED"))
    await set_order(o["id"], advance_received=50)
    await t.buyer.post(f"/orders/{o['id']}/cancel", {"reason": "Changed plan", "evidence_ref": "m-1"}, (409, "DEPOSIT_REVIEW_REQUIRED"))
    fin = await person(client, "FINANCE_OFFICER")
    await set_order(o["id"], deposit_reviewed_by=uuid.UUID(fin.user_id))
    await t.buyer.post(f"/orders/{o['id']}/cancel", {"reason": "Changed plan", "evidence_ref": "m-1"})
    assert (await t.claims())["available"] == 9000
    await t.farmer.post(f"/orders/{o['id']}/complete", {}, (409, "INVALID_STATE"))


async def test_ac066_amendment_keeps_the_original_row(client):
    t = await trade(client)
    o = await t.order(2000)
    line = o["lines"][0]
    p = await t.farmer.post(f"/order-lines/{line['id']}/adjust", {"quantity": "1800", "reason": "Smaller harvest"})
    assert (await t.buyer.get(f"/orders/{o['id']}"))["quantity"] == "2000"
    await t.farmer.post(f"/order-lines/{p['id']}/adjust", {"decision": "ACCEPT"}, (409, "NOT_YOUR_TURN"))
    await t.buyer.post(f"/order-lines/{p['id']}/adjust", {"decision": "ACCEPT"})
    o = await t.buyer.get(f"/orders/{o['id']}")
    assert [(x["qty"], x["state"]) for x in o["lines"]] == [("2000", "SUPERSEDED"), ("1800", "CURRENT")] and o["total"] == "900"
    c = await t.claims()
    assert (c["committed"], c["available"]) == (D(1800), D(7200))
    q = await t.buyer.post(f"/order-lines/{p['id']}/adjust", {"quantity": "9500", "reason": "Want more"})
    await t.farmer.post(f"/order-lines/{q['id']}/adjust", {"decision": "ACCEPT"}, (409, "CAPACITY_CHANGED"))
    await t.farmer.post(f"/order-lines/{q['id']}/adjust", {"decision": "DECLINE"})
    await t.buyer.patch(f"/order-lines/{p['id']}", {"qty": "1"}, (409, "INVALID_STATE"))


async def allocation(t, o):
    return (await t.farmer.get("/allocations", order_line_id=o["lines"][0]["id"]))[0]


async def test_ac067_forward_orders_come_before_spot_stock(client):
    t = await trade(client)
    o = await t.order(1800)
    spot = (await t.new_listing(mode="READY", minimum="50"))["id"]
    big = await t.lot(1850, 50)
    assert (await t.buyer.get(f"/listings/{spot}"))["available"] == "0"
    await t.hold(50, listing=spot, expect=(409, "CAPACITY_CHANGED"))
    small = await t.lot(300)
    assert (await t.buyer.get(f"/listings/{spot}"))["available"] == "300"
    so = await t.order(300, listing=spot)
    done = await t.farmer.post(f"/allocations/{(await allocation(t, o))['id']}/assign", {"lot_id": big["id"]})
    assert done["order_status"] == "ALLOCATED"
    done = await t.farmer.post(f"/allocations/{(await allocation(t, so))['id']}/assign", {"lot_id": small["id"]})
    assert done["order_status"] == "ALLOCATED"


async def test_ac067_spot_order_cannot_take_protected_weight(client):
    t = await trade(client)
    lot = await t.lot(600)
    spot = (await t.new_listing(mode="READY", minimum="50"))["id"]
    so = await t.order(500, listing=spot)
    fo = await t.order(500)
    await t.farmer.post(f"/allocations/{(await allocation(t, so))['id']}/assign", {"lot_id": lot["id"]}, (409, "FORWARD_PRIORITY"))
    await t.farmer.post(f"/allocations/{(await allocation(t, fo))['id']}/assign", {"lot_id": lot["id"]})


async def test_ac068_lot_balance_and_replacement(client):
    t = await trade(client)
    o1, o2 = await t.order(1000), await t.order(1000)
    lot, wrong = await t.lot(1500), await t.lot(2000, grade="B")
    a1, a2 = await allocation(t, o1), await allocation(t, o2)
    await t.buyer.post(f"/allocations/{a1['id']}/assign", {"lot_id": lot["id"]}, (403, "MANDATE_INVALID"))
    await t.farmer.post(f"/allocations/{a1['id']}/assign", {"lot_id": wrong["id"]}, (409, "GRADE_MISMATCH"))
    await t.farmer.post(f"/allocations/{a1['id']}/assign", {"lot_id": lot["id"]})
    e = await t.farmer.post(f"/allocations/{a2['id']}/assign", {"lot_id": lot["id"], "quantity": "600"}, (409, "LOT_BALANCE_EXCEEDED"))
    assert e["details"]["free"] == "500"
    part = await t.farmer.post(f"/allocations/{a2['id']}/assign", {"lot_id": lot["id"]})
    assert (part["quantity"], part["order_status"]) == ("500", "CONFIRMED")
    rest = [x for x in await t.farmer.get("/allocations", order_line_id=o2["lines"][0]["id"]) if x["state"] == "UNASSIGNED"]
    assert [x["quantity"] for x in rest] == ["500"]
    await t.farmer.post(f"/allocations/{a1['id']}/release", {"reason": "Bruised"}, (409, "REPLACEMENT_REQUIRED"))
    spare = await t.lot(1000)
    await t.farmer.post(f"/allocations/{a1['id']}/release", {"reason": "Bruised", "replacement_lot_id": spare["id"]})
    assert (await t.farmer.post(f"/allocations/{rest[0]['id']}/assign", {"lot_id": lot["id"]}))["order_status"] == "ALLOCATED"


async def test_second_line_same_seller_only(client):
    t, other = await trade(client), await trade(client)
    o = await t.order(500, confirm=False)
    h = await t.hold(700)
    await t.buyer.post("/order-lines", {"order_id": o["id"], "reservation_id": h["id"]})
    assert (await t.buyer.get(f"/orders/{o['id']}"))["total"] == "600"
    h2 = await other.hold(500, t.buyer)
    await t.buyer.post("/order-lines", {"order_id": o["id"], "reservation_id": h2["id"]}, (422, "SPLIT_ORDER_REQUIRED"))


# ------------------------------------------------------------------ platform rules
async def test_idempotency_contract(client):
    t = await trade(client)
    h1 = await t.hold(500, key="same-key-1")
    h2 = await t.hold(500, key="same-key-1")
    assert h1["id"] == h2["id"] and (await t.claims())["held"] == 500
    await t.hold(600, key="same-key-1", expect=(409, "IDEMPOTENCY_CONFLICT"))
    r = await client.post("/api/v1/reservations", headers={"Authorization": f"Bearer {t.buyer.token}"}, json={})
    assert r.status_code == 422 and r.json()["error"]["code"] == "IDEMPOTENCY_KEY_REQUIRED"


async def test_roles_and_authentication(client):
    t = await trade(client)
    await Api(client, None).get("/listings", 401)
    drv = await person(client, "DELIVERY_DRIVER")
    for path in ("/orders", "/listings", "/farms", "/offers", "/users"):
        await drv.get(path, 403)
    await (await person(client, "MARKETPLACE_AUDITOR")).get("/reservations", 403)
    await t.farmer.post("/reservations", {"listing_id": t.listing, "quantity": "500"}, 403)  # M does not include C
    await (await admin(client)).post("/reservations", {"listing_id": t.listing, "quantity": "500"}, (403, "MANDATE_INVALID"))


async def test_every_srs_endpoint_of_the_phase_exists():
    from app.main import app

    have = {(m.upper(), re.sub(r"\{[^}]+\}", "{}", p)) for p, v in app.openapi()["paths"].items() for m in v}
    rows = 0
    for f in glob.glob("../docs/srs/modules/M0[1-8]*.md"):
        with open(f, encoding="utf8") as fh:
            for m in re.finditer(r"^\| (API-[A-Z]+-\d+) \| (GET|POST|PATCH) \| (\S+) \|", fh.read(), re.M):
                rows += 1
                assert (m[2], re.sub(r"\{[^}]+\}", "{}", m[3])) in have, m[0]
    assert rows == 208


async def test_demo_seed_matches_appendix_i(client):
    login = await client.post("/api/v1/auth/login", json={"username": "buyer", "password": "Buyer@2026!"})
    b = Api(client, login.json()["data"]["access_token"])
    x = next(r for r in await b.get("/listings", q="forward sale") if r["farm_name"] == "F17")
    assert (x["rate"], x["minimum"], x["step"], x["harvest_from"], x["harvest_to"]) == ("0.5", "500", "50", "2027-01-15", "2027-01-20")
    assert (await b.get("/workspace/commitments"))["orders"][0]["total"] == "1000"
    assert {"READY", "GROWING"} <= {c["state"] for c in await b.get("/workspace/harvest-calendar")}
    d = await b.get("/dashboard/summary")
    assert {"active_orders", "committed_kg"} <= {k["key"] for k in d["kpis"]}


async def test_reconciliation_freezes_a_drifted_pool(client):
    from app.services import capacity

    t = await trade(client)
    await t.order(500)
    pid = uuid.UUID(t.pool)
    async with AsyncSessionLocal() as db:
        assert await capacity.reconcile(db, pid) is None
        assert pid not in await capacity.drifted_pools(db)
        await db.execute(update(SupplyPool).where(SupplyPool.id == pid).values(committed=400).execution_options(synchronize_session=False))
        await db.commit()
        assert pid in await capacity.drifted_pools(db)
        assert await capacity.reconcile(db, pid)
        await db.commit()
    await t.hold(500, expect=(409, "CAPACITY_CHANGED"))
    await t.farmer.post(f"/supply-pools/{t.pool}/freeze", {"frozen": False}, (409, "CAPACITY_CHANGED"))
