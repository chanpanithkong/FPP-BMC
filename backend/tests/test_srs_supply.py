"""Acceptance criteria AC-001 to AC-034 (M01 access, M02 farms, M03 seasons, M04 forecasts)."""
from decimal import Decimal as D
import re

import pytest
from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.models.access import AlertTask
from tests.kit import Api, admin, at, day, deliver_alerts, inbox, later, new_crop, new_farm, person, trade

pytestmark = pytest.mark.asyncio
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 64


async def pending(**where) -> list[AlertTask]:
    async with AsyncSessionLocal() as db:
        return list((await db.execute(select(AlertTask).filter_by(**where))).scalars().all())


# ------------------------------------------------------------------ M01
async def test_ac001_two_retries_return_one_account_and_unverified_cannot_trade(client):
    a = await admin(client)
    body = {"phone": "+855 12 777 001", "full_name_en": "Retry Person"}
    u1, u2 = await a.post("/users/register", body), await a.post("/users/register", body)
    assert u1["id"] == u2["id"] and (u1["existing"], u2["existing"]) == (False, True)
    assert "012777001" not in str(u1) and "hash" not in str(u1)
    anyone = Api(client, None)
    ch = await anyone.post("/auth/challenge", {"phone": "012777001"})
    wrong = "000000" if ch["dev_code"] != "000000" else "111111"
    assert (await anyone.raw("POST", "/auth/login", {"phone": "012777001", "otp": wrong})).status_code == 401
    ok = await anyone.post("/auth/login", {"phone": "012777001", "otp": ch["dev_code"]})
    me = await Api(client, ok["access_token"]).get("/auth/me")
    assert me["verified"] is True
    assert (await anyone.raw("POST", "/auth/login", {"phone": "012777001", "otp": ch["dev_code"]})).status_code == 401  # single use
    t = await trade(client)
    stranger = await person(client, "BUYER", "INDIVIDUAL", verified=False)
    await t.hold(500, stranger, expect=(403, "IDENTITY_UNVERIFIED"))


async def test_ac002_suspended_user_loses_access_at_once(client):
    t = await trade(client)
    offer = await t.buyer.post("/offers", {"listing_id": t.listing, "quantity": "500", "price": "0.45", "currency": "USD", "expires_at": "2026-12-25T00:00:00Z"})
    a = await admin(client)
    u = await a.post(f"/users/{t.buyer.user_id}/disable", {"reason": "Fraud review"})
    assert u["active"] is False
    await t.buyer.post(f"/offers/{offer['id']}/submit", {}, 401)
    h = await a.get(f"/users/{t.buyer.user_id}/history")
    assert h[-1]["action"] == "DISABLE" and h[-1]["reason"] == "Fraud review"


async def test_ac003_individual_orders_without_company(client):
    t = await trade(client)
    home = await person(client, "BUYER", "INDIVIDUAL")
    o = await t.order(500, home, confirm=False)
    assert o["kind"] == "PERSONAL" and o["total"] == "250"


async def test_ac004_suspended_org_keeps_history_but_cannot_start_trades(client):
    t = await trade(client)
    o = await t.order(500)
    a = await admin(client)
    await a.post(f"/organizations/{t.farmer.org}/suspend", {"reason": "Complaint"})
    await t.new_listing(publish=False, expect=(403, "ORGANIZATION_SUSPENDED"))
    await t.hold(500, expect=(403, "ORGANIZATION_SUSPENDED"))
    assert (await t.farmer.get(f"/orders/{o['id']}"))["status"] == "CONFIRMED"
    assert await t.farmer.get(f"/orders/{o['id']}/history")


