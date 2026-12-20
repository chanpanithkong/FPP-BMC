"""Fluent API client and market fixtures for the acceptance tests. Everything goes through HTTP."""
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Optional
import uuid

from httpx import AsyncClient
from sqlalchemy import select

from app.core import clock
from app.core.database import AsyncSessionLocal
from app.core.security import create_access_token, hash_password
from app.models.access import Membership, Organization
from app.models.auth import Role, User
from tests.conftest import T0

WINDOW = ("2027-01-15", "2027-01-20")
_HASH = hash_password("Test@2026!")


class Api:
    def __init__(self, client: AsyncClient, token: Optional[str], org: Optional[str] = None, user_id: str = ""):
        self.c, self.token, self.org, self.user_id = client, token, org, user_id

    def _headers(self, key: Optional[str]) -> dict[str, str]:
        h = {"Idempotency-Key": key or uuid.uuid4().hex}
        if self.token:
            h["Authorization"] = f"Bearer {self.token}"
        if self.org:
            h["X-Org-Id"] = self.org
        return h

    async def raw(self, method: str, path: str, json: Any = None, key: Optional[str] = None, **kw: Any):
        return await self.c.request(method, f"/api/v1{path}", json=json, headers=self._headers(key), **kw)

    async def call(self, method: str, path: str, json: Any = None, expect: int | tuple[int, str] = 200, key: Optional[str] = None, **kw: Any) -> Any:
        r = await self.raw(method, path, json, key, **kw)
        status, code = expect if isinstance(expect, tuple) else (expect, None)
        assert r.status_code == status or (status == 200 and r.status_code == 201), f"{method} {path} -> {r.status_code}: {r.text[:600]}"
        body = r.json()
        if code:
            assert body["error"]["code"] == code, body
        return body["data"] if body.get("success") else body["error"]

    async def get(self, path: str, expect: int | tuple[int, str] = 200, **params: Any) -> Any:
        return await self.call("GET", path, expect=expect, params=params)

    async def post(self, path: str, json: Any = None, expect: int | tuple[int, str] = 200, key: Optional[str] = None) -> Any:
        return await self.call("POST", path, json or {}, expect, key)

    async def patch(self, path: str, json: Any, expect: int | tuple[int, str] = 200) -> Any:
        return await self.call("PATCH", path, json, expect)


async def person(client: AsyncClient, role: str, kind: Optional[str] = None, *, verified: bool = True, org: Optional[str] = None) -> Api:
    """A user with the role; with `kind` also an active, verified organization; with `org` a membership there."""
    tag = uuid.uuid4().hex[:8]
    async with AsyncSessionLocal() as db:
        r = (await db.execute(select(Role).where(Role.code == role))).scalar_one()
        u = User(username=f"t{tag}", email=f"t{tag}@example.com", password_hash=_HASH, full_name_en=f"Person {tag}", phone="-", role_id=r.id, verified_at=T0 if verified else None)
        db.add(u)
        await db.flush()
        oid = uuid.UUID(org) if org else None
        if kind:
            o = Organization(kind=kind, name_en=f"Org {tag}", name_km=f"អង្គភាព {tag}", region="Phnom Penh", active=True, verified_at=T0)
            db.add(o)
            await db.flush()
            oid = o.id
        if oid:
            db.add(Membership(user_id=u.id, organization_id=oid, role_code=role, starts_at=T0 - timedelta(days=1)))
        await db.commit()
        token = create_access_token(str(u.id), role, {})
        return Api(client, token, str(oid) if oid else None, str(u.id))


async def admin(client: AsyncClient) -> Api:
    async with AsyncSessionLocal() as db:
        u = (await db.execute(select(User).where(User.username == "admin"))).scalar_one()
        return Api(client, create_access_token(str(u.id), "SUPER_ADMIN", {}), None, str(u.id))


async def new_crop(a: Api, name: str = "Mango", grades: Optional[dict[str, str]] = None) -> str:
    c = await a.post("/crops", {"name_en": name, "name_km": "ស្វាយ", "variety": f"V{uuid.uuid4().hex[:8]}", "grade_scheme": grades or {"A": "Export", "B": "Domestic"}})
    await a.post(f"/crops/{c['id']}/publish")
    return c["id"]


async def new_farm(a: Api, province: str = "Banteay Meanchey", publish: bool = True) -> str:
    f = await a.post("/farms/register", {"display_name": f"Farm {uuid.uuid4().hex[:8]}", "province": province, "district": "Phnom Srok", "commune": "Srah Chik"})
    if publish:
        await a.post(f"/farms/{f['id']}/publish")
    return f["id"]


