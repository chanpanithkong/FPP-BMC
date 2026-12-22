"""Acceptance criteria AC-035 to AC-051 (M05 listings and discovery, M06 demand and prices)."""
import io

from PIL import Image
from PIL.PngImagePlugin import PngInfo
import pytest

from tests.kit import Api, admin, day, inbox, later, new_crop, person, trade

pytestmark = pytest.mark.asyncio
_buf = io.BytesIO()
_meta = PngInfo()
_meta.add_text("GPS", "13.5859,102.9737")
Image.new("RGB", (4, 4), "green").save(_buf, "PNG", pnginfo=_meta)
PNG = _buf.getvalue()


async def search(a: Api, **filters):
    return (await a.post("/searches/run", {"filters": filters}))["results"]


async def test_ac035_listing_shows_terms_and_window(client):
    t = await trade(client)
    x = await t.buyer.get(f"/listings/{t.listing}")
    assert (x["rate"], x["currency"], x["minimum"], x["step"], x["grade"], x["harvest_from"]) == ("0.5", "USD", "500", "50", "A", "2027-01-15")
    assert x["public_area"] == "Srah Chik, Banteay Meanchey" and "mandate_id" not in x
    await t.new_listing(publish=False, grade="Z", expect=(422, "INVALID_GRADE"))
    await t.new_listing(publish=False, expires_at="2026-01-01T00:00:00Z", expect=(422, "INVALID_EXPIRY"))


async def test_ac036_pause_blocks_holds_and_keeps_orders(client):
    t = await trade(client)
    o = await t.order(500)
    x = await t.farmer.post(f"/listings/{t.listing}/pause")
    await t.hold(500, expect=(409, "LISTING_UNAVAILABLE"))
    assert (await t.buyer.get(f"/orders/{o['id']}"))["status"] == "CONFIRMED"
    await t.farmer.patch(f"/listings/{t.listing}", {"row_version": x["row_version"], "rate": "0.60"})
    assert (await t.buyer.get(f"/orders/{o['id']}"))["lines"][0]["unit_price"] == "0.5"
    await t.farmer.patch(f"/listings/{t.listing}", {"row_version": x["row_version"], "rate": "0.70"}, (412, "VERSION_CHANGED"))
    await t.farmer.post(f"/listings/{t.listing}/publish")


async def test_ac037_ac038_media_label_and_removal(client):
    t = await trade(client)
    h = {"Authorization": f"Bearer {t.farmer.token}", "X-Org-Id": t.farmer.org}
    up = {"data": {"listing_id": t.listing, "taken_on": day(-4), "caption": "Orchard"}}
    r = await client.post("/api/v1/listing-media/upload", headers={**h, "Idempotency-Key": "m1"}, files={"file": ("a.png", PNG, "image/png")}, **up)
    assert r.status_code == 200, r.text
    m = r.json()["data"]
    assert m["caption"] == f"Orchard ({day(-4)})" and "object_ref" not in m
    again = await client.post("/api/v1/listing-media/upload", headers={**h, "Idempotency-Key": "m1"}, files={"file": ("a.png", PNG, "image/png")}, **up)
    assert again.json()["data"]["id"] == m["id"]
    bad = await client.post("/api/v1/listing-media/upload", headers={**h, "Idempotency-Key": "m2"}, files={"file": ("a.png", b"<svg/>", "image/png")}, **up)
    assert bad.status_code == 422
    public = (await client.get(f"/api/v1/media/{m['id']}")).content
    assert Image.open(io.BytesIO(public)).size == (4, 4) and b"102.9737" in PNG and b"102.9737" not in public  # SEC-20: no metadata
    fake = await client.post("/api/v1/listing-media/upload", headers={**h, "Idempotency-Key": "m3"}, files={"file": ("a.png", PNG[:40], "image/png")}, **up)
    assert fake.status_code == 422  # SEC-14
    mod = await person(client, "MARKETPLACE_MODERATOR")
    await mod.post(f"/listing-media/{m['id']}/remove", {"reason": "Not this farm"})
    assert (await client.get(f"/api/v1/media/{m['id']}")).status_code == 404
    assert (await t.buyer.get(f"/listings/{t.listing}"))["photos"] == []


async def test_ac039_search_filters(client):
    jan = await trade(client)
    feb = await trade(client, window=("2027-02-10", "2027-02-20"), expires_at="2027-02-20T00:00:00Z")
    b = jan.buyer
    ids = {x["id"] for x in await search(b, crop="Mango", harvest_from="2027-01-01", harvest_to="2027-01-31")}
    assert jan.listing in ids and feb.listing not in ids
    assert await search(b, crop_id=jan.crop, province="Kampot") == []
    assert await search(b, crop_id=jan.crop, quantity="9050") == []
    assert await search(b, crop_id=jan.crop, max_price="0.49", currency="USD") == []
    assert await search(b, crop_id=jan.crop, grade="B") == [] and await search(b, crop_id=jan.crop, fulfillment="DELIVERY") == []
    full = {"province": "Banteay Meanchey", "quantity": "500", "max_price": "0.50", "currency": "USD", "grade": "A", "fulfillment": "PICKUP"}
    assert len(await search(b, crop_id=jan.crop, **full)) == 1
    await b.post("/searches/run", {"filters": {"max_price": "1"}}, (422, "CURRENCY_REQUIRED"))