async def test_ac005_duties_follow_the_selected_organization(client):
    t = await trade(client)
    other = await person(client, "BUYER", "BUSINESS_BUYER")
    o = await t.order(500, confirm=False)
    await other.get(f"/orders/{o['id']}", (404, "RESOURCE_UNAVAILABLE"))
    await other.post(f"/orders/{o['id']}/cancel", {"reason": "not mine"}, (404, "RESOURCE_UNAVAILABLE"))
    forged = Api(client, other.token, t.buyer.org)
    await forged.get("/orders", (403, "MANDATE_INVALID"))
    # An inspector seconded to one buyer does not keep the platform-wide view there.
    insp = await person(client, "QUALITY_INSPECTOR", org=t.buyer.org)
    assert (await insp.get("/orders"))[0]["id"] == o["id"]
    foreign = await (await trade(client)).order(500, confirm=False)
    await insp.get(f"/orders/{foreign['id']}", 404)


async def test_ac006_delegated_access_ends_at_the_recorded_instant(client):
    t = await trade(client)
    a = await admin(client)
    helper = await person(client, "BUYER")
    m = await a.post("/memberships", {"user_id": helper.user_id, "organization_id": t.buyer.org, "role_code": "BUYER", "ends_at": "2026-12-20T17:00:00"})
    helper.org = t.buyer.org
    at("2026-12-20T09:59:59+00:00")  # 16:59:59 in Phnom Penh
    await helper.get("/orders")
    at("2026-12-20T10:00:00+00:00")
    await helper.get("/orders", (403, "MANDATE_INVALID"))
    assert (await a.get(f"/memberships/{m['id']}"))["state"] == "ENDED"


async def test_ac007_ac008_evidence_is_private_and_reviewed_by_somebody_else(client):
    ops, mod = await person(client, "PLATFORM_ADMINISTRATOR"), await person(client, "MARKETPLACE_MODERATOR")
    r = await client.post("/api/v1/evidence", headers={"Authorization": f"Bearer {ops.token}"}, files={"file": ("id.png", PNG, "image/png")}, data={"purpose": "IDENTITY"})
    ref = r.json()["data"]["ref"]
    org = await ops.post("/organizations", {"kind": "HOUSEHOLD_FARMER", "name_en": "Evidence Farm", "name_km": "កសិដ្ឋាន", "region": "Kampot"})
    await ops.post(f"/organizations/{org['id']}/activate", {}, (409, "VERIFICATION_REQUIRED"))
    v = await ops.post("/verifications", {"organization_id": org["id"], "evidence_ref": ref})
    v = await ops.post(f"/verifications/{v['id']}/submit", {"row_version": v["row_version"]})
    await ops.post(f"/verifications/{v['id']}/decide", {"decision": "APPROVE"}, 403)
    farmer = await person(client, "FARMER", org=org["id"])
    assert "evidence_ref" not in (await farmer.get("/verifications"))[0]
    await farmer.post(f"/verifications/{v['id']}/decide", {"decision": "APPROVE"}, 403)
    fid = ref.split(":")[1]
    assert (await farmer.raw("GET", f"/evidence/{fid}")).status_code == 404
    assert (await mod.raw("GET", f"/evidence/{fid}")).content == PNG
    await mod.post(f"/verifications/{v['id']}/decide", {"decision": "REJECT"}, (422, "REASON_REQUIRED"))
    await mod.post(f"/verifications/{v['id']}/decide", {"decision": "APPROVE"})
    await ops.post(f"/organizations/{org['id']}/activate")
    farm = await new_farm(farmer)
    public = await (await person(client, "BUYER", "INDIVIDUAL")).get(f"/farms/{farm}")
    assert public["verified"] is True and ref not in str(public) and "organization_id" not in public


async def test_verification_expiry_removes_badge(client):
    t = await trade(client)
    ops, mod = await person(client, "PLATFORM_ADMINISTRATOR"), await person(client, "MARKETPLACE_MODERATOR")
    v = await ops.post("/verifications", {"organization_id": t.farmer.org, "evidence_ref": "demo:x", "expires_on": day(5)})
    await ops.post(f"/verifications/{v['id']}/submit")
    await mod.post(f"/verifications/{v['id']}/decide", {"decision": "APPROVE"})
    later(days=6)
    await deliver_alerts()
    assert (await t.farmer.get(f"/farms/{t.farm}"))["verified"] is False
    await t.farmer.post(f"/listings/{t.listing}/pause")
    await t.farmer.post(f"/listings/{t.listing}/publish", {}, (409, "VERIFICATION_REQUIRED"))


