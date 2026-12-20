"""Acceptance criteria AC-113 to AC-137: reputation (M14), alerts and Telegram (M15), governance (M16)."""
from decimal import Decimal as D
from urllib.parse import urlencode
import glob
import hashlib
import hmac
import json
import re
import uuid

import pytest
from sqlalchemy import select, update

from app.api.v1.governance import canonical
from app.core import clock
from app.core.config import get_settings
from app.core.database import AsyncSessionLocal
from app.models.access import Membership, Organization
from app.models.auth import Notification
from app.models.finance import Payment
from app.models.oversight import Delivery, Review
from app.models.trade import Order
from app.services import telegram
from tests.deal import as_user, deal
from tests.kit import admin, deliver_alerts, inbox, later, person, trade

pytestmark = pytest.mark.asyncio


# ------------------------------------------------------------------ M14 reputation
async def test_ac113_ac114_ac116_reviews(client):
    t = await deal(client)
    await t.sign()
    await t.buyer.post("/reviews", {"order_id": t.oid, "stars": 5}, (409, "TRADE_NOT_COMPLETED"))
    assert await t.buyer.get("/scores", organization_id=t.farmer.org) == []
    s = await t.buyer.post("/scores", {"organization_id": t.farmer.org})
    assert (s["stars"], s["average"], s["eligible_count"]) == (None, None, 0)  # unrated is not zero
    async with AsyncSessionLocal() as db:
        await db.execute(update(Order).where(Order.id == uuid.UUID(t.oid)).values(status="COMPLETED"))
        await db.commit()
    await t.buyer.post("/reviews", {"order_id": t.oid, "stars": 6}, 422)
    r = await t.buyer.post("/reviews", {"order_id": t.oid, "stars": 4, "text": "Good mangoes"})
    await t.buyer.post(f"/reviews/{r['id']}/submit")
    await t.buyer.post("/reviews", {"order_id": t.oid, "stars": 5}, (409, "DUPLICATE_REVIEW"))
    back = await t.farmer.post("/reviews", {"order_id": t.oid, "stars": 5})
    assert back["target_id"] == t.buyer.org
    anyone = await person(client, "BUYER", "BUSINESS_BUYER")
    seen = await anyone.get("/reviews", target_id=t.farmer.org)
    assert len(seen) == 1 and "order_id" not in seen[0] and "author_id" not in seen[0]
    assert (await anyone.get("/scores", organization_id=t.farmer.org))[0]["stars"] == "4.00"
    await t.farmer.post(f"/reviews/{r['id']}/moderate", {"action": "HIDE", "reason": "I dislike it"}, (403, "MANDATE_INVALID"))
    await t.moderator.post(f"/reviews/{r['id']}/moderate", {"action": "HIDE", "reason": "Abusive"})
    assert await anyone.get("/reviews", target_id=t.farmer.org) == []
    assert (await anyone.get("/scores", organization_id=t.farmer.org))[0]["stars"] is None
    assert (await t.moderator.get(f"/reviews/{r['id']}"))["text"] == "Good mangoes"


async def test_ac115_average(client):
    t = await trade(client)
    orders = [await t.order(500) for _ in range(3)]
    async with AsyncSessionLocal() as db:
        for o, stars in zip(orders, (5, 4, 3)):
            db.add(Review(order_id=uuid.UUID(o["id"]), author_id=uuid.UUID(t.buyer.user_id), author_org_id=uuid.UUID(t.buyer.org), target_id=uuid.UUID(t.farmer.org), stars=stars, moderation_state="VISIBLE", submitted_at=clock.now()))
        await db.commit()
    s = await t.buyer.post("/scores", {"organization_id": t.farmer.org})
    s = await t.buyer.post(f"/scores/{s['id']}/calculate")
    assert (s["stars"], s["eligible_count"], s["sum_points"]) == ("4.00", 3, 12)


