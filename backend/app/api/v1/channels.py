"""M15 Harvest alerts and Telegram: subscriptions, deliveries, chat links. Notifications are in notifications.py."""
from datetime import datetime, timedelta
from typing import Any, Optional, Sequence
import hashlib
import secrets
import uuid

from fastapi import APIRouter
from pydantic import Field
from sqlalchemy import and_, or_, select, update

from app.api.v1.farming import Empty
from app.core import clock
from app.core.act import Act, allow, check_version, invalid, mandate_invalid, unavailable
from app.core.config import get_settings
from app.core.exceptions import AppException, conflict
from app.models.access import AlertTask
from app.models.auth import Notification
from app.models.contract import Agreement
from app.models.market import Watchlist
from app.models.oversight import ChatLink, Delivery, Subscription
from app.models.trade import Order
from app.schemas.common import ok
from app.services import agreement_service, alerts, telegram
from app.services.resource import Body, Edit, Reason, Resource, add_labels, jsonable, serialize, utc

router = APIRouter()
Locale = Field(default="km", pattern="^(km|en)$")


class Reasoned(Body):
    reason: Reason


def watches_all(a: Act) -> bool:
    return a.cu.role_code in ("SUPER_ADMIN", "SERVICE_WORKER")


# ================================================================ subscriptions
async def subscription_view(a: Act, rows: Sequence[Subscription]) -> list[dict[str, Any]]:
    out = []
    for s in rows:
        d = serialize(s)
        if s.channel == "TELEGRAM" and s.consent_at:
            d["destination_ref"] = f"•••{s.destination_ref[-4:]}"
        out.append({**d, "state": "REVOKED" if s.disabled_at else "ACTIVE" if s.consent_at else "DRAFT", "is_mine": s.user_id == a.cu.id})
    return await add_labels(a.db, out)


subscriptions = Resource(router, "/subscriptions", Subscription, "alerts", ("API-ALT-001", "API-ALT-003", "API-ALT-007"), lambda a: None if watches_all(a) else Subscription.user_id == a.cu.id, subscription_view,
                         filters=("channel", "user_id"), sort=("consent_at",))


class SubscriptionNew(Body):
    channel: str = Field(pattern="^(IN_APP|TELEGRAM)$")
    locale: str = Locale


class SubscriptionEdit(Edit):
    locale: str = Locale


class Subscribe(Body):
    consent: bool
    init_data: Optional[str] = Field(default=None, max_length=4096, description="Signed data from the Telegram Mini App")


async def _live(a: Act, channel: str) -> Optional[Subscription]:
    return (await a.db.execute(select(Subscription).where(Subscription.user_id == a.cu.id, Subscription.channel == channel, Subscription.disabled_at.is_(None)))).scalars().first()


@router.post("/subscriptions", status_code=201, tags=["subscriptions"])
async def create_subscription(body: SubscriptionNew, a: Act = allow("alerts", "create")):
    """API-ALT-002: a draft. Nothing is sent before the consent."""
    if await _live(a, body.channel):
        raise conflict("DUPLICATE_SUBSCRIPTION", "This channel already exists. Subscribe or revoke it.", "ឆានែលនេះមានរួចហើយ")
    s = Subscription(user_id=a.cu.id, channel=body.channel, locale=body.locale, destination_ref="inbox" if body.channel == "IN_APP" else "unlinked", created_by=a.cu.id)
    a.db.add(s)
    return await subscriptions.done(a, s, "CREATE", channel=s.channel)


async def _mine(a: Act, id: uuid.UUID) -> Subscription:
    s = await subscriptions.lock(a, id)
    if s.user_id != a.cu.id:
        raise mandate_invalid("Only the owner may change this channel")
    if s.disabled_at:
        raise conflict("INVALID_STATE", "This channel was revoked. Create a new one.", "ឆានែលនេះត្រូវបានដកហូត។ សូមបង្កើតថ្មី។")
    return s


@router.patch("/subscriptions/{id}", tags=["subscriptions"])
async def edit_subscription(id: uuid.UUID, body: SubscriptionEdit, a: Act = allow("alerts", "create")):
    """API-ALT-004: own channel only, so the create grant is enough."""
    s = await _mine(a, id)
    check_version(s, body.row_version)
    s.locale = body.locale
    return await subscriptions.done(a, s, "UPDATE", locale=s.locale)