# ------------------------------------------------------------------ M02
async def test_ac009_ac010_two_farms_and_public_area_only(client):
    f = await person(client, "FARMER", "HOUSEHOLD_FARMER")
    a, b = await new_farm(f), await new_farm(f)
    assert a != b
    await f.post("/locations", {"farm_id": a, "latitude": "13.7541", "longitude": "103.3302", "instructions": "Blue gate"})
    buyer = await person(client, "BUYER", "INDIVIDUAL")
    seen = await buyer.get(f"/farms/{a}")
    assert seen["commune"] == "Srah Chik" and not {"latitude", "district", "organization_id"} & seen.keys()
    assert await buyer.get("/locations") == []
    await buyer.post("/farms/register", {"display_name": "X", "province": "Kampot", "district": "Aa", "commune": "Bb"}, 403)


async def test_unverified_seller_cannot_register_farm(client):
    ops = await person(client, "PLATFORM_ADMINISTRATOR")
    org = await ops.post("/organizations", {"kind": "HOUSEHOLD_FARMER", "name_en": "New Farm Org", "name_km": "ថ្មី", "region": "Kampot"})
    f = await person(client, "FARMER", org=org["id"])
    await f.post("/farms/register", {"display_name": "X", "province": "Kampot", "district": "Aa", "commune": "Bb"}, (403, "ORGANIZATION_SUSPENDED"))


async def test_ac011_ac012_plot_codes_and_retirement(client):
    t = await trade(client)
    await t.farmer.post("/plots/register", {"farm_id": t.farm, "plot_code": "p01", "area_ha": "1"}, (409, "DUPLICATE_PLOT"))
    await t.farmer.post(f"/plots/{t.plot}/retire", {}, (409, "OPEN_SEASON"))
    o = await t.order(500)
    await t.buyer.post(f"/orders/{o['id']}/cancel", {"reason": "Agreed cancel", "evidence_ref": "msg-1"})
    await t.lot(900)
    await t.farmer.post(f"/supply-pools/{t.pool}/calculate", {"final": True})
    await t.farmer.post(f"/seasons/{t.season}/close")
    await t.farmer.post(f"/plots/{t.plot}/retire")
    await t.farmer.post("/seasons/open", {"plot_id": t.plot, "crop_id": t.crop, "planted_on": day(-9), "area_ha": "1"}, (409, "PLOT_RETIRED"))
    assert (await t.farmer.get(f"/plots/{t.plot}"))["active"] is False
    assert (await t.farmer.get("/seasons", plot_id=t.plot))[0]["id"] == t.season
    assert (await t.buyer.get(f"/orders/{o['id']}"))["lines"][0]["snapshot"]["season"]


async def test_ac013_invalid_latitude(client):
    f = await person(client, "FARMER", "HOUSEHOLD_FARMER")
    farm = await new_farm(f)
    await f.post("/locations", {"farm_id": farm, "latitude": "113.75", "longitude": "103.33"}, (422, "INVALID_LATITUDE"))
    loc = await f.post("/locations", {"farm_id": farm, "latitude": "51.5", "longitude": "103.3"})
    await f.post(f"/locations/{loc['id']}/verify", {}, (422, "OUTSIDE_SERVICE_AREA"))
    ok = await f.patch(f"/locations/{loc['id']}", {"row_version": loc["row_version"], "latitude": "13.75"})
    await f.post(f"/locations/{loc['id']}/verify", {}, (422, "LANDMARK_REQUIRED"))
    await f.patch(f"/locations/{loc['id']}", {"row_version": ok["row_version"], "instructions": "Blue gate", "consent_ref": "doc-1"})
    assert (await f.post(f"/locations/{loc['id']}/verify"))["verified_at"]