async def test_ac117_to_ac120_case_and_appeal(client):
    t = await trade(client)
    for _ in range(2):
        await person(client, "MARKETPLACE_MODERATOR")
    c = await t.buyer.post("/complaints/open", {"category": "FALSE_AVAILABILITY", "description": "The mangoes were never there", "listing_id": t.listing})
    assert re.match(r"^CMP-", c["doc_no"]) and c["owner_label"] and c["target_org_id"] == t.farmer.org
    await t.farmer.get(f"/complaints/{c['id']}", (404, "RESOURCE_UNAVAILABLE"))
    owner, path = await as_user(client, c["owner_id"]), f"/complaints/{c['id']}/close"
    await t.buyer.post(path, {"action": "SUSPEND", "outcome": "Please"}, (403, "MANDATE_INVALID"))
    await owner.post(path, {}, (422, "OUTCOME_REQUIRED"))
    await owner.post(path, {"action": "SUSPEND", "outcome": "  "}, (422, "OUTCOME_REQUIRED"))
    await owner.post(path, {"action": "SUSPEND", "outcome": "Repeated false availability"})
    seen = await t.farmer.get(f"/complaints/{c['id']}")
    assert (seen["outcome"], seen["can_appeal"]) == ("Repeated false availability", True) and "reporter_id" not in seen and "description" not in seen
    assert await inbox(t.farmer, "you may appeal")
    await t.new_listing(publish=False, expect=(403, "ORGANIZATION_SUSPENDED"))
    p = await t.farmer.post("/appeals", {"complaint_id": c["id"], "reason": "The shed was locked that day"})
    p = await t.farmer.post(f"/appeals/{p['id']}/submit")
    assert p["reviewer_id"] != c["owner_id"]
    await owner.post(f"/appeals/{p['id']}/decide", {"decision": "UPHELD", "outcome": "Rejected"}, (403, "MANDATE_INVALID"))
    reviewer = await as_user(client, p["reviewer_id"])
    await reviewer.post(f"/appeals/{p['id']}/decide", {"decision": "OVERTURNED", "outcome": "The photos show the stock"})
    assert (await t.farmer.get(f"/appeals/{p['id']}"))["outcome"] == "The photos show the stock"
    await t.new_listing()


# ------------------------------------------------------------------ M15 alerts and Telegram
BOT = "123456:TEST-TOKEN"


@pytest.fixture
def bot(monkeypatch):
    monkeypatch.setattr(get_settings(), "TELEGRAM_BOT_TOKEN", BOT)
    box = {"sent": [], "reply": telegram.Result(True, ref="77")}

    async def send(chat, text):
        box["sent"].append((chat, text))
        return box["reply"]

    monkeypatch.setattr(telegram, "send", send)
    return box


def init_data(chat: int, token: str = BOT, age: int = 0) -> str:
    f = {"auth_date": str(int(clock.now().timestamp()) - age), "query_id": "q", "user": json.dumps({"id": chat, "first_name": "Dara", "language_code": "km"})}
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    f["hash"] = hmac.new(secret, "\n".join(f"{k}={f[k]}" for k in sorted(f)).encode(), hashlib.sha256).hexdigest()
    return urlencode(f)


async def link(p, chat):
    s = await p.post("/subscriptions", {"channel": "TELEGRAM"})
    return await p.post(f"/subscriptions/{s['id']}/subscribe", {"consent": True, "init_data": init_data(chat)})


async def watch_crop(t, p):
    w = await p.post("/watchlists", {"crop_id": t.crop, "area": [], "earliest": "2027-01-01", "latest": "2027-02-28", "min_qty": "100"})
    return w


async def queue_of(p):
    async with AsyncSessionLocal() as db:
        return {n.title: d for d, n in (await db.execute(select(Delivery, Notification).join(Notification, Notification.id == Delivery.notification_id).where(Notification.user_id == uuid.UUID(p.user_id)))).all()}


