"""Acceptance criteria AC-070 to AC-103: agreements (M09), lots (M10), grading (M11), delivery (M12)."""
from decimal import Decimal as D

import pytest
from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.models.contract import Movement
from tests.deal import as_user, deal
from tests.kit import inbox, later, person, trade

pytestmark = pytest.mark.asyncio


async def custody(t, lot):
    out = {}
    for x in await t.farmer.get("/movements", lot_id=lot["id"], limit=100):
        out[x["custody"]] = out.get(x["custody"], D(0)) + D(x["delta"])
    return {k: v for k, v in out.items() if v}


# ------------------------------------------------------------------ M09 agreements
async def test_ac070_terms_are_frozen(client):
    t = await deal(client)
    g = await t.sign(deposit=False)
    assert (g["status"], g["expected_value"], g["deposit_amount"]) == ("SIGNED", "1000", "200")
    ln = g["terms"]["lines"][0]
    assert (ln["grade"], ln["unit"], ln["quantity"], D(ln["unit_price"])) == ("A", "kg", "2000", D("0.5")) and ln["variety"]
    assert {"tolerance_pct", "location", "shortfall_remedy", "criteria"} <= set(g["terms"])
    await t.farmer.patch(f"/agreements/{g['id']}", {"row_version": g["row_version"], "tolerance_pct": "5"}, (409, "INVALID_STATE"))
    await t.farmer.post(f"/agreements/{g['id']}/activate", {}, (409, "DEPOSIT_REQUIRED"))
    outsider = await person(client, "BUYER", "BUSINESS_BUYER")
    await outsider.get(f"/agreements/{g['id']}", (404, "RESOURCE_UNAVAILABLE"))
    r = await t.buyer.raw("GET", f"/agreements/{g['id']}/document")
    assert r.status_code == 200 and r.content[:4] == b"%PDF"


async def test_ac071_ac072_both_parties_sign_one_version(client):
    t = await deal(client)
    o = await t.order(2000, confirm=False)
    g = await t.farmer.post("/agreements", {"order_id": o["id"]})
    g = await t.farmer.post(f"/agreements/{g['id']}/submit")
    first = g["digest"]
    await t.farmer.post("/acceptances/record", {"agreement_id": g["id"], "digest": first})
    g = await t.farmer.get(f"/agreements/{g['id']}")
    g = await t.farmer.patch(f"/agreements/{g['id']}", {"row_version": g["row_version"], "tolerance_pct": "2"})
    assert g["digest"] != first and g["revision"] == 2
    await t.buyer.post("/acceptances/record", {"agreement_id": g["id"], "digest": first}, (409, "DIGEST_MISMATCH"))
    await t.buyer.post("/acceptances/record", {"agreement_id": g["id"], "digest": g["digest"]})
    assert (await t.buyer.get(f"/agreements/{g['id']}"))["status"] == "SUBMITTED"
    second = await person(client, "BUYER", org=t.buyer.org)
    x = await second.post("/acceptances/record", {"agreement_id": g["id"], "digest": g["digest"], "language": "km"})
    assert x["agreement_status"] == "SUBMITTED"
    assert (x["actor_id"], x["party_id"], x["revision"], x["language"]) == (second.user_id, t.buyer.org, 2, "km") and x["accepted_at"]
    x = await t.farmer.post("/acceptances/record", {"agreement_id": g["id"], "digest": g["digest"]})
    assert x["agreement_status"] == "SIGNED"
    assert len(await t.buyer.get("/acceptances", agreement_id=g["id"])) == 4