@router.post("/subscriptions/{id}/subscribe", tags=["subscriptions"])
async def subscribe(id: uuid.UUID, body: Subscribe, a: Act = allow("alerts", "manage")):
    """API-ALT-005 / FR-121: explicit consent. A chat belongs to the person Telegram signed for, and to one account only."""
    s = await _mine(a, id)
    if not body.consent:
        raise invalid("CONSENT_REQUIRED", "Confirm that you want to receive alerts here", "សូមបញ្ជាក់ថាអ្នកចង់ទទួលការជូនដំណឹងនៅទីនេះ")
    if s.channel == "TELEGRAM":
        telegram.require_bot()
        chat, _ = telegram.chat_of(body.init_data or "")
        other = (await a.db.execute(select(Subscription.id).where(Subscription.channel == "TELEGRAM", Subscription.destination_ref == chat, Subscription.disabled_at.is_(None), Subscription.id != s.id))).first()
        if other:
            raise conflict("CHAT_ALREADY_LINKED", "This Telegram chat is linked to another account. Revoke it there first.", "តេឡេក្រាមនេះត្រូវបានភ្ជាប់ទៅគណនីផ្សេង។ សូមដកហូតនៅទីនោះជាមុន។")
        s.destination_ref = chat
    s.consent_at = clock.now()
    return await subscriptions.done(a, s, "SUBSCRIBE", channel=s.channel)


@router.post("/subscriptions/{id}/revoke", tags=["subscriptions"])
async def revoke_subscription(id: uuid.UUID, body: Reasoned, a: Act = allow("alerts", "manage")) -> Any:
    """API-ALT-006 / FR-122: queued promotions stop now. Required trade notices stay in the inbox."""
    s = await _mine(a, id)
    s.disabled_at, s.disabled_reason = clock.now(), body.reason
    quiet = {"synchronize_session": False}
    if s.channel == "TELEGRAM":
        await a.db.execute(update(Delivery).where(Delivery.subscription_id == s.id, Delivery.outcome.in_(("PENDING", "RETRY"))).values(outcome="SUPPRESSED", next_at=None, error="The channel was revoked").execution_options(**quiet))
    else:
        await alerts.cancel(a.db, AlertTask.user_id == a.cu.id, AlertTask.optional.is_(True))
        await a.db.execute(update(Watchlist).where(Watchlist.user_id == a.cu.id, Watchlist.subscribed.is_(True)).values(subscribed=False).execution_options(**quiet))
    return await subscriptions.done(a, s, "REVOKE", reason=body.reason)


# ================================================================ deliveries
def delivery_scope(a: Act):
    return None if watches_all(a) else Delivery.notification_id.in_(select(Notification.id).where(Notification.user_id == a.cu.id))


async def delivery_view(a: Act, rows: Sequence[Delivery]) -> list[dict[str, Any]]:
    info = {i: (t, u) for i, t, u in (await a.db.execute(select(Notification.id, Notification.title, Notification.user_id).where(Notification.id.in_([r.notification_id for r in rows])))).all()} if rows else {}
    return await add_labels(a.db, [{**serialize(r), "notification_label": info[r.notification_id][0], "user_id": str(info[r.notification_id][1]), "can_retry": r.outcome in ("PENDING", "RETRY", "FAILED")} for r in rows])


deliveries = Resource(router, "/deliveries", Delivery, "alerts", ("API-ALT-013", "API-ALT-015", "API-ALT-019"), delivery_scope, delivery_view,
                      search=(Delivery.provider_ref, Delivery.error), filters=("outcome", "channel", "notification_id"), sort=("next_at", "attempts"))


class DeliveryNew(Body):
    notification_id: uuid.UUID


class DeliveryEdit(Edit):
    next_at: datetime


@router.post("/deliveries", status_code=201, tags=["deliveries"])
async def create_delivery(body: DeliveryNew, a: Act = allow("alerts", "create")):
    """API-ALT-014: copies one of your notices to your linked chat."""
    n = await a.find(Notification, body.notification_id, Notification.user_id == a.cu.id)
    s = await _live(a, "TELEGRAM")
    if s is None or s.consent_at is None:
        raise conflict("CHANNEL_REQUIRED", "Link a Telegram chat first", "សូមភ្ជាប់តេឡេក្រាមជាមុន")
    if (await a.db.execute(select(Delivery.id).where(Delivery.notification_id == n.id, Delivery.subscription_id == s.id))).first():
        raise conflict("DUPLICATE_DELIVERY", "This notice is already queued for the chat", "ការជូនដំណឹងនេះស្ថិតក្នុងជួររួចហើយ")
    d = Delivery(notification_id=n.id, subscription_id=s.id, channel=s.channel, next_at=clock.now(), created_by=a.cu.id)
    a.db.add(d)
    return await deliveries.done(a, d, "CREATE")


