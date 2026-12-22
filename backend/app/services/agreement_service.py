"""Agreement terms, digests, signatures and revisions (SRS 6.6, BR-AGR-01 to 03)."""
from datetime import datetime
from decimal import Decimal
from typing import Any, Optional
import hashlib
import json
import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import clock
from app.core.act import Act, invalid
from app.core.exceptions import conflict
from app.models.access import Organization
from app.models.contract import AGREEMENT_TRANSITIONS, LIVE_AGREEMENT_STATES, Acceptance, Agreement, Amendment, Schedule
from app.models.harvest import Shortfall, SupplyPool
from app.models.kf_base import ZERO
from app.models.market import Listing
from app.models.trade import Order, OrderLine
from app.services import alerts, capacity, order_service
from app.services.capacity import line_total
from app.services.common import assert_transition
from app.services.resource import jsonable, next_doc_no


def digest_of(terms: dict[str, Any]) -> str:
    """SEC-11: the same terms always give the same SHA-256, independent of key order."""
    return hashlib.sha256(json.dumps(terms, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


async def current_lines(db: AsyncSession, order_id: uuid.UUID) -> list[OrderLine]:
    await db.flush()
    return list((await db.execute(select(OrderLine).where(OrderLine.order_id == order_id, OrderLine.state == "CURRENT").order_by(OrderLine.reservation_id))).scalars().all())


async def live_agreement(db: AsyncSession, order_id: uuid.UUID, *states: str) -> Optional[Agreement]:
    await db.flush()
    return (await db.execute(select(Agreement).where(Agreement.order_id == order_id, Agreement.status.in_(states or LIVE_AGREEMENT_STATES)))).scalars().first()


def quantity_of(terms: dict[str, Any], grade: Optional[str] = None) -> Decimal:
    return sum((Decimal(x["quantity"]) for x in terms["lines"] if grade is None or x["grade"] == grade), ZERO)


async def build_terms(db: AsyncSession, order: Order, clauses: dict[str, Any], deposit_rate: Decimal) -> tuple[dict[str, Any], Decimal, Decimal]:
    """FR-070: the order's frozen specification plus the negotiated clauses. Returns (terms, value, deposit)."""
    lines = await current_lines(db, order.id)
    names = {o.id: o for o in (await db.execute(select(Organization).where(Organization.id.in_([order.buyer_id, order.seller_id])))).scalars().all()}
    out = []
    for ln in lines:
        s = ln.snapshot
        out.append({"line": str(ln.reservation_id), "crop_en": s["crop"]["name_en"], "crop_km": s["crop"]["name_km"], "variety": s["crop"]["variety"], "grade": ln.grade, "grade_spec": s.get("grade_label"),
                    "unit": ln.unit, "quantity": jsonable(ln.qty), "unit_price": jsonable(ln.unit_price), "amount": jsonable(line_total(ln.qty, ln.unit_price, order.currency)),
                    "deliver_from": s.get("deliver_from"), "deliver_to": s.get("deliver_to"), "farm": s.get("farm"), "season": s.get("season")})
    value = sum((Decimal(x["amount"]) for x in out), ZERO)
    deposit = line_total(value, deposit_rate, order.currency)
    terms = {
        "order": order.doc_no, "seller": {"id": str(order.seller_id), "name_en": names[order.seller_id].name_en, "name_km": names[order.seller_id].name_km},
        "buyer": {"id": str(order.buyer_id), "name_en": names[order.buyer_id].name_en, "name_km": names[order.buyer_id].name_km},
        "lines": out, "currency": order.currency, "expected_value": jsonable(value), "deposit_rate": jsonable(deposit_rate.normalize() if deposit_rate else ZERO), "deposit": jsonable(deposit),
        **clauses,
    }
    return terms, value, deposit


CLAUSES = ("tolerance_pct", "location", "criteria", "inspection_method", "shortfall_remedy", "cancellation", "notes", "exchange_rate")


def clauses_of(terms: dict[str, Any]) -> dict[str, Any]:
    return {k: terms[k] for k in CLAUSES if k in terms}


async def refresh(db: AsyncSession, g: Agreement, order: Order, clauses: dict[str, Any]) -> None:
    g.terms, g.expected_value, g.deposit_amount = await build_terms(db, order, clauses, g.deposit_rate)
    g.digest = digest_of(g.terms)


async def signatures(db: AsyncSession, g: Agreement) -> set[uuid.UUID]:
    """Parties with a live acceptance of exactly the current digest (FR-071)."""
    await db.flush()
    rows = await db.execute(select(Acceptance.party_id).where(Acceptance.agreement_id == g.id, Acceptance.digest == g.digest, Acceptance.withdrawn_at.is_(None)).distinct())
    return set(rows.scalars().all())


async def check_seller_authority(a: Act, order: Order) -> None:
    """FR-128: a cooperative's mandate is checked again on every binding command."""
    if a.org_id == order.seller_id:
        for ln in await current_lines(a.db, order.id):
            await capacity.check_mandate(a.db, await a.find(Listing, ln.listing_id))


async def notify(a: Act, g: Agreement, order: Order, title: str, message: str = "", *orgs: uuid.UUID) -> None:
    await alerts.queue(a.db, await alerts.members(a.db, *(orgs or (order.buyer_id, order.seller_id))), kind="AGREEMENT", title=f"{g.doc_no}: {title}", message=message, href=f"/agr/agreements?open={g.id}", entity=g)


async def accept(a: Act, g: Agreement, order: Order, digest: str, *, method: str, language: str, evidence_ref: Optional[str] = None, signature_ref: Optional[str] = None) -> Acceptance:
    """FR-071 / FR-072. The caller holds the agreement lock."""
    from datetime import timedelta

    from app.core.config import get_settings

    party = a.party(order.buyer_id, order.seller_id)
    a.trader()
    if g.status != "SUBMITTED":
        raise conflict("INVALID_STATE", f"The agreement is {g.status.lower()}", "កិច្ចសន្យានេះមិនអាចទទួលយកបានទេ", {"current": g.status})
    if digest != g.digest:
        raise conflict("DIGEST_MISMATCH", "The terms changed. Read the current revision before you accept.", "លក្ខខណ្ឌបានផ្លាស់ប្តូរ។ សូមអានកំណែបច្ចុប្បន្នមុនពេលទទួលយក។", {"revision": g.revision, "digest": g.digest})
    ends = (g.terms.get("exchange_rate") or {}).get("expires_at")
    if ends and datetime.fromisoformat(ends.replace("Z", "+00:00")) <= clock.now():  # LOC-06
        raise conflict("QUOTE_EXPIRED", "The exchange rate in these terms has expired. Save the agreement again with a new rate, then both parties accept it.", "អត្រាប្តូរប្រាក់ក្នុងកិច្ចសន្យានេះបានផុតកំណត់។ សូមរក្សាទុកកិច្ចសន្យាម្តងទៀតជាមួយអត្រាថ្មី រួចភាគីទាំងពីរទទួលយក។", {"expired_at": ends})
    await check_seller_authority(a, order)
    mine = (await a.db.execute(select(Acceptance).where(Acceptance.agreement_id == g.id, Acceptance.digest == digest, Acceptance.actor_id == a.cu.id, Acceptance.party_id == party, Acceptance.withdrawn_at.is_(None)))).scalar_one_or_none()
    if mine is not None:
        return mine
    x = Acceptance(agreement_id=g.id, actor_id=a.cu.id, party_id=party, revision=g.revision, digest=digest, method=method, language=language, accepted_at=clock.now(),
                   evidence_ref=evidence_ref or f"session:{a.operation_key}", signature_ref=signature_ref, created_by=a.cu.id)
    a.db.add(x)
    await a.audit("ACCEPT", x, digest=digest, revision=g.revision, method=method)
    if {order.buyer_id, order.seller_id} <= await signatures(a.db, g):
        assert_transition(AGREEMENT_TRANSITIONS, g.status, "SIGNED", "Agreement")
        g.status, g.expires_at = "SIGNED", clock.now() + timedelta(hours=get_settings().DEPOSIT_DUE_HOURS)
        await a.audit("SIGN", g, digest=g.digest)
        await notify(a, g, order, "signed by both parties", f"Deposit due: {jsonable(g.deposit_amount)} {g.currency}" if g.deposit_amount else "")
        await activate_if_ready(a, g, order)
    else:
        other = order.seller_id if party == order.buyer_id else order.buyer_id
        await notify(a, g, order, "accepted by the other party", "Review the terms and accept them to sign.", other)
    return x


def deposit_missing(g: Agreement, order: Order) -> Decimal:
    return max(ZERO, g.deposit_amount - order.advance_received)


async def activate(a: Act, g: Agreement, order: Order) -> None:
    """SIGNED -> ACTIVE. Recomputes the digest (SEC-11) and turns the order into a confirmed commitment."""
    assert_transition(AGREEMENT_TRANSITIONS, g.status, "ACTIVE", "Agreement")
    if not {order.buyer_id, order.seller_id} <= await signatures(a.db, g):
        raise conflict("SIGNATURE_MISSING", "Both parties must accept the same version first", "ភាគីទាំងពីរត្រូវទទួលយកកំណែដូចគ្នាជាមុន")
    if digest_of(g.terms) != g.digest:
        raise conflict("DIGEST_MISMATCH", "The stored terms do not match the signed digest", "លក្ខខណ្ឌមិនត្រូវនឹងអ្វីដែលបានចុះហត្ថលេខា")
    missing = deposit_missing(g, order)
    if missing > 0:
        raise conflict("DEPOSIT_REQUIRED", f"A deposit of {jsonable(missing)} {g.currency} is still due", f"ប្រាក់កក់ {jsonable(missing)} {g.currency} នៅមិនទាន់បានទទួល", {"due": jsonable(missing)})
    g.status, g.effective_at, g.expires_at = "ACTIVE", clock.now(), None
    order.agreement_ref = g.doc_no
    await a.db.flush()
    if order.status == "PLACED":
        await order_service.confirm_order(a, order)
    await a.audit("ACTIVATE", g, digest=g.digest)
    await notify(a, g, order, "is active")


async def activate_if_ready(a: Act, g: Agreement, order: Order) -> bool:
    if g.status == "SIGNED" and deposit_missing(g, order) == 0:
        await activate(a, g, order)
        return True
    return False


# ---------------------------------------------------------------- revisions
def effects(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    """FR-074: every changed field with its effect on delivery and money."""
    changes = []
    old = {x["line"]: x for x in before["lines"]}
    for x in after["lines"]:
        for f in ("quantity", "unit_price", "deliver_from", "deliver_to"):
            if x[f] != old[x["line"]][f]:
                changes.append({"field": f, "line": x["line"], "from": old[x["line"]][f], "to": x[f]})
    for f in CLAUSES:
        if before.get(f) != after.get(f):
            changes.append({"field": f, "from": before.get(f), "to": after.get(f)})
    return {
        "changes": changes,
        "quantity_change": jsonable(quantity_of(after) - quantity_of(before)),
        "value_change": jsonable(Decimal(after["expected_value"]) - Decimal(before["expected_value"])),
        "value_from": before["expected_value"], "value_to": after["expected_value"], "currency": after["currency"],
    }


def proposed_terms(terms: dict[str, Any], new: dict[str, Any], currency: str) -> dict[str, Any]:
    """The agreement as it would read after the amendment."""
    out = json.loads(json.dumps(terms))
    line_id = new.get("line")
    for x in out["lines"]:
        if line_id in (None, x["line"]):
            for f in ("quantity", "unit_price", "deliver_from", "deliver_to"):
                if new.get(f) is not None:
                    x[f] = new[f]
            x["amount"] = jsonable(line_total(Decimal(x["quantity"]), Decimal(x["unit_price"]), currency))
    for f in CLAUSES:
        if new.get(f) is not None:
            out[f] = new[f]
    out["expected_value"] = jsonable(sum((Decimal(x["amount"]) for x in out["lines"]), ZERO))
    return out


async def trim_schedules(a: Act, g: Agreement) -> list[dict[str, str]]:
    """Installments follow an approved reduction: the latest open ones shrink first."""
    cut = []
    rows = (await a.db.execute(select(Schedule).where(Schedule.agreement_id == g.id, Schedule.state.in_(("DRAFT", "SCHEDULED", "DELIVERED"))).order_by(Schedule.window_start.desc(), Schedule.created_at.desc()))).scalars().all()
    for grade in {r.grade for r in rows}:
        over = sum((r.qty for r in rows if r.grade == grade), ZERO) - quantity_of(g.terms, grade)
        for r in rows:
            if over <= 0:
                break
            if r.grade != grade or r.state == "DELIVERED":
                continue
            take = min(over, r.qty)
            cut.append({"schedule": str(r.id), "from": jsonable(r.qty), "to": jsonable(r.qty - take)})
            over -= take
            r.revision += 1
            if take == r.qty:
                r.state = "CANCELLED"
            else:
                r.qty -= take
            await a.audit("REVISE", r, reason="Approved amendment", qty=r.qty, state=r.state)
    return cut


async def _replace_terms(a: Act, g: Agreement, order: Order, clauses: dict[str, Any]) -> None:
    await refresh(a.db, g, order, clauses)
    g.revision += 1
    await trim_schedules(a, g)


async def apply_amendment(a: Act, g: Agreement, order: Order, pool: SupplyPool, m: Amendment) -> None:
    """FR-075 / FR-078: runs only after the second party approves. Order, agreement and capacity move together."""
    new = m.new_terms
    lines = await current_lines(a.db, order.id)
    target = next((x for x in lines if new.get("line") in (None, str(x.reservation_id))), None)
    if target is None:
        raise invalid("UNKNOWN_LINE", "The amended line is not part of this agreement", "ជួរដែលកែប្រែមិនមាននៅក្នុងកិច្ចសន្យានេះទេ")
    window = {k: new[k] for k in ("deliver_from", "deliver_to") if new.get(k)}
    price = Decimal(new["unit_price"]) if new.get("unit_price") else None
    if new.get("quantity") or price is not None or window:
        await order_service.amend_line(a, pool, order, target, Decimal(new["quantity"]) if new.get("quantity") else target.qty, f"Amendment {m.doc_no}", window, m.proposed_by_org, unit_price=price)
        await capacity.reassess(a.db, pool)
    await _replace_terms(a, g, order, {**clauses_of(g.terms), **{k: new[k] for k in CLAUSES if new.get(k) is not None}})


async def sign_revision(a: Act, g: Agreement, m: Amendment, proposer: Optional[uuid.UUID]) -> None:
    """Both consents to the amended text, as immutable evidence."""
    for actor, party, at in ((proposer or a.cu.id, m.proposed_by_org, m.proposed_at), (a.cu.id, a.require_org(), clock.now())):
        a.db.add(Acceptance(agreement_id=g.id, actor_id=actor, party_id=party, revision=g.revision, digest=g.digest, method="IN_APP", language="en", accepted_at=at, evidence_ref=f"amendment:{m.doc_no}", created_by=a.cu.id))
    await a.db.flush()


async def follow_order_change(a: Act, order: Order, reason: str, proposed_by: uuid.UUID, proposer: Optional[uuid.UUID] = None) -> Optional[Amendment]:
    """A change that both parties agreed through the order or a shortfall review also becomes an approved amendment."""
    g = await live_agreement(a.db, order.id)
    if g is None:
        return None
    g = await a.lock(Agreement, g.id)
    before, prior = g.terms, g.digest
    if g.status != "ACTIVE":  # not effective yet: the new text needs new signatures
        await _replace_terms(a, g, order, clauses_of(g.terms))
        if g.status == "SIGNED":
            raise conflict("INVALID_STATE", "Activate the signed agreement before changing the order", "សូមធ្វើឱ្យកិច្ចសន្យាដែលបានចុះហត្ថលេខាមានសុពលភាពជាមុន")
        return None
    await _replace_terms(a, g, order, clauses_of(g.terms))
    m = Amendment(doc_no=await next_doc_no(a.db, "AMD"), status="APPROVED", agreement_id=g.id, prior_hash=prior, new_terms={"lines": g.terms["lines"]}, effects=effects(before, g.terms), reason=reason,
                  proposed_by_org=proposed_by, proposed_at=clock.now(), decision_at=clock.now(), created_by=proposer or a.cu.id)
    a.db.add(m)
    await a.db.flush()
    await sign_revision(a, g, m, proposer)
    await a.audit("APPROVE", m, reason=reason, digest=g.digest)
    return m


async def link_shortfall(db: AsyncSession, s: Shortfall) -> None:
    g = await live_agreement(db, s.order_id, "SIGNED", "ACTIVE")
    s.agreement_id = g.id if g else None


async def finish(a: Act, order: Order) -> None:
    """Settlement closes the contract (ACTIVE -> FULFILLED)."""
    g = await live_agreement(a.db, order.id, "ACTIVE")
    if g is not None:
        g = await a.lock(Agreement, g.id)
        g.status = "FULFILLED"
        await a.audit("FULFIL", g)


async def scheduled_total(db: AsyncSession, agreement_id: uuid.UUID, grade: str, skip: Optional[uuid.UUID] = None) -> Decimal:
    await db.flush()
    stmt = select(func.coalesce(func.sum(Schedule.qty), 0)).where(Schedule.agreement_id == agreement_id, Schedule.grade == grade, Schedule.state != "CANCELLED")
    if skip:
        stmt = stmt.where(Schedule.id != skip)
    return Decimal(str((await db.execute(stmt)).scalar()))