async def test_ac121_chat_belongs_to_one_person(client, bot):
    a, b = await person(client, "BUYER", "BUSINESS_BUYER"), await person(client, "BUYER", "BUSINESS_BUYER")
    s = await a.post("/subscriptions", {"channel": "TELEGRAM"})
    path = f"/subscriptions/{s['id']}/subscribe"
    await a.post(path, {"consent": False, "init_data": init_data(501)}, (422, "CONSENT_REQUIRED"))
    await a.post(path, {"consent": True, "init_data": init_data(501, token="999:OTHER")}, (422, "INVALID_TELEGRAM_DATA"))
    await a.post(path, {"consent": True, "init_data": init_data(501, age=7200)}, (422, "INVALID_TELEGRAM_DATA"))
    await a.post(path, {"consent": True, "init_data": init_data(501).replace("501", "502")}, (422, "INVALID_TELEGRAM_DATA"))
    s = await a.post(path, {"consent": True, "init_data": init_data(501)})
    assert s["state"] == "ACTIVE" and s["destination_ref"] == "•••501"
    other = await b.post("/subscriptions", {"channel": "TELEGRAM"})
    await b.post(f"/subscriptions/{other['id']}/subscribe", {"consent": True, "init_data": init_data(501)}, (409, "CHAT_ALREADY_LINKED"))
    await b.get(f"/subscriptions/{s['id']}", (404, "RESOURCE_UNAVAILABLE"))


async def test_telegram_off_keeps_the_inbox(client):
    t = await trade(client)
    s = await t.buyer.post("/subscriptions", {"channel": "TELEGRAM"})
    await t.buyer.post(f"/subscriptions/{s['id']}/subscribe", {"consent": True, "init_data": "x"}, (503, "PARTNER_UNAVAILABLE"))
    await t.order(500)
    assert await inbox(t.buyer, "confirmed")


async def test_ac122_revocation_suppresses_queued_promotions(client, bot):
    t = await trade(client, listing=False)
    s = await link(t.buyer, 601)
    await watch_crop(t, t.buyer)
    bot["reply"] = telegram.Result(False, error="Timeout")
    await t.new_listing()
    await deliver_alerts()
    assert [d.outcome for d in (await queue_of(t.buyer)).values()] == ["RETRY"]
    await t.buyer.post(f"/subscriptions/{s['id']}/revoke", {"reason": "Too many messages"})
    assert [d.outcome for d in (await queue_of(t.buyer)).values()] == ["SUPPRESSED"]
    n = len(bot["sent"])
    later(minutes=10)
    await deliver_alerts()
    assert len(bot["sent"]) == n
    i = await t.buyer.post("/subscriptions", {"channel": "IN_APP"})
    await t.buyer.post(f"/subscriptions/{i['id']}/subscribe", {"consent": True})
    await t.new_listing()
    await t.buyer.post(f"/subscriptions/{i['id']}/revoke", {"reason": "No promotions"})
    assert len(await inbox(t.buyer, "watchlist")) == 1  # the second listing never arrives


async def test_ac123_reminder_and_ready_are_different_events(client):
    t = await trade(client)
    await watch_crop(t, t.buyer)
    g = {"forecast_id": t.forecast, "event": "HARVEST_WINDOW"}
    assert (await t.farmer.post("/notifications/generate", g))["queued"] == 1
    assert (await t.farmer.post("/notifications/generate", g))["queued"] == 0
    await t.farmer.post("/notifications/generate", {**g, "event": "HARVEST_READY"}, (409, "READINESS_REQUIRED"))
    stranger = await person(client, "FARMER", "HOUSEHOLD_FARMER")
    await stranger.post("/notifications/generate", g, 403)
    clock.freeze(clock.now().replace(year=2027, month=1, day=15))
    r = await t.farmer.post("/readiness", {"forecast_id": t.forecast, "available_on": "2027-01-15", "evidence_ref": "photo:ready"})
    if not r.get("confirmed_at"):
        await t.farmer.post(f"/readiness/{r['id']}/confirm")
    await deliver_alerts()
    kinds = {n["event_type"] for n in (await t.buyer.get("/notifications"))["items"]}
    assert {"HARVEST_WINDOW", "HARVEST_READY"} <= kinds


