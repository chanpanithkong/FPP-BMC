"""Certification badges (SEC-13), clean-up of old records (SEC-23), request limits (SRS 18) and the recovery point (NFR-35)."""
from datetime import datetime, timedelta, timezone
import uuid

import pytest
from sqlalchemy import func, select

from app.api.v1 import system
from app.core import clock, limits
from app.core.config import get_settings
from app.core.database import AsyncSessionLocal
from app.models.auth import BackgroundJobRun, LoginHistory, Notification, RefreshToken
from app.services import jobs
from tests.deal import as_user
from tests.kit import admin, inbox, person, trade
from tests.test_srs_fulfilment import ready

pytestmark = pytest.mark.asyncio


# ---------------------------------------------------------------- SEC-13
async def test_badge_needs_reviewed_evidence_and_shows_its_end(client):
    t = await trade(client)
    lot = await t.lot(500)
    up = await client.post("/api/v1/evidence", files={"file": ("cert.pdf", b"%PDF-1.4 cert", "application/pdf")}, headers={"Authorization": f"Bearer {t.farmer.token}"})
    ref = up.json()["data"]["ref"]
    body = {"farm_id": t.farm, "crop_id": t.crop, "scheme": "CamGAP", "certificate_no": f"GAP-{uuid.uuid4().hex[:6]}", "issuer": "GDA", "valid_from": "2026-06-01", "valid_until": str(clock.today() + timedelta(days=10)), "evidence_ref": ref}
    await t.buyer.post("/certifications", body, 403)
    await t.farmer.post("/certifications", {**body, "valid_until": "2026-07-01"}, (422, "INVALID_WINDOW"))
    await t.farmer.post("/certifications", {**body, "evidence_ref": "trust me"}, 422)
    c = await t.farmer.post("/certifications", body)
    await t.farmer.post("/certifications", body, (409, "DUPLICATE_CERTIFICATE"))

    async def badges():
        listed = (await t.farmer.get(f"/lots/{lot['id']}"))["badges"]
        assert (await t.farmer.post(f"/lot-links/{lot['id']}/trace"))["badges"] == listed
        return listed

    assert await badges() == []  # sent, not reviewed
    path = f"/certifications/{c['id']}"
    await t.farmer.post(f"{path}/decide", {"decision": "APPROVE"}, 403)
    await t.buyer.get(path, (404, "RESOURCE_UNAVAILABLE"))
    moderator = await person(client, "MARKETPLACE_MODERATOR")
    assert (await moderator.get(path))["evidence_ref"] == ref
    await moderator.post(f"{path}/decide", {"decision": "REJECT"}, (422, "REASON_REQUIRED"))
    await moderator.post(f"{path}/decide", {"decision": "APPROVE"})
    assert await badges() == [{"scheme": "CamGAP", "issuer": "GDA", "certificate_no": body["certificate_no"], "valid_until": body["valid_until"]}]
    assert await inbox(t.farmer, body["certificate_no"])
    # A certificate of another crop says nothing about this lot, and neither does one that began after picking.
    late = await t.farmer.post("/certifications", {**body, "scheme": "Organic", "valid_from": str(clock.today() + timedelta(days=1))})
    await moderator.post(f"/certifications/{late['id']}/decide", {"decision": "APPROVE"})
    assert [b["scheme"] for b in await badges()] == ["CamGAP"]

    now = clock.now()
    clock.freeze(now + timedelta(days=11))
    assert await badges() == []  # before the nightly job writes it down
    async with AsyncSessionLocal() as db:
        assert "expired" in await jobs.expire_certifications(db)
        await db.commit()
    assert (await t.farmer.get(path))["status"] == "EXPIRED"
    clock.freeze(now)
    third = await t.farmer.post("/certifications", body)
    await moderator.post(f"/certifications/{third['id']}/decide", {"decision": "APPROVE"})
    assert len(await badges()) == 1
    await moderator.post(f"/certifications/{third['id']}/revoke", {"reason": "Audit failed"})
    assert await badges() == []


# ---------------------------------------------------------------- SEC-23
async def _old_rows(user_id: str) -> tuple[uuid.UUID, ...]:
    past, who = clock.now() - timedelta(days=400), uuid.UUID(user_id)
    async with AsyncSessionLocal() as db:
        rows = (
            LoginHistory(user_id=who, username_attempted="x", success=True, created_at=past),
            RefreshToken(user_id=who, jti=uuid.uuid4().hex, family_id=uuid.uuid4().hex, expires_at=past),
            Notification(user_id=who, title="old", is_read=True, created_at=past),
            Notification(user_id=who, title="old, not read", created_at=past),
        )
        db.add_all(rows)
        await db.commit()
        return tuple(r.id for r in rows)


async def _left(ids) -> list[bool]:
    async with AsyncSessionLocal() as db:
        return [bool((await db.execute(select(func.count(m.id)).where(m.id == i))).scalar()) for m, i in zip((LoginHistory, RefreshToken, Notification, Notification), ids)]


