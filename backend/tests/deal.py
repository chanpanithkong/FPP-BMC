"""After the order: contract, delivery, grading and money. Each step goes through the API as the person who does it in real life."""
from datetime import timedelta
from typing import Any, Optional
import uuid

from httpx import AsyncClient
from sqlalchemy import select

from app.core import clock
from app.core.database import AsyncSessionLocal
from app.core.security import create_access_token
from app.models.auth import Role, User
from tests.kit import Api, Trade, person, trade


class Deal(Trade):
    """The Appendix I trade with its staff."""

    finance: Api
    finance2: Api
    dispatcher: Api
    driver: Api
    inspector: Api
    moderator: Api
    oid: str
    agreement: dict[str, Any]

    async def sign(self, qty: Any = 2000, deposit: bool = True) -> dict[str, Any]:
        """A signed 2,000 kg agreement; with the deposit paid it is active."""
        self.oid = (await self.order(qty, confirm=False))["id"]
        g = await self.farmer.post("/agreements", {"order_id": self.oid})
        g = await self.farmer.post(f"/agreements/{g['id']}/submit")
        for p in (self.farmer, self.buyer):
            await p.post("/acceptances/record", {"agreement_id": g["id"], "digest": g["digest"]})
        if deposit:
            await self.pay("DEPOSIT")
        self.agreement = await self.buyer.get(f"/agreements/{g['id']}")
        return self.agreement

    async def claim(self, purpose: str, ref: Optional[str] = None, amount: Any = None, **kw: Any) -> dict[str, Any]:
        """Payment request plus the buyer's unconfirmed transfer claim."""
        i = await self.buyer.post("/intents/generate", {"order_id": self.oid, "purpose": purpose})
        return await self.buyer.post("/payments/record", {"intent_id": i["id"], "method": "TRANSFER", "amount": str(amount or i["amount"]), "transfer_ref": ref or f"TRF{uuid.uuid4().hex[:10]}", **kw})

    async def pay(self, purpose: str) -> dict[str, Any]:
        p = await self.claim(purpose)
        return await self.finance.post(f"/payments/{p['id']}/verify", {"statement_ref": "Statement 19 Dec line 4"})

    async def amend(self, qty: Any) -> None:
        m = await self.farmer.post("/amendments", {"agreement_id": self.agreement["id"], "new_terms": {"quantity": str(qty)}, "reason": "Smaller harvest"})
        await self.farmer.post(f"/amendments/{m['id']}/submit")
        await self.buyer.post(f"/amendments/{m['id']}/approve")

    async def allocate(self, gross: Any = 1850, tare: Any = 50) -> dict[str, Any]:
        lot = await self.lot(gross, tare)
        rows = [x for x in await self.farmer.get("/allocations", order_id=self.oid) if x["state"] == "UNASSIGNED"]
        await self.farmer.post(f"/allocations/{rows[0]['id']}/assign", {"lot_id": lot["id"]})
        return lot

    async def plan(self, lot: Optional[dict[str, Any]] = None, qty: Any = None, fee: Any = 30, **kw: Any) -> dict[str, Any]:
        now = clock.now()
        s = await self.dispatcher.post("/shipments", {"order_id": self.oid, "mode": "CARRIER", "fee": str(fee), "carrier_id": self.driver.user_id,
                                                      "collect_from": (now - timedelta(hours=1)).isoformat(), "collect_to": (now + timedelta(hours=5)).isoformat(), **kw})
        if lot:
            await self.dispatcher.post("/cargo/scan", {"shipment_id": s["id"], "lot": lot["qr_ref"], **({"quantity": str(qty)} if qty else {})})
        if float(fee):
            await self.buyer.post(f"/shipments/{s['id']}/plan", {"approve_fee": True})
        return s

    async def arrive(self, s: dict[str, Any]) -> dict[str, Any]:
        p = await self.driver.post("/proofs/record", {"shipment_id": s["id"], "result": "DELIVERED", "recipient_ref": "Store keeper", "proof_ref": "photo:arrival"})
        return await self.buyer.post(f"/proofs/{p['id']}/verify")

    async def deliver(self, lot: dict[str, Any], **kw: Any) -> dict[str, Any]:
        s = await self.plan(lot, **kw)
        await self.driver.post(f"/shipments/{s['id']}/dispatch")
        await self.arrive(s)
        return s

    async def inspect(self, lot: dict[str, Any], submit: bool = True) -> dict[str, Any]:
        i = await self.inspector.post("/inspections/open", {"order_id": self.oid, "lot_id": lot["id"]})
        if submit:
            for c in i["criteria"]:
                await self.inspector.post("/findings/record", {"inspection_id": i["id"], "criterion": c["name"], "observed": "As agreed", "outcome": "PASS"})
            i = await self.inspector.post(f"/inspections/{i['id']}/submit")
        return i

    async def decide(self, i: dict[str, Any], accepted: Any, rejected: Any = 0, pending: Any = 0, finalize: bool = True) -> dict[str, Any]:
        body = {"inspection_id": i["id"], "accepted": str(accepted), "rejected": str(rejected), "pending": str(pending), "reason": "Checked at arrival"}
        if float(rejected):
            body.update(disposition="RETURN", disposition_ref="Return note 1")
        d = await self.inspector.post("/decisions", body)
        d = await self.inspector.post(f"/decisions/{d['id']}/submit")
        return await self.buyer.post(f"/decisions/{d['id']}/finalize") if finalize else d

    async def resolve(self, d: dict[str, Any], accepted: Any = 0) -> dict[str, Any]:
        x = await self.buyer.post("/disputes/open", {"decision_id": d["id"], "statement": "The grade is disputed"})
        owner = await as_user(self.buyer.c, x["owner_id"])
        return await owner.post(f"/disputes/{x['id']}/resolve", {"accepted": str(accepted), "remedy": "RETURN", "resolution": "Checked the photos", "resolution_ref": "Case file 1"})

    async def bill(self, **kw: Any) -> dict[str, Any]:
        v = await self.finance.post("/invoices", {"order_id": self.oid, **kw})
        return await self.finance.post(f"/invoices/{v['id']}/issue")

    async def settled(self) -> dict[str, Any]:
        """The whole reference trade: 2,000 ordered, 1,800 delivered, 1,700 accepted, USD 680 paid."""
        await self.sign()
        await self.amend(1800)
        lot = await self.allocate()
        await self.deliver(lot)
        d = await self.decide(await self.inspect(lot), 1700, pending=100)
        await self.resolve(d)
        v = await self.bill()
        await self.pay("BALANCE")
        return await self.buyer.get(f"/invoices/{v['id']}")

    async def completed(self) -> None:
        await self.settled()
        await self.farmer.post(f"/orders/{self.oid}/complete")


async def as_user(client: AsyncClient, user_id: str) -> Api:
    async with AsyncSessionLocal() as db:
        code = (await db.execute(select(Role.code).join(User, User.role_id == Role.id).where(User.id == uuid.UUID(user_id)))).scalar_one()
    return Api(client, create_access_token(user_id, code, {}), None, user_id)


async def deal(client: AsyncClient, **kw: Any) -> Deal:
    d = Deal()
    d.__dict__.update((await trade(client, **kw)).__dict__)
    for name, role in (("finance", "FINANCE_OFFICER"), ("finance2", "FINANCE_OFFICER"), ("dispatcher", "DISPATCHER"), ("driver", "DELIVERY_DRIVER"), ("inspector", "QUALITY_INSPECTOR"), ("moderator", "MARKETPLACE_MODERATOR")):
        setattr(d, name, await person(client, role))
    return d