async def test_ac014_pickup_pin_only_for_trade_parties(client):
    t = await trade(client)
    loc = await t.farmer.post("/locations", {"farm_id": t.farm, "latitude": "13.75", "longitude": "103.33", "instructions": "Blue gate", "consent_ref": "c1"})
    await t.farmer.post(f"/locations/{loc['id']}/verify")
    await t.farmer.post(f"/locations/{loc['id']}/share", {"organization_id": t.buyer.org}, (409, "NO_TRADE_RELATION"))
    o = await t.order(500)
    await t.buyer.get(f"/locations/{loc['id']}", 404)
    await t.farmer.post(f"/locations/{loc['id']}/share", {"organization_id": t.buyer.org})
    got = await t.buyer.get(f"/locations/{loc['id']}")
    assert got["latitude"] == "13.75" and "consent_ref" not in got
    await (await person(client, "BUYER", "INDIVIDUAL")).get(f"/locations/{loc['id']}", (404, "RESOURCE_UNAVAILABLE"))
    await t.buyer.post(f"/orders/{o['id']}/cancel", {"reason": "Change of plan", "evidence_ref": "letter-1"})
    await t.buyer.get(f"/locations/{loc['id']}", 404)


async def mandated(client, t, **kw):
    coop = await person(client, "COOPERATIVE_AGENT", "COOPERATIVE")
    m = await t.farmer.post("/mandates", {"farm_id": t.farm, "agent_id": coop.org, "crop_scope": [t.crop], "starts_on": day(), "ends_on": day(60), **kw})
    return coop, m


async def test_ac015_mandate_scope_and_quantity(client):
    t = await trade(client)
    coop, m = await mandated(client, t, limits={"max_quantity": "1000"})
    await t.new_listing(coop, publish=False, expect=(403, "MANDATE_INVALID"))
    await t.farmer.post(f"/mandates/{m['id']}/approve", {}, 403)  # the proposer cannot sign for the other party
    await coop.post(f"/mandates/{m['id']}/approve")
    listing = await t.new_listing(coop)
    await t.hold(1500, listing=listing["id"], expect=(403, "MANDATE_INVALID"))
    await t.hold(1000, listing=listing["id"])
    await t.hold(500, listing=listing["id"], expect=(403, "MANDATE_INVALID"))
    rice = await new_crop(await admin(client), "Rice")
    p = await t.farmer.post("/plots/register", {"farm_id": t.farm, "plot_code": "R1", "area_ha": "1"})
    s = await t.farmer.post("/seasons/open", {"plot_id": p["id"], "crop_id": rice, "planted_on": day(-30), "area_ha": "1"})
    f = await t.farmer.post("/forecasts", {"season_id": s["id"], "start_on": day(20), "end_on": day(30), "estimate": "1000"})
    await t.farmer.post(f"/forecasts/{f['id']}/publish")
    pool = (await t.farmer.get("/supply-pools", season_id=s["id"]))[0]["id"]
    await t.new_listing(coop, publish=False, pool_id=pool, expect=(403, "MANDATE_INVALID"))


async def test_ac016_revocation_stops_new_commitments_and_keeps_orders(client):
    t = await trade(client)
    coop, m = await mandated(client, t)
    await coop.post(f"/mandates/{m['id']}/approve")
    listing = (await t.new_listing(coop))["id"]
    h = await t.hold(500, listing=listing)
    o = await t.buyer.post("/orders", {"reservation_id": h["id"]})
    o = await coop.post(f"/orders/{o['id']}/confirm")
    h2 = await t.hold(500, listing=listing)
    await t.farmer.post(f"/mandates/{m['id']}/revoke", {"reason": "Season ended"})
    await t.hold(500, listing=listing, expect=(409, "LISTING_UNAVAILABLE"))
    await t.buyer.post("/orders", {"reservation_id": h2["id"]}, (403, "MANDATE_INVALID"))
    assert (await coop.get(f"/orders/{o['id']}"))["status"] == "CONFIRMED"
    assert (await t.farmer.get(f"/orders/{o['id']}"))["status"] == "CONFIRMED"