async def test_ac040_ready_only_excludes_estimates(client):
    t = await trade(client)
    s = await t.buyer.post("/searches/run", {"filters": {"crop_id": t.crop}})
    assert s["results"][0]["stage"] == "GROWING"
    assert (await t.buyer.post(f"/searches/{s['id']}/refine", {"filters": {"stage": "READY"}}))["results"] == []
    r = await t.farmer.post("/readiness", {"forecast_id": t.forecast, "available_on": day()})
    await t.farmer.post(f"/readiness/{r['id']}/confirm")
    assert len((await t.buyer.post(f"/searches/{s['id']}/refine", {"filters": {}}))["results"]) == 1
    await t.lot(700)
    assert (await t.buyer.get(f"/listings/{t.listing}"))["stage"] == "AVAILABLE"
    await (await person(client, "BUYER", "INDIVIDUAL")).get(f"/searches/{s['id']}", 404)


async def test_ac041_ac042_watchlist_match_and_unsubscribe(client):
    t = await trade(client, listing=False)
    body = {"crop_id": t.crop, "earliest": "2027-01-01", "latest": "2027-01-31", "min_qty": "500"}
    hit = await t.buyer.post("/watchlists", {**body, "area": ["Banteay Meanchey"]})
    other = await person(client, "BUYER", "INDIVIDUAL")
    await other.post("/watchlists", {**body, "area": ["Kampot"]})
    quiet = await person(client, "BUYER", "INDIVIDUAL")
    w = await quiet.post("/watchlists", body)
    listing = await t.new_listing()
    assert (await quiet.post(f"/watchlists/{w['id']}/unsubscribe"))["cancelled_alerts"] >= 1
    assert len(await inbox(t.buyer, "watchlist")) == 1
    assert await inbox(other, "watchlist") == [] and await inbox(quiet, "watchlist") == []
    await t.farmer.post(f"/listings/{listing['id']}/pause")
    await t.farmer.post(f"/listings/{listing['id']}/publish")
    assert len(await inbox(t.buyer, "watchlist")) == 1  # the same revision is announced once
    await t.buyer.patch(f"/watchlists/{hit['id']}", {"row_version": hit["row_version"], "min_qty": "700"})


async def test_ac043_exhausted_supply_is_hidden_until_release(client):
    t = await trade(client, estimate=1000, reserve="0.5")
    looker = await person(client, "BUYER", "INDIVIDUAL")
    assert len(await search(looker, crop_id=t.crop)) == 1
    h = await t.hold(500)
    assert await search(looker, crop_id=t.crop) == []
    assert (await t.buyer.get(f"/reservations/{h['id']}"))["status"] == "HELD"
    await t.buyer.post(f"/reservations/{h['id']}/release")
    assert len(await search(looker, crop_id=t.crop)) == 1


async def new_request(t, qty="2000"):
    r = await t.buyer.post("/requests", {"crop_id": t.crop, "grade": "A", "quantity": qty, "required_on": "2027-01-15", "location": "Phnom Penh"})
    return await t.buyer.post(f"/requests/{r['id']}/publish")


async def test_ac044_ac045_request_lifecycle(client):
    t = await trade(client)
    r = await new_request(t)
    assert (r["status"], r["quantity"], r["required_on"]) == ("PUBLISHED", "2000", "2027-01-15")
    assert (await t.farmer.get(f"/requests/{r['id']}"))["id"] == r["id"]
    await t.farmer.post("/requests", {}, 403)
    offer = {"listing_id": t.listing, "request_id": r["id"], "quantity": "2000", "price": "0.45", "currency": "USD", "expires_at": "2026-12-30T00:00:00Z"}
    o = await t.buyer.post("/offers", offer)
    await t.buyer.post(f"/offers/{o['id']}/submit")
    await t.farmer.post(f"/offers/{o['id']}/accept")
    assert (await t.buyer.get(f"/requests/{r['id']}"))["status"] == "CLOSED"  # filled
    await t.buyer.post("/offers", offer, (409, "REQUEST_CLOSED"))


async def test_ac046_ac047_match_reasons_and_dismissal(client):
    t = await trade(client, estimate=1000, reserve="0")
    r = await new_request(t)
    m = (await t.buyer.post("/matches/generate", {"request_id": r["id"]}))[0]
    assert m["reasons"]["coverage"] == {"state": "PARTIAL", "percent": "50", "available": "1000"}
    assert m["reasons"]["product"]["grade_match"] is True and m["reasons"]["timing"]["state"] == "IN_WINDOW"
    await t.buyer.post(f"/matches/{m['id']}/dismiss", {})
    assert await t.buyer.post("/matches/generate", {"request_id": r["id"]}) == []
    assert await t.buyer.get("/matches", request_id=r["id"]) == []
    assert (await t.buyer.get(f"/listings/{t.listing}"))["id"] == t.listing
    assert len(await search(t.buyer, crop_id=t.crop)) == 1