@router.patch("/deliveries/{id}", tags=["deliveries"])
async def edit_delivery(id: uuid.UUID, body: DeliveryEdit, a: Act = allow("alerts", "update")):
    """API-ALT-016: moves the next attempt."""
    d = await deliveries.lock(a, id)
    check_version(d, body.row_version)
    if d.outcome not in ("PENDING", "RETRY"):
        raise conflict("INVALID_STATE", "This delivery is finished", "ការបញ្ជូននេះបានបញ្ចប់ហើយ", {"current": d.outcome})
    d.next_at = max(utc(body.next_at), clock.now())
    return await deliveries.done(a, d, "UPDATE")


async def _send(a: Act, id: uuid.UUID, states: tuple[str, ...], action: str) -> dict[str, Any]:
    d = await deliveries.lock(a, id)
    if d.outcome not in states:
        raise conflict("INVALID_STATE", f"This delivery is {d.outcome.lower()}", "ការបញ្ជូននេះមិនអាចផ្ញើម្តងទៀតបានទេ", {"current": d.outcome})
    await a.audit(action, d, outcome=d.outcome)
    await alerts.attempt(a.db, d)
    return ok(await deliveries.one(a, d))


@router.post("/deliveries/{id}/dispatch", tags=["deliveries"])
async def dispatch_delivery(id: uuid.UUID, body: Empty, a: Act = allow("alerts", "manage")):
    """API-ALT-017 / FR-125"""
    return await _send(a, id, ("PENDING", "RETRY"), "DISPATCH")


@router.post("/deliveries/{id}/retry", tags=["deliveries"])
async def retry_delivery(id: uuid.UUID, body: Empty, a: Act = allow("alerts", "manage")):
    """API-ALT-018 / FR-126: checks again that the notice is still current before it sends."""
    return await _send(a, id, ("RETRY", "FAILED"), "RETRY")


# ================================================================ chat links
def link_scope(a: Act):
    return None if watches_all(a) else ChatLink.user_id == a.cu.id


async def link_view(a: Act, rows: Sequence[ChatLink]) -> list[dict[str, Any]]:
    now = clock.now()
    return await add_labels(a.db, [{**serialize(r, ("token_hash",)), "is_mine": r.user_id == a.cu.id,
                                    "state": "REVOKED" if r.revoked_at else "USED" if r.used_at else "DRAFT" if r.issued_at is None else "ACTIVE" if r.expires_at > now else "EXPIRED"} for r in rows])


chat_links = Resource(router, "/chat-links", ChatLink, "alerts", ("API-ALT-020", "API-ALT-022", "API-ALT-026"), link_scope, link_view, filters=("order_id", "purpose"), sort=("expires_at",))
Purpose = Field(default="VIEW_TERMS", pattern="^(VIEW_TERMS|ACCEPT_TERMS)$")


class LinkNew(Body):
    order_id: uuid.UUID
    purpose: str = Purpose


class LinkEdit(Edit):
    purpose: str = Purpose


class Token(Body):
    token: str = Field(min_length=20, max_length=100)


class AcceptByLink(Token):
    digest: str = Field(pattern="^[0-9a-f]{64}$")
    language: str = Locale


@router.post("/chat-links", status_code=201, tags=["chat-links"])
async def create_link(body: LinkNew, a: Act = allow("alerts", "create")):
    """API-ALT-021 / FR-127: for yourself, on a trade of your organization."""
    o = await a.find(Order, body.order_id, or_(Order.buyer_id == a.org_id, Order.seller_id == a.org_id))
    x = ChatLink(order_id=o.id, user_id=a.cu.id, organization_id=a.party(o.buyer_id, o.seller_id), purpose=body.purpose, token_hash=secrets.token_hex(32), expires_at=clock.now(), created_by=a.cu.id)
    a.db.add(x)
    return await chat_links.done(a, x, "CREATE", purpose=x.purpose)


async def _own_link(a: Act, id: uuid.UUID) -> ChatLink:
    x = await chat_links.lock(a, id)
    if x.user_id != a.cu.id:
        raise mandate_invalid("Only the named participant may use this link")
    if x.revoked_at or x.used_at:
        raise conflict("INVALID_STATE", "This link can no longer be used", "តំណនេះមិនអាចប្រើបានទៀតទេ")
    return x


@router.patch("/chat-links/{id}", tags=["chat-links"])
async def edit_link(id: uuid.UUID, body: LinkEdit, a: Act = allow("alerts", "create")):
    """API-ALT-023: before it is issued."""
    x = await _own_link(a, id)
    check_version(x, body.row_version)
    if x.issued_at:
        raise conflict("INVALID_STATE", "An issued link cannot change. Revoke it and create a new one.", "តំណដែលបានចេញមិនអាចកែបានទេ")
    x.purpose = body.purpose
    return await chat_links.done(a, x, "UPDATE", purpose=x.purpose)