class Trade:
    """One farm, crop, season, published forecast and (by default) one published listing: the Appendix I fixture."""

    farmer: Api
    buyer: Api
    crop: str
    farm: str
    plot: str
    season: str
    forecast: str
    pool: str
    listing: str

    async def claims(self) -> dict[str, Decimal]:
        p = await self.farmer.get(f"/supply-pools/{self.pool}")
        return {k: Decimal(p[k]) for k in ("cap", "held", "committed", "available", "at_risk")}

    async def hold(self, qty: Any, buyer: Optional[Api] = None, listing: Optional[str] = None, expect: Any = 200, key: Optional[str] = None) -> Any:
        return await (buyer or self.buyer).post("/reservations", {"listing_id": listing or self.listing, "quantity": str(qty)}, expect, key)

    async def order(self, qty: Any, buyer: Optional[Api] = None, confirm: bool = True, listing: Optional[str] = None) -> dict[str, Any]:
        b = buyer or self.buyer
        h = await self.hold(qty, b, listing)
        o = await b.post("/orders", {"reservation_id": h["id"]})
        return await self.farmer.post(f"/orders/{o['id']}/confirm") if confirm else o

    async def new_listing(self, a: Optional[Api] = None, publish: bool = True, expect: Any = 200, **kw: Any) -> dict[str, Any]:
        body = {"pool_id": self.pool, "headline": "Mango lot", "mode": "FORWARD", "minimum": "500", "step": "50", "rate": "0.50", "currency": "USD", "grade": "A",
                "expires_at": "2027-01-20T10:00:00Z", "terms": {"fulfillment": ["PICKUP"]}, **kw}
        a = a or self.farmer
        r = await a.post("/listings", body, expect if not publish else 200)
        return await a.post(f"/listings/{r['id']}/publish", {}, expect) if publish else r

    async def revise(self, estimate: Any, start: str = WINDOW[0], end: str = WINDOW[1], reserve: str = "0.10", expect: Any = 200) -> dict[str, Any]:
        f = await self.farmer.post(f"/forecasts/{self.forecast}/revise", {"start_on": start, "end_on": end, "estimate": str(estimate), "reserve_rate": reserve}, expect)
        if "id" in f:
            self.forecast = f["id"]
        return f

    async def lot(self, gross: Any, tare: Any = 0, grade: str = "A", release: bool = True) -> dict[str, Any]:
        x = await self.farmer.post("/lots/register", {"season_id": self.season, "harvest_on": str(clock.today()), "grade": grade, "gross": str(gross), "tare": str(tare), "location": "Shed 1"})
        return await self.farmer.post(f"/lots/{x['id']}/release") if release else x


async def trade(client: AsyncClient, estimate: Any = 10000, reserve: str = "0.10", window: tuple[str, str] = WINDOW, listing: bool = True, buyer_kind: str = "BUSINESS_BUYER", **listing_kw: Any) -> Trade:
    t = Trade()
    t.farmer = await person(client, "FARMER", "HOUSEHOLD_FARMER")
    t.buyer = await person(client, "BUYER", buyer_kind)
    t.crop = await new_crop(await admin(client))
    t.farm = await new_farm(t.farmer)
    t.plot = (await t.farmer.post("/plots/register", {"farm_id": t.farm, "plot_code": "P01", "area_ha": "2"}))["id"]
    t.season = (await t.farmer.post("/seasons/open", {"plot_id": t.plot, "crop_id": t.crop, "planted_on": "2026-08-01", "area_ha": "2"}))["id"]
    f = await t.farmer.post("/forecasts", {"season_id": t.season, "start_on": window[0], "end_on": window[1], "estimate": str(estimate), "reserve_rate": reserve})
    t.forecast = (await t.farmer.post(f"/forecasts/{f['id']}/publish"))["id"]
    t.pool = (await t.farmer.get("/supply-pools", season_id=t.season))[0]["id"]
    if listing:
        t.listing = (await t.new_listing(**listing_kw))["id"]
    return t


async def deliver_alerts() -> None:
    from app.services.jobs import run_jobs

    done = await run_jobs()
    assert "FAILED" not in done.values(), done


async def inbox(a: Api, word: str = "") -> list[dict[str, Any]]:
    await deliver_alerts()
    return [n for n in (await a.get("/notifications", limit=100))["items"] if word.lower() in (n["title"] + n["message"]).lower()]


def at(iso: str) -> datetime:
    """Move the server clock."""
    t = datetime.fromisoformat(iso).astimezone(timezone.utc)
    clock.freeze(t)
    return t


def later(**delta: int) -> datetime:
    t = clock.now() + timedelta(**delta)
    clock.freeze(t)
    return t


def day(n: int = 0) -> str:
    return str(date(2026, 12, 19) + timedelta(days=n))