# ------------------------------------------------------------------ M03
async def test_ac017_ac018_crop_catalogue_and_frozen_grades(client):
    a = await admin(client)
    one, two = await new_crop(a), await new_crop(a)
    assert one != two
    t = await trade(client)
    o = await t.order(500)
    await a.post(f"/crops/{t.crop}/retire")
    c = await a.get(f"/crops/{t.crop}")
    await a.patch(f"/crops/{t.crop}", {"row_version": c["row_version"], "grade_scheme": {"A": "Changed"}}, (409, "INVALID_STATE"))
    assert (await t.buyer.get(f"/orders/{o['id']}"))["lines"][0]["snapshot"]["grade_label"] == "Export"
    await t.farmer.post("/seasons/open", {"plot_id": t.plot, "crop_id": t.crop, "planted_on": day(-1), "area_ha": "1"}, (409, "CROP_RETIRED"))


async def test_ac019_area_must_fit_the_plot(client):
    t = await trade(client)
    p = await t.farmer.post("/plots/register", {"farm_id": t.farm, "plot_code": "P09", "area_ha": "2"})
    body = {"plot_id": p["id"], "crop_id": t.crop, "planted_on": day(-5)}
    await t.farmer.post("/seasons/open", {**body, "area_ha": "3"}, (422, "AREA_EXCEEDS_PLOT"))
    await t.farmer.post("/seasons/open", {**body, "area_ha": "1.5"})
    await t.farmer.post("/seasons/open", {**body, "area_ha": "0.6"}, (422, "AREA_EXCEEDS_PLOT"))


async def test_ac020_open_promise_prevents_closure(client):
    t = await trade(client)
    o = await t.order(500)
    await t.farmer.post(f"/seasons/{t.season}/close", {}, (409, "INVALID_STATE"))
    await t.lot(900)
    await t.farmer.post(f"/seasons/{t.season}/close", {}, (409, "OPEN_COMMITMENTS"))
    await t.buyer.post(f"/orders/{o['id']}/cancel", {"reason": "Agreed cancel", "evidence_ref": "msg-1"})
    await t.farmer.post(f"/seasons/{t.season}/close", {}, (409, "HARVEST_NOT_FINAL"))
    await t.farmer.post(f"/supply-pools/{t.pool}/calculate", {"final": True})
    assert (await t.farmer.post(f"/seasons/{t.season}/close"))["status"] == "CLOSED"
    assert (await t.farmer.get(f"/listings/{t.listing}"))["status"] == "CLOSED"


async def test_ac021_ac022_observations_append_only(client):
    t = await trade(client)
    o = await t.farmer.post("/observations/record", {"season_id": t.season, "stage": "FLOWERING", "observed_on": day(-3), "note": "Good"})
    assert o["observed_on"] == day(-3) and o["submitted_at"][:10] != day(-3)
    c = await t.farmer.post(f"/observations/{o['id']}/correct", {"stage": "FRUITING", "observed_on": day(-3), "note": "Wrong stage"})
    assert c["prior_id"] == o["id"]
    first = await t.farmer.get(f"/observations/{o['id']}")
    assert first["stage"] == "FLOWERING" and first["corrected"] is True
    await t.farmer.post("/observations/record", {"season_id": t.season, "stage": "FLOWERING", "observed_on": day(2)}, (422, "INVALID_DATE"))


async def test_ac023_ac024_reminders(client):
    t = await trade(client)
    m1 = await t.farmer.post("/milestones", {"season_id": t.season, "kind": "FORECAST_REVIEW", "target_on": "2027-01-08"})
    m2 = await t.farmer.post("/milestones", {"season_id": t.season, "kind": "PICKING_READINESS", "target_on": "2027-01-08"})
    assert m1["owner_id"] == t.farmer.user_id
    await t.farmer.post(f"/milestones/{m2['id']}/complete")
    assert not [n for n in await inbox(t.farmer) if "is due" in n["title"]]
    at("2027-01-08T01:00:00+00:00")
    due = [n["title"] for n in await inbox(t.farmer) if "is due" in n["title"]]
    assert len(due) == 1 and "forecast review" in due[0]