async def test_ac073_withdrawal_after_activation_opens_a_review(client):
    t = await deal(client)
    g = await t.sign()
    assert g["status"] == "ACTIVE" and (await t.buyer.get(f"/orders/{t.oid}"))["status"] == "CONFIRMED"
    mine = [x for x in await t.buyer.get("/acceptances", agreement_id=g["id"]) if x["is_mine"]][0]
    w = await t.buyer.post(f"/acceptances/{mine['id']}/withdraw", {"reason": "Changed my mind"})
    assert (w["agreement_status"], w["cancellation_review"], w["withdrawn_at"]) == ("ACTIVE", True, None)
    assert (await t.claims())["committed"] == 2000
    await t.buyer.post(f"/orders/{t.oid}/cancel", {"reason": "No longer needed", "evidence_ref": "letter 1"}, (409, "AGREEMENT_ACTIVE"))
    done = await t.farmer.post(f"/agreements/{g['id']}/cancel", {"reason": "Agreed"})
    assert done["status"] == "CANCELLED" and len(done["refunds"]) == 1
    assert (await t.claims())["available"] == 9000
    r = (await t.finance.get("/refunds", order_id=t.oid))[0]
    assert (r["amount"], r["status"]) == ("200", "REQUESTED")


async def test_ac074_ac075_ac078_amendment(client):
    t = await deal(client)
    g = await t.sign()
    m = await t.farmer.post("/amendments", {"agreement_id": g["id"], "new_terms": {"quantity": "1800"}, "reason": "Smaller harvest"})
    assert (m["quantity_change"], m["value_change"]) == ("-200", "-100") and m["effects"]["changes"][0]["field"] == "quantity"
    await t.farmer.post(f"/amendments/{m['id']}/submit")
    await t.farmer.post(f"/amendments/{m['id']}/approve", {}, (409, "NOT_YOUR_TURN"))
    assert (await t.buyer.get(f"/orders/{t.oid}"))["quantity"] == "2000" and (await t.claims())["committed"] == 2000
    await t.buyer.post(f"/amendments/{m['id']}/approve")
    g2 = await t.buyer.get(f"/agreements/{g['id']}")
    assert (g2["expected_value"], g2["revision"], g2["status"]) == ("900", 2, "ACTIVE") and g2["digest"] != g["digest"]
    assert (await t.claims())["committed"] == 1800
    m = await t.buyer.post("/amendments", {"agreement_id": g["id"], "new_terms": {"quantity": "2500"}, "reason": "More"})
    await t.buyer.post(f"/amendments/{m['id']}/submit")
    await t.farmer.post(f"/amendments/{m['id']}/decline", {"reason": "Not enough"})
    assert (await t.buyer.get(f"/orders/{t.oid}"))["quantity"] == "1800"


async def test_ac076_ac077_installments(client):
    t = await deal(client)
    g = await t.sign()
    w = {"agreement_id": g["id"], "window_start": "2027-01-15T01:00:00Z", "window_end": "2027-01-15T08:00:00Z"}
    ids = []
    for _ in range(2):
        s = await t.farmer.post("/schedules", {**w, "qty": "1000"})
        ids.append((await t.farmer.post(f"/schedules/{s['id']}/schedule"))["id"])
    assert (await t.claims())["committed"] == 2000
    await t.farmer.post("/schedules", {**w, "qty": "100"}, (422, "INSTALLMENT_EXCEEDS"))
    await t.farmer.post(f"/schedules/{ids[0]}/revise", {"qty": "1100", "reason": "More"}, (422, "INSTALLMENT_EXCEEDS"))
    await t.farmer.post(f"/schedules/{ids[0]}/revise", {"window_end": "2027-02-15T08:00:00Z", "reason": "Later"}, (422, "OUTSIDE_WINDOW"))
    await t.amend(1800)
    assert sum(D(x["qty"]) for x in await t.farmer.get("/schedules", agreement_id=g["id"])) == 1800


async def test_installments_are_delivered_one_by_one(client):
    t = await deal(client)
    g = await t.sign()
    ids = []
    for d in ("15", "18"):
        s = await t.farmer.post("/schedules", {"agreement_id": g["id"], "window_start": f"2027-01-{d}T01:00:00Z", "window_end": f"2027-01-{d}T08:00:00Z", "qty": "1000"})
        ids.append((await t.farmer.post(f"/schedules/{s['id']}/schedule"))["id"])
    lot = await t.allocate(2000, 0)
    await t.deliver(lot, schedule_id=ids[0])
    assert (await t.buyer.get(f"/orders/{t.oid}"))["status"] == "ALLOCATED" and (await t.claims())["committed"] == 2000
    assert [(await t.buyer.get(f"/schedules/{i}"))["state"] for i in ids] == ["DELIVERED", "SCHEDULED"]
    await t.deliver(lot, schedule_id=ids[1])
    assert (await t.buyer.get(f"/orders/{t.oid}"))["status"] == "DELIVERED" and (await t.claims())["committed"] == 0


