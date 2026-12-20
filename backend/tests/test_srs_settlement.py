"""Acceptance criteria AC-104 to AC-112 (M13 deposits and final settlement)."""
from decimal import Decimal as D
import uuid

import pytest

from tests.deal import deal
from tests.kit import later, person

pytestmark = pytest.mark.asyncio
OK = {"statement_ref": "Statement line 4"}


async def test_ac104_ac106_deposit(client):
    t = await deal(client)
    g = await t.sign(deposit=False)
    i = await t.buyer.post("/intents/generate", {"order_id": t.oid, "purpose": "DEPOSIT"})
    assert (i["amount"], i["currency"], i["status"], i["purpose"]) == ("200", "USD", "PENDING", "DEPOSIT")
    assert (await t.buyer.post("/intents/generate", {"order_id": t.oid, "purpose": "DEPOSIT"}))["id"] == i["id"]
    p = await t.claim("DEPOSIT", evidence_ref="evidence:screenshot")
    assert p["state"] == "UNCONFIRMED" and (await t.buyer.get(f"/agreements/{g['id']}"))["status"] == "SIGNED"
    await t.buyer.post(f"/payments/{p['id']}/verify", OK, (403, "MANDATE_INVALID"))
    await t.farmer.post(f"/payments/{p['id']}/verify", OK, (403, "MANDATE_INVALID"))
    p = await t.finance.post(f"/payments/{p['id']}/verify", OK)
    assert p["state"] == "APPLIED" and (await t.buyer.get(f"/agreements/{g['id']}"))["status"] == "ACTIVE"
    await t.finance.post(f"/payments/{p['id']}/verify", OK)
    assert (await t.buyer.get(f"/orders/{t.oid}"))["advance_received"] == "200"
    await t.buyer.post("/intents/generate", {"order_id": t.oid, "purpose": "BALANCE"}, (409, "INVOICE_REQUIRED"))


async def test_ac106_cash_needs_the_seller(client):
    t = await deal(client)
    await t.sign(deposit=False)
    i = await t.buyer.post("/intents/generate", {"order_id": t.oid, "purpose": "DEPOSIT", "provider": "CASH"})
    p = await t.buyer.post("/payments/record", {"intent_id": i["id"], "method": "CASH", "amount": "200", "transfer_ref": "RCPT-1"})
    second = await person(client, "BUYER", org=t.buyer.org)
    await second.post(f"/payments/{p['id']}/verify", OK, (403, "MANDATE_INVALID"))
    assert (await t.farmer.post(f"/payments/{p['id']}/verify", OK))["state"] == "APPLIED"


async def test_ac105_late_transfer_is_reviewed(client):
    t = await deal(client)
    await t.sign(deposit=False)
    i = await t.buyer.post("/intents/generate", {"order_id": t.oid, "purpose": "DEPOSIT"})
    later(minutes=31)
    await t.buyer.post("/intents/generate", {"order_id": t.oid, "purpose": "DEPOSIT"}, (409, "INTENT_UNRECONCILED"))
    before = await t.claims()
    p = await t.buyer.post("/payments/record", {"intent_id": i["id"], "method": "TRANSFER", "amount": "200", "transfer_ref": "LATE-1"})
    await t.buyer.post(f"/intents/{i['id']}/reconcile", {}, (409, "RECEIPT_UNCONFIRMED"))
    assert (await t.finance.post(f"/payments/{p['id']}/verify", OK))["state"] == "REVIEW"
    assert (await t.buyer.get(f"/intents/{i['id']}"))["status"] == "REVIEW" and await t.claims() == before
    assert (await t.buyer.get(f"/orders/{t.oid}"))["advance_received"] == "0"
    await t.buyer.post(f"/intents/{i['id']}/reconcile", {"action": "APPLY", "reason": "Please"}, 403)
    await t.finance.post(f"/intents/{i['id']}/reconcile", {"action": "APPLY", "reason": "Exact transfer, agreement still open"})
    assert (await t.buyer.get(f"/orders/{t.oid}"))["advance_received"] == "200"
    assert (await t.buyer.get("/agreements", order_id=t.oid))[0]["status"] == "ACTIVE"


async def test_expired_intent_is_closed_then_renewed(client):
    t = await deal(client)
    await t.sign(deposit=False)
    i = await t.buyer.post("/intents/generate", {"order_id": t.oid, "purpose": "DEPOSIT"})
    later(minutes=31)
    assert (await t.buyer.post(f"/intents/{i['id']}/reconcile"))["status"] == "EXPIRED"
    assert (await t.buyer.post("/intents/generate", {"order_id": t.oid, "purpose": "DEPOSIT"}))["id"] != i["id"]


async def test_ac107_one_receipt_per_transfer(client):
    t, u = await deal(client), await deal(client)
    for x in (t, u):
        await x.sign(deposit=False)
    ref = f"KHQR-{uuid.uuid4().hex[:8]}"
    p = await t.claim("DEPOSIT", ref=ref)
    assert (await t.claim("DEPOSIT", ref=ref.lower()))["id"] == p["id"]
    i = await u.buyer.post("/intents/generate", {"order_id": u.oid, "purpose": "DEPOSIT"})
    await u.buyer.post("/payments/record", {"intent_id": i["id"], "method": "TRANSFER", "amount": "200", "transfer_ref": ref}, (409, "DUPLICATE_TRANSFER"))