async def test_ac124_ac129_acknowledgement(client, bot):
    t = await trade(client)
    await link(t.buyer, 701)
    await watch_crop(t, t.buyer)
    await t.farmer.post("/notifications/generate", {"forecast_id": t.forecast, "event": "HARVEST_WINDOW"})
    n = (await inbox(t.buyer, "harvest"))[0]
    d = (await t.buyer.get("/deliveries", notification_id=n["id"]))[0]
    assert (d["outcome"], d["provider_ref"], d["attempts"]) == ("SENT", "77", 1)
    assert (await t.buyer.get(f"/notifications/{n['id']}"))["ack_at"] is None
    await t.farmer.post(f"/notifications/{n['id']}/acknowledge", {}, (404, "RESOURCE_UNAVAILABLE"))
    before = await t.claims()
    k = await t.buyer.post(f"/notifications/{n['id']}/acknowledge", {"revision": n["revision"]})
    assert k["state"] == "ACKNOWLEDGED" and k["ack_at"]
    assert await t.claims() == before and await t.buyer.get("/reservations") == [] and await t.buyer.get("/acceptances") == []
    assert [x["action"] for x in await t.buyer.get(f"/notifications/{n['id']}/history")] == ["DELIVERED", "TELEGRAM", "ACKNOWLEDGED"]


async def test_ac125_outage_is_retried(client, bot):
    t = await trade(client)
    await link(t.buyer, 801)
    bot["reply"] = telegram.Result(False, error="ConnectError")
    o = await t.order(500)
    assert await inbox(t.buyer, "confirmed")
    d = next(iter((await queue_of(t.buyer)).values()))
    assert (d.outcome, d.attempts) == ("RETRY", 1) and d.next_at > clock.now()
    bot["reply"] = telegram.Result(True, ref="88")
    later(minutes=2)
    await deliver_alerts()
    assert {x.outcome for x in (await queue_of(t.buyer)).values()} == {"SENT"}
    assert (await t.buyer.get(f"/orders/{o['id']}"))["status"] == "CONFIRMED"
    await t.buyer.post(f"/deliveries/{d.id}/retry", {}, (409, "INVALID_STATE"))


async def test_ac126_stale_reminder_is_suppressed(client, bot):
    t = await trade(client)
    await link(t.buyer, 901)
    await watch_crop(t, t.buyer)
    bot["reply"] = telegram.Result(False, error="Timeout")
    await t.farmer.post("/notifications/generate", {"forecast_id": t.forecast, "event": "HARVEST_WINDOW"})
    await deliver_alerts()
    old = [(k, d) for k, d in (await queue_of(t.buyer)).items() if "2027-01-15" in k]
    assert old and old[0][1].outcome == "RETRY"
    await t.revise(10000, "2027-01-22", "2027-01-27")
    q = await queue_of(t.buyer)
    assert q[old[0][0]].outcome == "SUPPRESSED"
    bot["reply"], bot["sent"] = telegram.Result(True, ref="1"), []
    later(minutes=10)
    await deliver_alerts()
    assert bot["sent"] and not any("2027-01-15 to" in text and "is now" not in text for _, text in bot["sent"])
    n = next(x for x in (await t.buyer.get("/notifications"))["items"] if x["title"] == old[0][0])
    await t.buyer.post(f"/notifications/{n['id']}/acknowledge", {}, (409, "INVALID_STATE"))