async def test_signed_agreement_lapses_without_deposit(client):
    t = await deal(client)
    g = await t.sign(deposit=False)
    later(hours=73)
    await inbox(t.buyer)
    assert (await t.buyer.get(f"/agreements/{g['id']}"))["status"] == "EXPIRED"


# ------------------------------------------------------------------ M10 lots
async def test_ac079_ac081_ac082_weights(client):
    t = await trade(client)
    a, b = await t.lot(1850, 50, release=False), await t.lot(500, release=False)
    assert a["measured"] == "1800" and a["qr_ref"] != b["qr_ref"] and a["lot_code"] != b["lot_code"]
    await t.farmer.post("/lots/register", {"season_id": t.season, "harvest_on": a["harvest_on"], "grade": "A", "gross": "50", "tare": "50", "location": "Shed"}, 422)
    w = (await t.farmer.get("/weighings", lot_id=a["id"]))[0]
    n = await t.farmer.post(f"/weighings/{w['id']}/correct", {"gross": "1850", "tare": "60", "device_ref": "Scale 2", "reason": "Wrong crate weight"})
    assert n["net"] == "1790" and n["supersedes_id"] == w["id"]
    assert sorted(x["net"] for x in await t.farmer.get("/weighings", lot_id=a["id"])) == ["1790", "1800"]
    assert (await t.farmer.get(f"/lots/{a['id']}"))["measured"] == "1790" and await custody(t, a) == {"FARM": D(1790)}
    assert (await t.farmer.raw("GET", f"/weighings/{n['id']}/ticket")).content[:4] == b"%PDF"


async def test_ac080_loss_reduces_usable_stock(client):
    t = await trade(client)
    lot = await t.lot(1000)
    m = await t.farmer.post("/movements/record", {"lot_id": lot["id"], "reason": "LOSS", "quantity": "40", "note": "Bruised"})
    assert (await t.farmer.get(f"/lots/{lot['id']}"))["usable"] == "960"
    await t.farmer.post("/movements/record", {"lot_id": lot["id"], "reason": "LOSS", "quantity": "961", "note": "All"}, 409)
    await t.farmer.post(f"/movements/{m['id']}/reverse", {"reason": "Wrong lot"})
    await t.farmer.post(f"/movements/{m['id']}/reverse", {"reason": "Again"}, 409)
    assert (await t.farmer.get(f"/lots/{lot['id']}"))["usable"] == "1000" and await custody(t, lot) == {"FARM": D(1000)}


@pytest.mark.parametrize("change", ["edit", "delete"])
async def test_ac083_ledger_is_append_only(client, change):
    t = await trade(client)
    await t.lot(100)
    async with AsyncSessionLocal() as db:
        m = (await db.execute(select(Movement).limit(1))).scalar_one()
        if change == "edit":
            m.delta = D(1)
        else:
            await db.delete(m)
        with pytest.raises(Exception):
            await db.commit()


async def test_ac085_ac086_ac087_split_and_trace(client):
    t = await trade(client)
    lot = await t.lot(1850, 50)
    await t.farmer.post(f"/lot-links/{lot['id']}/split", {"parts": ["1000", "850"]}, (422, "MASS_IMBALANCE"))
    assert (await t.farmer.get(f"/lots/{lot['id']}"))["usable"] == "1800" and len(await t.farmer.get("/lots", season_id=t.season)) == 1
    await t.farmer.post(f"/lot-links/{lot['id']}/split", {"parts": ["1200", "600"]})
    links = await t.farmer.get("/lot-links", parent_id=lot["id"])
    assert sorted(x["quantity"] for x in links) == ["1200", "600"]
    assert (await t.farmer.get(f"/lots/{lot['id']}"))["usable"] == "0" and await custody(t, lot) == {}
    kids = [x for x in await t.farmer.get("/lots", season_id=t.season) if x["id"] != lot["id"]]
    assert sum(D(x["usable"]) for x in kids) == 1800
    text = str(await t.farmer.post(f"/lot-links/{links[0]['id']}/trace"))
    assert lot["lot_code"] in text and "season" in text.lower() and "farm" in text.lower()
    assert not any(w in text for w in ("phone", "latitude", "email"))