@router.post("/chat-links/{id}/issue", tags=["chat-links"])
async def issue_link(id: uuid.UUID, body: Empty, a: Act = allow("alerts", "manage")):
    """API-ALT-024 / FR-127: the token is shown once; only its hash is stored. Issuing again replaces the old token."""
    x = await _own_link(a, id)
    token = secrets.token_urlsafe(32)
    x.token_hash, x.issued_at, x.expires_at = hashlib.sha256(token.encode()).hexdigest(), clock.now(), clock.now() + timedelta(minutes=get_settings().CHAT_LINK_MINUTES)
    return await chat_links.done(a, x, "ISSUE", purpose=x.purpose, extra={"token": token, "path": f"/alt/open#{token}"})


@router.post("/chat-links/{id}/revoke", tags=["chat-links"])
async def revoke_link(id: uuid.UUID, body: Reasoned, a: Act = allow("alerts", "manage")):
    """API-ALT-025"""
    x = await _own_link(a, id)
    x.revoked_at = clock.now()
    return await chat_links.done(a, x, "REVOKE", reason=body.reason)


async def _resolve(a: Act, token: str) -> tuple[ChatLink, Order, Optional[Agreement]]:
    """FR-127 / FR-128: named account, live membership and expiry are checked on every use."""
    x = (await a.db.execute(select(ChatLink).where(ChatLink.token_hash == hashlib.sha256(token.encode()).hexdigest(), ChatLink.issued_at.is_not(None)))).scalar_one_or_none()
    if x is None or x.user_id != a.cu.id:
        raise unavailable()
    if x.revoked_at or x.used_at or x.expires_at <= clock.now():
        raise AppException(410, "LINK_EXPIRED", "This link has expired. Open the order in the app.", "តំណនេះបានផុតកំណត់។ សូមបើកការបញ្ជាទិញក្នុងកម្មវិធី។")
    if a.cu.id not in await alerts.members(a.db, x.organization_id):
        raise mandate_invalid("You no longer act for this organization", "អ្នកលែងតំណាងឱ្យអង្គភាពនេះទៀតហើយ")
    if a.org_id != x.organization_id:
        raise mandate_invalid("Select the organization of this trade first", "សូមជ្រើសរើសអង្គភាពនៃជំនួញនេះជាមុន")
    o = await a.find(Order, x.order_id)
    g = (await a.db.execute(select(Agreement).where(and_(Agreement.order_id == o.id, Agreement.status.in_(("SUBMITTED", "SIGNED", "ACTIVE", "FULFILLED")))))).scalars().first()
    return x, o, g


@router.post("/chat-links/open", tags=["chat-links"])
async def open_link(body: Token, a: Act = allow("alerts", "view")):
    """Shows the trade terms behind a link. Opening is not a signature."""
    x, o, g = await _resolve(a, body.token)
    await a.audit("OPEN", x)
    await a.db.commit()
    head = (await add_labels(a.db, [{"order_id": str(o.id), "buyer_id": str(o.buyer_id), "seller_id": str(o.seller_id)}]))[0]
    return ok({**head, "order_status": o.status, "purpose": x.purpose, "expires_at": jsonable(x.expires_at), "agreement": {"id": str(g.id), "doc_no": g.doc_no, "status": g.status, "revision": g.revision, "digest": g.digest, "terms": g.terms} if g else None})


@router.post("/chat-links/accept", tags=["chat-links"])
async def accept_by_link(body: AcceptByLink, a: Act = allow("agreements", "manage")):
    """FR-128: the same checks as in the app, again: membership, mandate, current revision."""
    x, o, g = await _resolve(a, body.token)
    if x.purpose != "ACCEPT_TERMS":
        raise mandate_invalid("This link only shows the terms", "តំណនេះគ្រាន់តែបង្ហាញលក្ខខណ្ឌប៉ុណ្ណោះ")
    if g is None:
        raise conflict("AGREEMENT_REQUIRED", "No agreement waits for a signature", "មិនមានកិច្ចសន្យារង់ចាំហត្ថលេខាទេ")
    o = await a.lock(Order, o.id)
    g = await a.lock(Agreement, g.id)
    s = await agreement_service.accept(a, g, o, body.digest, method="CHAT_LINK", language=body.language)
    x = await a.lock(ChatLink, x.id)
    x.used_at = clock.now()
    await a.audit("USE", x)
    await a.db.commit()
    return ok({"acceptance_id": str(s.id), "agreement_status": g.status})


__all__ = ["router"]