async def test_wrong_amount_is_quarantined(client):
    t = await deal(client)
    await t.sign(deposit=False)
    p = await t.claim("DEPOSIT", amount="150")
    p = await t.finance.post(f"/payments/{p['id']}/verify", OK)
    assert p["state"] == "MISMATCH" and (await t.buyer.get(f"/orders/{t.oid}"))["advance_received"] == "0"
    path = f"/intents/{p['intent_id']}/reconcile"
    await t.finance.post(path, {"action": "APPLY", "reason": "Close enough"}, (409, "AMOUNT_MISMATCH"))
    await t.finance.post(path, {"action": "REFUND", "reason": "Wrong amount"})
    assert (await t.finance.get("/refunds", payment_id=p["id"]))[0]["amount"] == "150"
    assert (await t.pay("DEPOSIT"))["state"] == "APPLIED"


async def test_ac108_ac112_reference_settlement(client):
    t = await deal(client)
    v = await t.settled()
    assert [v[k] for k in ("accepted_qty", "merchandise", "freight", "deposit", "due", "paid", "status")] == ["1700", "850", "30", "200", "680", "680", "SETTLED"]
    assert (await t.buyer.get(f"/orders/{t.oid}"))["status"] == "SETTLED" and (await t.buyer.get("/agreements", order_id=t.oid))[0]["status"] == "FULFILLED"
    await t.finance.patch(f"/invoices/{v['id']}", {"row_version": v["row_version"], "freight": "0"}, (409, "INVALID_STATE"))  # AC-109
    await t.finance.post(f"/invoices/{v['id']}/adjust", {"freight": "10", "reason": "Too late"}, 409)
    r = await t.buyer.get("/workspace/reconciliation", order_id=t.oid)
    assert [r[k] for k in ("original", "agreed", "delivered", "accepted", "rejected", "pending", "received", "unused_deposit")] == ["2000", "1800", "1800", "1700", "100", "0", "880", "0"]
    assert (await t.buyer.raw("GET", f"/invoices/{v['id']}/statement")).content[:4] == b"%PDF"
    assert (await t.farmer.post(f"/orders/{t.oid}/complete"))["status"] == "COMPLETED"


async def test_ac109_adjustment_is_a_linked_document(client):
    t = await deal(client)
    await t.sign()
    lot = await t.allocate(2000, 0)
    await t.deliver(lot)
    v = await t.finance.post("/invoices", {"order_id": t.oid})
    await t.finance.post(f"/invoices/{v['id']}/issue", {}, (409, "INSPECTION_REQUIRED"))
    assert await t.buyer.get("/invoices", order_id=t.oid) == []  # drafts stay with finance
    await t.decide(await t.inspect(lot), 2000)
    v = await t.finance.post(f"/invoices/{v['id']}/issue")
    assert v["due"] == "830"
    n = await t.finance.post(f"/invoices/{v['id']}/adjust", {"freight": "20", "reason": "Shorter route"})
    old = await t.buyer.get(f"/invoices/{v['id']}")
    assert (n["due"], n["adjusts_id"], old["due"], old["status"]) == ("820", v["id"], "830", "ADJUSTED")
    p = await t.pay("BALANCE")
    assert p["amount"] == "820" and (await t.buyer.get(f"/orders/{t.oid}"))["status"] == "SETTLED"


async def test_ac110_ac111_refunds(client):
    t = await deal(client)
    await t.sign()
    p = (await t.finance.get("/payments", order_id=t.oid))[0]
    await t.finance.post("/refunds", {"payment_id": p["id"], "amount": "201", "reason": "Too much"}, (422, "REFUND_EXCEEDS"))
    r = await t.finance.post("/refunds", {"payment_id": p["id"], "amount": "150", "reason": "Agreed"})
    await t.finance.post("/refunds", {"payment_id": p["id"], "amount": "51", "reason": "Over"}, (422, "REFUND_EXCEEDS"))
    await t.finance.post(f"/refunds/{r['id']}/approve", {}, 403)
    await t.buyer.post(f"/refunds/{r['id']}/approve", {}, 403)
    assert (await t.finance2.post(f"/refunds/{r['id']}/approve"))["status"] == "APPROVED"
    rec = f"/refunds/{r['id']}/reconcile"
    await t.finance.post(rec, {"result": "SUBMITTED"}, (422, "PAYOUT_REF_REQUIRED"))
    await t.finance.post(rec, {"result": "SUBMITTED", "payout_ref": "OUT-1"})
    await t.finance.post(rec, {"result": "UNCERTAIN"})
    await t.finance.post(rec, {"result": "SUBMITTED", "payout_ref": "OUT-2"}, 409)  # never sent twice
    for _ in range(2):
        assert (await t.finance.post(rec, {"result": "PAID", "payout_ref": "OUT-1"}))["status"] == "PAID"
    assert [D(x["amount"]) for x in await t.finance.get("/refunds", payment_id=p["id"], status="PAID")] == [D(150)]