async def _night() -> str:
    async with AsyncSessionLocal() as db:
        await db.execute(BackgroundJobRun.__table__.delete().where(BackgroundJobRun.job_name == "clean_up"))
        await db.commit()
        out = await jobs.clean_up(db)
        await db.commit()
        return out


async def test_clean_up_never_touches_an_open_dispute(client):
    t, lot = await ready(client)
    d = await t.decide(await t.inspect(lot), 1700, pending=100)
    x = await t.buyer.post("/disputes/open", {"decision_id": d["id"], "statement": "Too small"})
    outsider = await person(client, "FARMER", "HOUSEHOLD_FARMER")
    mine, theirs, staff = await _old_rows(outsider.user_id), await _old_rows(t.buyer.user_id), await _old_rows(x["owner_id"])
    async with AsyncSessionLocal() as db:  # somebody outside the case was told about it
        note = Notification(user_id=uuid.UUID(outsider.user_id), title="about the case", href=f"/qlt/disputes?open={x['id']}", is_read=True, created_at=clock.now() - timedelta(days=400))
        db.add(note)
        await db.commit()
        note_id = note.id
    boss = await admin(client)

    assert await _night() == "" and await _left(mine) == [True] * 4  # off until somebody decides
    await boss.call("PUT", "/settings/retention", {"sign_ins": 5, "reason": "too short"}, 422)
    await outsider.call("PUT", "/settings/retention", {"sign_ins": 365, "reason": "not allowed"}, 403)
    periods = {"sign_ins": 365, "sessions": 365, "notifications": 365}
    seen = {r["kind"]: r for r in await boss.post("/settings/retention/preview", periods)}
    assert all(seen[k]["due"] >= 1 and seen[k]["kept_for_cases"] >= 2 for k in seen)
    assert await _night() == ""  # a preview saves nothing
    await boss.call("PUT", "/settings/retention", {**periods, "reason": "Approved by the adviser"})
    await boss.patch("/settings", {"extra": {"retention_days": {"sign_ins": 1}}})
    assert (await boss.get("/settings/retention"))[0]["days"] == 365  # the general form cannot change it

    assert "Deleted" in await _night()
    assert await _left(mine) == [False, False, False, True]
    assert await _left(theirs) == [True] * 4 and await _left(staff) == [True] * 4
    async with AsyncSessionLocal() as db:
        assert await db.get(Notification, note_id) is not None

    owner = await as_user(client, x["owner_id"])
    await owner.post(f"/disputes/{x['id']}/resolve", {"accepted": "0", "remedy": "RETURN", "resolution": "Too small", "resolution_ref": "Return note 7"})
    await _night()
    assert await _left(theirs) == [False, False, False, True]
    await boss.call("PUT", "/settings/retention", {"reason": "Keep everything again"})


# ---------------------------------------------------------------- limits
class FakeRedis:
    def __init__(self):
        self.n, self.down = {}, False

    async def eval(self, _lua, _keys, key, window):
        if self.down:
            raise ConnectionError("gone")
        self.n[key] = self.n.get(key, 0) + 1
        return [self.n[key], window]


async def test_limits_are_shared_and_survive_a_lost_redis(client, monkeypatch):
    r = FakeRedis()
    monkeypatch.setattr(limits, "_client", r)
    monkeypatch.setattr(limits, "_away_until", 0.0)
    monkeypatch.setattr(limits, "_local", {})
    monkeypatch.setattr(get_settings(), "REDIS_URL", "redis://test")
    monkeypatch.setattr(get_settings(), "USER_REQUESTS_PER_MINUTE", 3)
    a, b = await person(client, "BUYER", "BUSINESS_BUYER"), await person(client, "BUYER", "BUSINESS_BUYER")
    for _ in range(3):
        await a.get("/crops")
    refused = await a.raw("GET", "/crops")
    assert refused.status_code == 429 and refused.json()["error"]["code"] == "RATE_LIMITED" and int(refused.headers["Retry-After"]) == 60
    await b.get("/crops")  # another person is not affected
    r.down = True
    for _ in range(3):
        await a.get("/crops")
    await a.get("/crops", 429)  # counted in the process instead

    monkeypatch.setattr(get_settings(), "LOGINS_PER_MINUTE", 2)
    limits._local.clear()
    codes = [(await client.post("/api/v1/auth/login", json={"username": "nobody", "password": "wrong"})).status_code for _ in range(3)]
    assert codes == [401, 401, 429]


# ---------------------------------------------------------------- NFR-35
async def test_health_reports_the_recovery_point(tmp_path):
    (tmp_path / "kampufarm_1.db.enc").write_bytes(b"x")
    assert system._check_pg_backup(str(tmp_path))["status"] == "DEGRADED"
    for age, status in ((60, "HEALTHY"), (600, "DEGRADED")):
        at = datetime.now(timezone.utc) - timedelta(seconds=age)
        (tmp_path / "recovery_point").write_text(at.strftime("%Y-%m-%dT%H:%M:%SZ\n"))
        got = system._check_pg_backup(str(tmp_path))
        assert got["status"] == status and got["recovery_point"]