async def test_ac127_ac128_chat_links(client):
    t = await deal(client)
    o = await t.order(2000, confirm=False)
    g = await t.farmer.post("/agreements", {"order_id": o["id"]})
    g = await t.farmer.post(f"/agreements/{g['id']}/submit")
    agent, outsider = await person(client, "FARMER", org=t.farmer.org), await person(client, "FARMER", "HOUSEHOLD_FARMER")
    await outsider.post("/chat-links", {"order_id": o["id"]}, (404, "RESOURCE_UNAVAILABLE"))
    x = await agent.post("/chat-links", {"order_id": o["id"], "purpose": "ACCEPT_TERMS"})
    i = await agent.post(f"/chat-links/{x['id']}/issue")
    assert "token_hash" not in i and len(i["token"]) > 30
    token = {"token": i["token"]}
    await outsider.post("/chat-links/open", token, (404, "RESOURCE_UNAVAILABLE"))
    await t.farmer.post("/chat-links/open", token, (404, "RESOURCE_UNAVAILABLE"))  # named person only
    seen = await agent.post("/chat-links/open", token)
    assert seen["agreement"]["digest"] == g["digest"] and await t.farmer.get("/acceptances", agreement_id=g["id"]) == []
    async with AsyncSessionLocal() as db:
        await db.execute(update(Membership).where(Membership.user_id == uuid.UUID(agent.user_id)).values(ends_at=clock.now()))
        await db.commit()
    await agent.post("/chat-links/accept", {**token, "digest": g["digest"]}, 403)
    assert await t.farmer.get("/acceptances", agreement_id=g["id"]) == []
    y = await t.farmer.post("/chat-links", {"order_id": o["id"], "purpose": "ACCEPT_TERMS"})
    tk = {"token": (await t.farmer.post(f"/chat-links/{y['id']}/issue"))["token"]}
    later(minutes=16)
    await t.farmer.post("/chat-links/accept", {**tk, "digest": g["digest"]}, (410, "LINK_EXPIRED"))
    tk = {"token": (await t.farmer.post(f"/chat-links/{y['id']}/issue"))["token"]}
    assert (await t.farmer.post("/chat-links/accept", {**tk, "digest": g["digest"]}))["agreement_status"] == "SUBMITTED"
    await t.farmer.post("/chat-links/open", tk, (410, "LINK_EXPIRED"))


# ------------------------------------------------------------------ M16 governance
async def test_ac130_ac136_ac137_reference_report_and_export(client):
    t = await deal(client)
    await t.completed()
    boss = await admin(client)
    r = await boss.post("/reports/run", {"report_code": "TRADE", "organization_id": t.farmer.org})
    row = r["rows"][0]
    assert [row[k] for k in ("original", "measured", "delivered", "accepted", "paid")] == ["2000", "1800", "1800", "1700", "880"]
    j = await t.finance.post("/reports/run", {"report_code": "JOURNAL", "organization_id": t.farmer.org})
    assert j["totals"]["Balanced (USD)"] == "Yes" and j["totals"]["Debit (USD)"] == j["totals"]["Credit (USD)"] == "1960"
    x = await t.finance.post(f"/reports/{j['id']}/export", {"format": "CSV"})
    raw = await t.finance.raw("GET", f"/exports/{x['id']}/download")
    text = raw.content.decode("utf-8-sig")
    assert hashlib.sha256(raw.content).hexdigest() == x["checksum"] and "Debit (USD),1960" in text
    for fmt, magic in (("PDF", b"%PDF"), ("XLSX", b"PK")):
        e = await t.finance.post("/exports/generate", {"report_id": j["id"], "format": fmt})
        assert (await t.finance.raw("GET", f"/exports/{e['id']}/download")).content.startswith(magic)
    # the seller's organization sees its report; the buyer's does not
    assert (await t.farmer.get(f"/reports/{j['id']}"))["totals"] == j["totals"]
    await t.buyer.get(f"/reports/{j['id']}", (404, "RESOURCE_UNAVAILABLE"))
    await t.buyer.get(f"/exports/{x['id']}/download", (404, "RESOURCE_UNAVAILABLE"))
    await t.finance.post(f"/exports/{x['id']}/revoke", {"reason": "Sent by mistake"})
    await t.finance.get(f"/exports/{x['id']}/download", (410, "EXPORT_EXPIRED"))
    later(minutes=11)
    await t.finance.get(f"/exports/{e['id']}/download", (410, "EXPORT_EXPIRED"))