# ------------------------------------------------------------------ M04
async def test_ac025_reserve_limits_the_ceiling(client):
    t = await trade(client)
    c = await t.claims()
    assert (c["cap"], c["available"]) == (D(9000), D(9000))
    for bad in ({"estimate": "-1"}, {"estimate": "10", "reserve_rate": "1.1"}):
        await t.farmer.post(f"/forecasts/{t.forecast}/revise", {"start_on": "2027-01-15", "end_on": "2027-01-20", **bad}, 422)
    await t.revise(10, start="2027-01-20", end="2027-01-15", expect=(422, "INVALID_WINDOW"))


async def test_ac026_ac034_one_dated_revision_notice(client):
    t = await trade(client)
    await t.buyer.post("/watchlists", {"crop_id": t.crop, "earliest": day(), "latest": "2027-02-28", "min_qty": "500"})
    await t.order(500)
    old = t.forecast
    await t.revise(10000, "2027-01-22", "2027-01-27")
    assert (await t.farmer.get(f"/forecasts/{old}"))["status"] == "SUPERSEDED"
    notes = await inbox(t.buyer, "Harvest revision")
    assert len(notes) == 1 and "2027-01-15" in notes[0]["message"] and "2027-01-22" in notes[0]["message"]
    reminders = [x for x in await pending(kind="FORECAST_REVIEW") if str(x.user_id) == t.farmer.user_id]
    assert sorted(x.status for x in reminders) == ["CANCELLED", "PENDING"]
    assert next(x for x in reminders if x.status == "PENDING").due_at.date().isoformat() == "2027-01-15"


async def test_ac027_shared_pool_across_direct_and_cooperative(client):
    t = await trade(client)
    coop, m = await mandated(client, t)
    await coop.post(f"/mandates/{m['id']}/approve")
    other = (await t.new_listing(coop))["id"]
    await t.order(2000)
    assert (await t.claims())["available"] == 7000
    assert (await t.buyer.get(f"/listings/{other}"))["available"] == "7000" == (await t.buyer.get(f"/listings/{t.listing}"))["available"]
    e = await t.hold(7050, listing=other, expect=(409, "CAPACITY_CHANGED"))
    assert e["details"]["available"] == "7000"


async def test_ac028_ac029_ac030_shortfall_needs_buyer_consent(client):
    t = await trade(client)
    o = await t.order(2000)
    f = await t.revise(2000)
    assert len(f["shortfalls"]) == 1
    c = await t.claims()
    assert (c["cap"], c["available"], c["at_risk"], c["committed"]) == (D(1800), D(0), D(200), D(2000))
    s = (await t.buyer.get("/shortfalls", order_id=o["id"]))[0]
    assert (s["deficit"], s["promised"], s["status"]) == ("200", "2000", "OPEN")
    await t.hold(500, expect=(409, "CAPACITY_CHANGED"))
    await t.buyer.post(f"/shortfalls/{s['id']}/resolve", {"action": "ACCEPT"}, (409, "INVALID_STATE"))
    await t.farmer.post(f"/shortfalls/{s['id']}/resolve", {"action": "PROPOSE", "proposal": {"quantity": "1800", "deliver_from": "2027-01-18", "deliver_to": "2027-01-22"}})
    await t.farmer.post(f"/shortfalls/{s['id']}/resolve", {"action": "ACCEPT"}, (403, "MANDATE_INVALID"))
    assert (await t.buyer.get(f"/orders/{o['id']}"))["quantity"] == "2000"
    done = await t.buyer.post(f"/shortfalls/{s['id']}/resolve", {"action": "ACCEPT"})
    assert done["status"] == "RESOLVED"
    o = await t.buyer.get(f"/orders/{o['id']}")
    assert (o["quantity"], o["total"]) == ("1800", "900")
    assert [(x["qty"], x["state"]) for x in o["lines"]] == [("2000", "SUPERSEDED"), ("1800", "CURRENT")]
    assert o["lines"][1]["snapshot"]["deliver_from"] == "2027-01-18" and o["lines"][0]["snapshot"]["deliver_from"] == "2027-01-15"
    assert (await t.claims())["at_risk"] == 0