async def sample(a: Api, crop: str, amount: str, unit: str = "kg"):
    s = await a.post("/price-samples", {"crop_id": crop, "area": "Banteay Meanchey", "market": "Poipet", "grade": "A", "unit": unit, "amount": amount, "observed_on": day(-1), "source": "Trader"})
    return await a.post(f"/price-samples/{s['id']}/submit")


async def test_ac048_to_ac051_price_benchmark(client):
    buyer, mod = await person(client, "BUYER", "BUSINESS_BUYER"), await person(client, "MARKETPLACE_MODERATOR")
    crop = await new_crop(await admin(client))
    cell = {"crop_id": crop, "area": "Banteay Meanchey", "grade": "A"}
    for amount in ("0.45", "0.60"):
        await mod.post(f"/price-samples/{(await sample(buyer, crop, amount))['id']}/approve")
    waiting = await sample(buyer, crop, "0.50")
    crate = await sample(buyer, crop, "9", unit="crate")
    await mod.post(f"/price-samples/{crate['id']}/approve")
    b = await mod.post("/price-bulletins/generate", cell)
    assert (b["median"], b["sample_count"], b["evidence"], b["excluded"]) == (None, 2, "INSUFFICIENT", 1)
    await buyer.post(f"/price-samples/{waiting['id']}/approve", {}, 403)
    await mod.post(f"/price-samples/{waiting['id']}/approve")
    b = await mod.post("/price-bulletins/generate", cell)
    assert (b["median"], b["sample_count"]) == ("0.5", 3)
    await buyer.get(f"/price-bulletins/{b['id']}", 404)
    await mod.post(f"/price-bulletins/{b['id']}/publish")
    assert (await buyer.get(f"/price-bulletins/{b['id']}"))["evidence"] == "CURRENT"
    await mod.post("/price-bulletins/generate", cell, (409, "DUPLICATE_BULLETIN"))
    await buyer.post("/price-bulletins/generate", cell, 403)
    later(days=8)
    assert (await buyer.get(f"/price-bulletins/{b['id']}"))["evidence"] == "STALE"


async def test_price_units_and_self_review(client):
    buyer, mod = await person(client, "BUYER", "BUSINESS_BUYER"), await person(client, "MARKETPLACE_MODERATOR")
    crop = await new_crop(await admin(client))
    t = await sample(buyer, crop, "500", unit="tonne")
    assert t["per_kg"] == "0.5"
    c = await sample(buyer, crop, "12", unit="crate")
    c = await mod.post(f"/price-samples/{c['id']}/approve", {"conversion_factor": "20"})
    assert c["per_kg"] == "0.6"
    a = await admin(client)
    own = await sample(a, crop, "0.5")
    await a.post(f"/price-samples/{own['id']}/approve", {}, 403)
    r = await sample(buyer, crop, "99")
    await mod.post(f"/price-samples/{r['id']}/approve", {"decision": "REJECT"}, (422, "REASON_REQUIRED"))


async def test_search_follows_a_changed_window_and_province(client):
    """Search sorts on copies kept on the listing (NFR-02); the copies must follow their source and never show in the API."""
    import uuid

    from sqlalchemy import update

    from app.core.database import AsyncSessionLocal
    from app.models.farming import Farm
    from app.models.market import Listing
    from app.models.search_copy import refresh

    t = await trade(client, expires_at="2027-02-20T00:00:00Z")
    b, jan, feb = t.buyer, {"harvest_to": "2027-01-31"}, {"harvest_from": "2027-02-01"}
    assert len(await search(b, crop_id=t.crop, **jan)) == 1 and await search(b, crop_id=t.crop, **feb) == []
    await t.revise(10000, "2027-02-10", "2027-02-20")
    found = await search(b, crop_id=t.crop, **feb)
    assert await search(b, crop_id=t.crop, **jan) == []
    if not found:  # a new window may take the listing off sale until the farmer publishes it again
        await t.farmer.post(f"/listings/{t.listing}/publish")
        found = await search(b, crop_id=t.crop, **feb)
    assert len(found) == 1 and not [k for k in found[0] if k.startswith("search_")]
    async with AsyncSessionLocal() as db:
        (await db.get(Farm, uuid.UUID(t.farm))).province = "Kampot"
        await db.commit()
    assert len(await search(b, crop_id=t.crop, province="Kampot")) == 1 and await search(b, crop_id=t.crop, province="Banteay Meanchey") == []
    async with AsyncSessionLocal() as db:  # an outdated copy never shows a wrong row, and the daily check repairs it
        await db.execute(update(Listing).where(Listing.id == uuid.UUID(t.listing)).values(search_province="Takeo").execution_options(synchronize_session=False))
        await db.commit()
        assert await search(b, crop_id=t.crop, province="Takeo") == []
        await db.execute(refresh())
        await db.commit()
    assert len(await search(b, crop_id=t.crop, province="Kampot")) == 1