# ------------------------------------------------------------------ M11 grading
async def ready(client):
    t = await deal(client)
    await t.sign()
    await t.amend(1800)
    lot = await t.allocate()
    await t.deliver(lot)
    return t, lot


async def test_ac088_to_ac091_findings(client):
    t, lot = await ready(client)
    i = await t.inspect(lot, submit=False)
    assert (i["presented"], i["inspector_id"]) == ("1800", t.inspector.user_id) and i["criteria"] == t.agreement["terms"]["criteria"]
    await t.inspector.post(f"/inspections/{i['id']}/submit", {}, (409, "FINDING_REQUIRED"))
    f = {"inspection_id": i["id"], "criterion": "Size", "observed": "240 g", "outcome": "PASS"}
    await t.inspector.post("/findings/record", f, (422, "UNKNOWN_CRITERION"))
    f["criterion"] = i["criteria"][0]["name"]
    await t.inspector.post("/findings/record", {**f, "outcome": "FAIL"}, (422, "EVIDENCE_REQUIRED"))
    other = await person(client, "QUALITY_INSPECTOR")
    await other.post("/findings/record", f, (403, "MANDATE_INVALID"))
    x = await t.inspector.post("/findings/record", f)
    n = await t.inspector.post(f"/findings/{x['id']}/correct", {"observed": "230 g", "outcome": "PASS", "reason": "Scale was not at zero"})
    rows = {y["id"]: y for y in await t.buyer.get("/findings", inspection_id=i["id"])}
    assert (rows[x["id"]]["observed"], rows[x["id"]]["state"], rows[n["id"]]["supersedes_id"]) == ("240 g", "SUPERSEDED", x["id"])
    assert (await t.inspector.post(f"/inspections/{i['id']}/submit"))["status"] == "SUBMITTED"


async def test_ac092_ac093_decision(client):
    t, lot = await ready(client)
    i = await t.inspect(lot)
    e = await t.inspector.post("/decisions", {"inspection_id": i["id"], "accepted": "1700", "rejected": "50", "reason": "Checked"}, (422, "MASS_IMBALANCE"))
    assert e["details"] == {"total": "1750", "presented": "1800"}
    d = await t.decide(i, 1700, pending=100, finalize=False)
    await t.inspector.post(f"/decisions/{d['id']}/finalize", {}, 403)
    await t.farmer.post(f"/decisions/{d['id']}/finalize", {}, 403)
    d = await t.buyer.post(f"/decisions/{d['id']}/finalize")
    assert d["payable"] == "850" and await custody(t, lot) == {"BUYER": D(100)}  # AC-083
    v = await t.finance.post("/invoices", {"order_id": t.oid})
    assert v["merchandise"] == "850"
    await t.finance.post(f"/invoices/{v['id']}/issue", {}, (409, "PENDING_QUANTITY"))


async def test_ac094_ac095_dispute(client):
    t, lot = await ready(client)
    d = await t.decide(await t.inspect(lot), 1700, pending=100)
    x = await t.buyer.post("/disputes/open", {"decision_id": d["id"], "statement": "Too small"})
    assert (x["quantity"], x["hold_amount"], x["status"]) == ("100", "50", "OPEN")
    assert (await t.buyer.get(f"/orders/{t.oid}"))["status"] == "DISPUTED"
    owner, path = await as_user(client, x["owner_id"]), f"/disputes/{x['id']}/resolve"
    await t.buyer.post(path, {"accepted": "0"}, (403, "MANDATE_INVALID"))
    await owner.post(path, {"accepted": "0", "remedy": "RETURN"}, (422, "RESOLUTION_REQUIRED"))
    await owner.post(path, {"accepted": "0", "resolution": "Too small", "resolution_ref": "Case 1"}, (422, "DISPOSITION_REQUIRED"))
    x = await owner.post(path, {"accepted": "0", "remedy": "RETURN", "resolution": "Too small", "resolution_ref": "Return note 7"})
    assert (x["status"], x["remedy"], x["resolution_ref"]) == ("RESOLVED", "RETURN", "Return note 7")
    ds = {y["revision"]: y for y in await t.buyer.get("/decisions", inspection_id=d["inspection_id"])}
    assert (ds[1]["state"], ds[2]["state"], ds[2]["rejected"], ds[2]["disposition_ref"]) == ("SUPERSEDED", "FINAL", "100", "Return note 7")
    assert await custody(t, lot) == {"FARM": D(100)}