async def test_ac030_refusal_keeps_the_original_promise(client):
    t = await trade(client)
    o = await t.order(2000)
    await t.revise(2000)
    s = (await t.buyer.get("/shortfalls", order_id=o["id"]))[0]
    await t.farmer.post(f"/shortfalls/{s['id']}/resolve", {"action": "PROPOSE", "proposal": {"quantity": "1800"}})
    d = await t.buyer.post(f"/shortfalls/{s['id']}/resolve", {"action": "DISPUTE", "note": "Contract"})
    assert d["status"] == "DISPUTED" and (await t.buyer.get(f"/orders/{o['id']}"))["quantity"] == "2000"
    await t.farmer.post(f"/shortfalls/{s['id']}/resolve", {"action": "WITHDRAW"}, (409, "CAPACITY_CHANGED"))
    await t.revise(3000)
    assert (await t.farmer.post(f"/shortfalls/{s['id']}/resolve", {"action": "WITHDRAW"}))["decision"] == "ORIGINAL_KEPT"


async def test_ac031_ac032_readiness_needs_the_farmer(client):
    t = await trade(client)
    await t.order(500)
    at("2027-01-16T02:00:00+00:00")
    assert await inbox(t.buyer, "is ready") == []
    assert len(await inbox(t.farmer, "is the harvest ready")) == 1
    r = await t.farmer.post("/readiness", {"forecast_id": t.forecast, "available_on": "2027-01-16"})
    assert await inbox(t.buyer, "is ready") == []
    await t.farmer.post(f"/readiness/{r['id']}/confirm")
    assert len(await inbox(t.buyer, "is ready")) == 1
    assert (await t.buyer.get(f"/listings/{t.listing}"))["stage"] == "READY"
    await t.farmer.post(f"/readiness/{r['id']}/withdraw", {"reason": "Rain damage"})
    assert len(await inbox(t.buyer, "Correction")) == 1
    assert (await t.buyer.get(f"/listings/{t.listing}"))["stage"] == "GROWING"
    await t.buyer.post(f"/readiness/{r['id']}/confirm", {}, 403)


async def test_ac033_final_measured_supply_replaces_forecast(client):
    t = await trade(client)
    await t.lot(1850, 50)
    assert (await t.claims())["cap"] == 9000  # lots back the forecast, they do not add to it
    await t.farmer.post(f"/supply-pools/{t.pool}/calculate", {"final": True, "final_net_yield": "9000"}, (422, "MASS_IMBALANCE"))
    p = await t.farmer.post(f"/supply-pools/{t.pool}/calculate", {"final": True})
    assert (p["cap"], p["phase"]) == ("1800", "FINAL")
    await t.revise(9000, expect=(409, "HARVEST_FINAL"))
    await t.farmer.post("/lots/register", {"season_id": t.season, "harvest_on": day(), "grade": "A", "gross": "20", "tare": "10", "location": "Shed"}, (409, "HARVEST_FINAL"))


async def test_manual_freeze_and_blocked_quantity(client):
    t = await trade(client)
    await t.farmer.post(f"/supply-pools/{t.pool}/freeze", {"reason": "Storm"})
    await t.hold(500, expect=(409, "CAPACITY_CHANGED"))
    p = await t.farmer.post(f"/supply-pools/{t.pool}/freeze", {"frozen": False})
    await t.farmer.patch(f"/supply-pools/{t.pool}", {"row_version": p["row_version"], "blocked": "8600"})
    await t.hold(500, expect=(409, "CAPACITY_CHANGED"))
    await t.buyer.post(f"/supply-pools/{t.pool}/freeze", {}, (403, "MANDATE_INVALID"))
    public = await t.buyer.get(f"/supply-pools/{t.pool}")
    assert not {"cap", "held", "committed"} & public.keys()


async def test_numbers_follow_appendix_g(client):
    t = await trade(client)
    o = await t.order(500)
    assert re.fullmatch(r"KF-BM01-2026-\d{6}", o["doc_no"])