async def test_every_report_runs(client):
    t = await deal(client)
    await t.completed()
    r = await t.buyer.post("/requests", {"crop_id": t.crop, "grade": "A", "quantity": "500", "required_on": "2027-01-18", "location": "House 5, Street 12, Siem Reap", "budget": "300", "currency": "USD"})
    await t.buyer.post(f"/requests/{r['id']}/publish")
    boss = await admin(client)
    codes = [c["code"] for c in await boss.get("/workspace/report-catalogue")]
    assert len(codes) == 24 and {f"RPT-{i:02d}" for i in range(1, 23)} <= set(codes)
    for c in codes:
        for body in ({}, {"organization_id": t.farmer.org, "start": "2026-01-01", "end": "2026-12-31"}):
            got = await boss.post("/reports/run", {"report_code": c, **body})
            keys = {k["key"] for k in got["columns"]}
            assert all(set(row) == keys for row in got["rows"]), c
            assert got["totals"]["rows"] == len(got["rows"])
    # AC-131: the public demand report
    d = await boss.post("/reports/run", {"report_code": "RPT-08"})
    text = json.dumps(await t.farmer.get(f"/reports/{d['id']}"))
    assert "Siem Reap" in text and "House 5" not in text and "latitude" not in text and (await t.buyer.get(f"/requests/{r['id']}")).get("buyer_label", "-") not in text
    late = await boss.post("/reports/run", {"report_code": "TRADE", "end": "2026-12-18", "organization_id": t.farmer.org})
    assert late["rows"] == []  # everything happened after that business date


async def test_lot_reconciliation_has_no_difference(client):
    t = await deal(client)
    await t.completed()
    r = await (await admin(client)).post("/reports/run", {"report_code": "RPT-13", "organization_id": t.farmer.org})
    row = r["rows"][0]
    assert (row["net"], row["farm_kg"], row["out"], row["difference"]) == ("1800", "100", "1700", "0")


async def test_ac132_ac133_audit(client):
    t = await deal(client)
    lot = await t.lot(1850, 50)
    w = (await t.farmer.get("/weighings", lot_id=lot["id"]))[0]
    n = await t.farmer.post(f"/weighings/{w['id']}/correct", {"gross": "1850", "tare": "60", "device_ref": "Scale 2", "reason": "Wrong crate weight"})
    auditor = await person(client, "MARKETPLACE_AUDITOR")
    a = (await auditor.get("/audits", entity_id=n["id"]))[0]
    assert (a["actor_id"], a["action"], a["reason"], a["new_values"]["prior_net"]) == (t.farmer.user_id, "CORRECT", "Wrong crate weight", "1800.0000") or a["new_values"]["prior_net"].startswith("1800")
    assert a["correlation_ref"] and a["outcome"] == "SUCCESS"
    m = await auditor.post("/audits/record", {"action": "OVERRIDE", "object_ref": f"Weighing:{n['id']}", "reason": "Checked with the farm", "previous_ref": w["id"]})
    assert m["old_values"]["previous_ref"] == w["id"]
    e = await auditor.post(f"/audits/{a['id']}/export", {"format": "CSV"})
    assert "Wrong crate weight" in (await auditor.raw("GET", f"/exports/{e['id']}/download")).text
    assert await t.farmer.get("/audits", entity_id=m["id"]) == []
    await t.farmer.post("/audits/record", {"action": "OVERRIDE", "object_ref": "Lot:1", "reason": "Mine"}, 403)
    boss = await admin(client)
    for path in (f"/audits/{a['id']}", "/payments/" + str(uuid.uuid4()), "/invoices/" + str(uuid.uuid4())):
        assert (await boss.raw("DELETE", path)).status_code in (404, 405)
    await t.sign()
    async with AsyncSessionLocal() as db:
        p = (await db.execute(select(Payment).limit(1))).scalar_one()
        await db.delete(p)
        with pytest.raises(Exception):
            await db.commit()


async def test_audit_never_stores_credentials(client):
    from app.services.common import record_audit_log

    async with AsyncSessionLocal() as db:
        x = await record_audit_log(db, user_id=None, role_code=None, client_ip=None, endpoint=None, action="TEST", entity_type="User", entity_id="1", new_values={"password": "hunter2", "nested": {"otp_code": "123456", "name": "ok"}})
        assert x.new_values == {"password": "[removed]", "nested": {"otp_code": "[removed]", "name": "ok"}}


SECRET = "partner-test-secret"