# ------------------------------------------------------------------ M12 delivery
async def test_ac084_ac097_ac098_ac099_loading(client):
    t = await deal(client)
    await t.sign()
    lot = await t.allocate(2000, 0)
    other = await (await trade(client)).lot(500)
    s = await t.plan(fee=30)
    await t.driver.post(f"/shipments/{s['id']}/dispatch", {}, (409, "CARGO_REQUIRED"))
    await t.dispatcher.post("/cargo/scan", {"shipment_id": s["id"], "lot": other["lot_code"]}, (409, "LOT_NOT_ALLOCATED"))
    c = await t.driver.post("/cargo/scan", {"shipment_id": s["id"], "lot": lot["lot_code"]})
    assert (c["added"], c["quantity"]) == ("2000", "2000")
    assert (await t.dispatcher.post("/cargo/scan", {"shipment_id": s["id"], "lot": lot["lot_code"]}))["added"] == "0"
    s2 = await t.plan(fee=0)
    await t.dispatcher.post("/cargo/scan", {"shipment_id": s2["id"], "lot": lot["lot_code"]}, (409, "ALREADY_LOADED"))
    later(hours=6)
    await t.driver.post(f"/shipments/{s['id']}/dispatch", {}, (409, "OUTSIDE_WINDOW"))
    later(hours=-6)
    for _ in range(2):  # the same request sent twice
        await t.driver.post(f"/shipments/{s['id']}/dispatch", {}, key="dispatch-0001")
    assert await custody(t, lot) == {"TRANSIT": D(2000)}
    await t.driver.post(f"/shipments/{s['id']}/dispatch", {}, (409, "INVALID_STATE"))
    a = (await t.farmer.get("/allocations", order_id=t.oid))[0]
    await t.farmer.post(f"/allocations/{a['id']}/release", {"reason": "Swap", "replacement_lot_id": lot["id"]}, (409, "LOT_LOADED"))


async def test_ac096_ac103_pickup(client):
    t = await deal(client)
    await t.sign()
    lot = await t.allocate(2000, 0)
    s = await t.buyer.post(f"/shipments/{t.oid}/plan", {"mode": "PICKUP", "collect_from": "2026-12-19T00:00:00Z", "collect_to": "2026-12-19T09:00:00Z"})
    assert (s["fee"], s["mode"]) == ("0", "PICKUP")
    await t.buyer.post(f"/shipments/{s['id']}/plan", {"fee": "5"}, (422, "PICKUP_HAS_NO_FEE"))
    await t.farmer.post("/cargo/scan", {"shipment_id": s["id"], "lot": lot["qr_ref"]})
    assert "release_code" not in await t.farmer.get(f"/shipments/{s['id']}")
    await t.farmer.post(f"/shipments/{s['id']}/dispatch", {"release_code": s["doc_no"]}, (403, "RECIPIENT_UNVERIFIED"))
    code = (await t.buyer.get(f"/shipments/{s['id']}"))["release_code"]
    d = await t.farmer.post(f"/shipments/{s['id']}/dispatch", {"release_code": code})
    assert d["status"] == "DISPATCHED" and d["holder"] == d["buyer_label"]


