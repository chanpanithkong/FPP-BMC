"""LOC-05 quoted units, the Appendix K harvest bulletin and the caller's address."""
from types import SimpleNamespace
import io

import pytest

from app.core.deps import get_client_ip
from tests.kit import day, person, trade

pytestmark = pytest.mark.asyncio
LATER = "2027-01-10T10:00:00Z"


async def test_loc05_tonnes_become_kilograms_and_the_quote_is_kept(client):
    t = await trade(client)
    r = await t.buyer.post("/requests", {"crop_id": t.crop, "grade": "A", "quantity": "2.5", "budget": "450", "unit": "t", "required_on": day(30), "location": "Phnom Penh"})
    assert (r["quantity"], r["budget"]) == ("2500", "0.45")
    assert r["quoted"] == {"quantity": {"value": "2.5", "unit": "t", "factor": "1000"}, "budget": {"value": "450", "unit": "t", "factor": "1000"}}
    # A later edit in kg replaces only the field it changes.
    r = await t.buyer.patch(f"/requests/{r['id']}", {"row_version": r["row_version"], "quantity": "900"})
    assert r["quantity"] == "900" and r["quoted"]["quantity"]["unit"] == "kg" and r["quoted"]["budget"]["unit"] == "t"

    x = await t.new_listing(rate="480", minimum="0.5", step="0.05", unit="t")
    assert (x["rate"], x["minimum"], x["step"]) == ("0.48", "500", "50")


async def test_loc05_hold_offer_and_counter_in_tonnes(client):
    t = await trade(client)
    before = (await t.claims())["available"]
    h = await t.buyer.post("/reservations", {"listing_id": t.listing, "quantity": "1", "unit": "t"})
    assert h["quantity"] == "1000" and h["quoted"]["quantity"]["value"] == "1" and before - (await t.claims())["available"] == 1000
    o = await t.buyer.post("/offers", {"listing_id": t.listing, "quantity": "1", "price": "400", "unit": "t", "currency": "USD", "expires_at": LATER})
    o = await t.buyer.post(f"/offers/{o['id']}/submit")
    assert (o["latest"]["quantity"], o["latest"]["price"]) == ("1000", "0.4")
    c = await t.farmer.post(f"/counters/{o['latest']['counter_id']}/submit", {"quantity": "1.5", "price": "450", "unit": "t", "due_on": "2027-01-18", "expires_at": LATER})
    assert (c["quantity"], c["price"], c["quoted"]["quantity"]["value"]) == ("1500", "0.45", "1.5")
    won = await t.buyer.post(f"/counters/{c['id']}/accept")
    held = await t.buyer.get(f"/reservations/{won['reservation_id']}")
    assert held["quantity"] == "1500" and held["quoted"]["price"]["unit"] == "t"


async def test_loc05_unweighed_packages_and_inexact_prices_are_refused(client):
    t = await trade(client)
    base = {"crop_id": t.crop, "grade": "A", "quantity": "10", "required_on": day(30), "location": "Phnom Penh"}
    await t.buyer.post("/requests", {**base, "unit": "sack"}, 422)
    await t.buyer.post("/requests", {**base, "unit": "t", "budget": "450.0001"}, 422)
    # The stored quote is the server's record, never the caller's.
    r = await t.buyer.post("/requests", {**base, "quoted": {"quantity": {"value": "1", "unit": "sack", "factor": "10"}}})
    assert r["quoted"]["quantity"] == {"value": "10", "unit": "kg", "factor": "1"}


async def test_appendix_k_harvest_bulletin(client):
    t = await trade(client)
    stranger = await person(client, "BUYER", "INDIVIDUAL")
    r = await stranger.raw("GET", f"/forecasts/{t.forecast}/bulletin")
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf" and r.content.startswith(b"%PDF") and len(io.BytesIO(r.content).getvalue()) > 800
    old = t.forecast
    await t.revise(9000)
    await stranger.get(f"/forecasts/{old}/bulletin", (409, "INVALID_STATE"))


async def test_a_caller_cannot_choose_the_audited_address():
    req = lambda h: SimpleNamespace(headers=h, client=SimpleNamespace(host="10.0.0.9"))  # noqa: E731
    assert get_client_ip(req({"X-Forwarded-For": "1.2.3.4"})) == "10.0.0.9"
    assert get_client_ip(req({"X-Forwarded-For": "1.2.3.4", "X-Real-IP": "203.0.113.7"})) == "203.0.113.7"