def signed(i, ref="EVT-1", secret=SECRET, **kw):
    p = {"external_ref": i["external_ref"], "transfer_ref": f"BANK-{i['external_ref']}", "receiver_ref": i["receiver_ref"], "amount": i["amount"], "currency": i["currency"], **kw}
    return {"source": "KHQR", "event_ref": f"{ref}-{i['external_ref']}", "payload": p, "signature": hmac.new(secret.encode(), canonical("KHQR", f"{ref}-{i['external_ref']}", p), hashlib.sha256).hexdigest()}


async def test_ac134_ac135_partner_events(client, monkeypatch):
    t = await deal(client)
    await t.sign(deposit=False)
    i = await t.buyer.post("/intents/generate", {"order_id": t.oid, "purpose": "DEPOSIT"})
    worker = await person(client, "SERVICE_WORKER")
    await worker.post("/events/ingest", signed(i), (503, "PARTNER_UNAVAILABLE"))
    monkeypatch.setattr(get_settings(), "PAYMENT_WEBHOOK_SECRET", SECRET)
    assert (await worker.post("/events/ingest", signed(i, secret="wrong")))["result"] == "UNVERIFIED"
    assert await t.finance.get("/payments", order_id=t.oid) == []
    e = await worker.post("/events/ingest", signed(i))
    assert (e["result"], e["duplicate"]) == ("APPLIED", False)
    again = await worker.post("/events/ingest", signed(i))
    assert again["id"] == e["id"] and again["duplicate"] is True
    assert (await worker.post("/events/ingest", signed(i, ref="EVT-2")))["result"] == "DUPLICATE"  # same transfer, new event
    assert (await worker.post("/events/ingest", signed(i, amount="999")))["result"] == "CONFLICT"
    assert await inbox(t.finance, "conflict")
    paid = await t.finance.get("/payments", order_id=t.oid)
    assert [D(p["amount"]) for p in paid] == [D(200)] and (await t.buyer.get(f"/orders/{t.oid}"))["advance_received"] == "200"
    assert (await t.finance.post(f"/events/{e['id']}/replay"))["replayed"] == "DUPLICATE"
    assert (await t.buyer.get(f"/orders/{t.oid}"))["advance_received"] == "200"
    assert await t.farmer.get("/events") == []
    await t.buyer.post("/events/ingest", signed(i), 403)


async def test_every_srs_endpoint_exists():
    from app.main import app

    have = {(m.upper(), re.sub(r"\{[^}]+\}", "{id}", p)) for p, ops in app.openapi()["paths"].items() for m in ops}
    rows = [r for f in glob.glob("../docs/srs/modules/M*.md") for r in re.findall(r"\| API-[A-Z]+-\d+ \| (\w+) \| (/api/v1/\S+) \|", open(f, encoding="utf8").read())]
    missing = [r for r in rows if (r[0], re.sub(r"\{[^}]+\}", "{id}", r[1])) not in have]
    assert len(rows) == 390 and missing == []


async def test_suspension_by_case_is_not_lifted_by_another_appeal(client):
    """An overturned case lifts its own restriction only."""
    t = await trade(client)
    for _ in range(2):
        await person(client, "MARKETPLACE_MODERATOR")
    c = await t.buyer.post("/complaints/open", {"category": "MISLEADING_PRICE", "description": "The price changed at pickup", "target_org_id": t.farmer.org})
    owner = await as_user(client, c["owner_id"])
    await owner.post(f"/complaints/{c['id']}/close", {"action": "SUSPEND", "outcome": "Confirmed"})
    async with AsyncSessionLocal() as db:
        await db.execute(update(Organization).where(Organization.id == uuid.UUID(t.farmer.org)).values(suspend_reason="Other case"))
        await db.commit()
    p = await t.farmer.post("/appeals", {"complaint_id": c["id"], "reason": "This was a typing error"})
    p = await t.farmer.post(f"/appeals/{p['id']}/submit")
    await (await as_user(client, p["reviewer_id"])).post(f"/appeals/{p['id']}/decide", {"decision": "OVERTURNED", "outcome": "Typing error"})
    await t.new_listing(publish=False, expect=(403, "ORGANIZATION_SUSPENDED"))