async def test_freight_needs_the_buyer(client):
    t = await deal(client)
    await t.sign()
    lot = await t.allocate(2000, 0)
    s = await t.plan(lot, fee=0)
    s = await t.dispatcher.post(f"/shipments/{s['id']}/plan", {"fee": "30"})
    assert s["fee_approved"] is False
    await t.driver.post(f"/shipments/{s['id']}/dispatch", {}, (409, "APPROVAL_REQUIRED"))
    await t.farmer.post(f"/shipments/{s['id']}/plan", {"approve_fee": True}, (403, "MANDATE_INVALID"))
    await t.buyer.post(f"/shipments/{s['id']}/plan", {"approve_fee": True})
    await t.driver.post(f"/shipments/{s['id']}/dispatch")


async def test_ac100_ac101_ac102_custody_and_proof(client):
    t = await deal(client)
    await t.sign()
    lot = await t.allocate(2000, 0)
    s = await t.plan(lot)
    await t.driver.post(f"/shipments/{s['id']}/dispatch")
    me = (await t.driver.get(f"/shipments/{s['id']}"))["holder"]
    f = await t.driver.post("/proofs/record", {"shipment_id": s["id"], "result": "FAILED", "recipient_ref": "Nobody", "proof_ref": "photo:gate", "reason": "The shop was closed"})
    assert f["state"] == "FAILED" and (await t.driver.get(f"/shipments/{s['id']}"))["status"] == "FAILED"
    assert (await t.driver.post(f"/shipments/{s['id']}/dispatch"))["attempt"] == 2 and await custody(t, lot) == {"TRANSIT": D(2000)}
    h = await t.driver.post("/handoffs/record", {"shipment_id": s["id"], "kind": "ARRIVAL"})
    assert h["state"] == "PENDING" and (await t.buyer.get(f"/shipments/{s['id']}"))["holder"] == me
    await t.driver.post(f"/handoffs/{h['id']}/confirm", {}, (403, "MANDATE_INVALID"))
    p = await t.driver.post("/proofs/record", {"shipment_id": s["id"], "result": "DELIVERED", "recipient_ref": "Guard", "proof_ref": "photo:gate2"})
    await t.driver.post(f"/proofs/{p['id']}/verify", {"release_code": s["doc_no"]}, (403, "RECIPIENT_UNVERIFIED"))
    assert (await t.driver.get(f"/shipments/{s['id']}"))["status"] == "DISPATCHED"
    code = (await t.buyer.get(f"/shipments/{s['id']}"))["release_code"]
    done = await t.driver.post(f"/proofs/{p['id']}/verify", {"release_code": code})
    assert (done["shipment_status"], done["order_status"]) == ("DELIVERED", "DELIVERED")
    assert await custody(t, lot) == {"BUYER": D(2000)} and await t.buyer.get("/decisions") == []
    assert (await t.buyer.get("/workspace/to-inspect"))[0]["quantity"] == "2000"
    c = await t.claims()
    assert c["committed"] == 0 and c["available"] == 7000  # delivered weight never returns to sale
    assert (await t.buyer.raw("GET", f"/shipments/{s['id']}/receipt")).content[:4] == b"%PDF"


async def test_returned_load_can_be_sent_again(client):
    t = await deal(client)
    await t.sign()
    lot = await t.allocate(2000, 0)
    s = await t.plan(lot)
    await t.driver.post(f"/shipments/{s['id']}/dispatch")
    fail = {"shipment_id": s["id"], "recipient_ref": "Nobody", "proof_ref": "photo:gate", "reason": "Closed"}
    await t.driver.post("/proofs/record", {**fail, "result": "RETURNED"}, (409, "INVALID_STATE"))
    await t.driver.post("/proofs/record", {**fail, "result": "FAILED"})
    await t.driver.post("/proofs/record", {**fail, "result": "RETURNED"})
    assert await custody(t, lot) == {"FARM": D(2000)}
    await t.deliver(lot)
    assert (await t.buyer.get(f"/orders/{t.oid}"))["status"] == "DELIVERED"


async def test_driver_sees_only_own_shipments(client):
    t = await deal(client)
    await t.sign()
    s = await t.plan(await t.allocate(2000, 0))
    other = await person(client, "DELIVERY_DRIVER")
    await other.get(f"/shipments/{s['id']}", (404, "RESOURCE_UNAVAILABLE"))
    assert len(await t.driver.get("/shipments")) == 1 and await other.get("/shipments") == []
    await t.driver.get("/invoices", 403)
