"""Security requirements that cross modules: shared evidence (SEC-02), code lifetime (SEC-06), two-step sign-in (SEC-08)."""
import time

import pytest

from app.core.config import get_settings
from app.core.security import generate_totp_code
from tests.kit import Api, person
from tests.test_srs_settlement import deal

pytestmark = pytest.mark.asyncio
PDF = b"%PDF-1.4 receipt"


async def upload(a: Api) -> str:
    r = await a.c.post("/api/v1/evidence", headers={"Authorization": f"Bearer {a.token}"}, files={"file": ("receipt.pdf", PDF, "application/pdf")})
    assert r.status_code == 201, r.text
    return r.json()["data"]["ref"]


async def test_trade_evidence_is_shared_with_the_trade_only(client):
    t = await deal(client)
    await t.sign(deposit=False)
    ref = await upload(t.buyer)
    file = f"/evidence/{ref.split(':')[1]}"
    assert (await t.finance.raw("GET", file)).status_code == 404  # not yet part of a trade
    i = await t.buyer.post("/intents/generate", {"order_id": t.oid, "purpose": "DEPOSIT"})
    await t.buyer.post("/payments/record", {"intent_id": i["id"], "method": "TRANSFER", "amount": "200", "transfer_ref": "EV-1", "evidence_ref": ref})
    for reader in (t.buyer, t.farmer, t.finance):
        assert (await reader.raw("GET", file)).content == PDF
    for other in (await person(client, "BUYER"), await person(client, "FARMER"), await person(client, "DELIVERY_DRIVER")):
        assert (await other.raw("GET", file)).status_code == 404


async def test_complaint_evidence_stays_private(client):
    t = await deal(client)
    await t.sign(deposit=False)
    ref = await upload(t.buyer)
    await t.buyer.post("/complaints/open", {"category": "MISLEADING_PRICE", "description": "The price differs from the offer", "order_id": t.oid, "evidence_ref": ref})
    file = f"/evidence/{ref.split(':')[1]}"
    assert (await t.farmer.raw("GET", file)).status_code == 404
    assert (await (await person(client, "MARKETPLACE_MODERATOR")).raw("GET", file)).status_code == 200


async def test_sec06_codes_end_after_180_seconds():
    assert get_settings().OTP_TTL_SECONDS == 180


async def test_sec08_staff_need_an_authenticator(client, monkeypatch):
    finance, buyer = await person(client, "FINANCE_OFFICER"), await person(client, "BUYER")
    monkeypatch.setattr(get_settings(), "REQUIRE_STAFF_MFA", True)
    await finance.get("/payments", (403, "MFA_SETUP_REQUIRED"))
    await buyer.get("/payments")
    secret = (await finance.post("/auth/mfa/setup"))["secret"]
    await finance.post("/auth/mfa/enable", {"code": "000000"}, 401)
    await finance.post("/auth/mfa/enable", {"code": generate_totp_code(secret, int(time.time()))})
    await finance.get("/payments")
    await finance.post("/auth/mfa/setup", None, (409, "MFA_ALREADY_ENABLED"))  # a stolen session cannot replace the key


async def test_sign_in_page_lists_demo_accounts_only_where_they_exist(client, monkeypatch):
    anyone = Api(client, None)
    assert (await anyone.get("/auth/sign-in-options"))["demo_accounts"] is True
    monkeypatch.setattr(get_settings(), "SEED_DEMO_DATA", False)
    assert (await anyone.get("/auth/sign-in-options"))["demo_accounts"] is False
