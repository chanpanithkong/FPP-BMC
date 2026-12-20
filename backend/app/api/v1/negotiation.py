"""M07 Offers and competitive bidding. Every acceptance uses the shared claim operation (SRS 8.3)."""
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Optional, Sequence
import uuid

from fastapi import APIRouter
from pydantic import Field
from sqlalchemy import func, or_, select

from app.api.v1.farming import Empty
from app.api.v1.market import listings
from app.core import clock
from app.core.act import Act, allow, check_version, invalid, unavailable
from app.core.exceptions import AppException, conflict
from app.models.harvest import Forecast, SupplyPool
from app.models.market import BuyerRequest, Listing
from app.models.trade import AUCTION_TRANSITIONS, OFFER_TRANSITIONS, Auction, Bid, Counter, Offer, Reservation
from app.services import alerts, capacity
from app.services.common import assert_transition
from app.services.resource import Body, Currency, Edit, Measured, Money, Qty, Resource, add_labels, jsonable, next_doc_no, patch, serialize, utc

router = APIRouter()


def _future(at: datetime, what: str) -> datetime:
    at = utc(at)
    if at <= clock.now():
        raise invalid("INVALID_EXPIRY", f"{what} must be in the future", "ពេលវេលាត្រូវនៅអនាគត")
    return at


# ================================================================ offers
async def _latest(a: Act, offer_id: uuid.UUID) -> Optional[Counter]:
    return (await a.db.execute(select(Counter).where(Counter.offer_id == offer_id).order_by(Counter.revision.desc()).limit(1))).scalar_one_or_none()


async def offer_view(a: Act, rows: Sequence[Offer]) -> list[dict[str, Any]]:
    sellers = {i: s for i, s in (await a.db.execute(select(Listing.id, Listing.seller_id).where(Listing.id.in_([o.listing_id for o in rows])))).all()} if rows else {}
    out = []
    for o in rows:
        d = serialize(o)
        d["seller_id"] = str(sellers[o.listing_id])
        last = await _latest(a, o.id)
        if last is not None:
            d["latest"] = {"counter_id": str(last.id), "revision": last.revision, "quantity": jsonable(last.quantity), "price": jsonable(last.price),
                           "due_on": str(last.due_on), "expires_at": jsonable(last.expires_at), "mine": last.proposer_id == a.org_id}
        d["my_turn"] = o.status == "SUBMITTED" and last is not None and last.proposer_id != a.org_id and a.org_id in (o.buyer_id, sellers[o.listing_id])
        out.append(d)
    return await add_labels(a.db, out)


def _offer_scope(a: Act):
    """Private between the two parties. The seller sees an offer once it is submitted (FR-058)."""
    if a.cu.role_code == "SUPER_ADMIN":
        return None
    return or_(Offer.buyer_id == a.org_id, Offer.listing_id.in_(select(Listing.id).where(Listing.seller_id == a.org_id)) & (Offer.status != "DRAFT"))


offers = Resource(router, "/offers", Offer, "negotiations", ("API-NEG-001", "API-NEG-003", "API-NEG-008"), _offer_scope, offer_view,
                  search=(Offer.doc_no,), filters=("status", "listing_id", "request_id"), sort=("expires_at", "price", "quantity"))


class OfferNew(Measured):
    PRICES = ("price",)

    listing_id: uuid.UUID
    request_id: Optional[uuid.UUID] = None
    quantity: Qty
    price: Money
    currency: Currency
    expires_at: datetime


class OfferEdit(Measured, Edit):
    PRICES = ("price",)

    quantity: Optional[Qty] = None
    price: Optional[Money] = None
    expires_at: Optional[datetime] = None


class Versioned(Body):
    row_version: Optional[int] = None
    note: Optional[str] = Field(default=None, max_length=500)


async def _open_request(a: Act, request_id: Optional[uuid.UUID], listing: Listing, buyer_id: uuid.UUID) -> Optional[BuyerRequest]:
    """FR-045: a closed request takes no further response."""
    if request_id is None:
        return None
    r = await a.lock(BuyerRequest, request_id, BuyerRequest.buyer_id == buyer_id)
    if r.status != "PUBLISHED":
        raise conflict("REQUEST_CLOSED", "This request no longer takes responses", "សំណើនេះលែងទទួលការឆ្លើយតបហើយ")
    if r.crop_id != listing.crop_id:
        raise invalid("INVALID_CROP", "The request is for another crop", "សំណើនេះសម្រាប់ដំណាំផ្សេង")
    return r


async def _listing_for_buyer(a: Act, listing_id: uuid.UUID) -> Listing:
    mine = a.trader()
    listing = await listings.visible(a, listing_id)
    if listing.seller_id == mine:
        raise conflict("SELF_TRADE", "A seller cannot buy from its own listing", "អ្នកលក់មិនអាចទិញពីការលក់របស់ខ្លួនបានទេ")
    return listing


@router.post("/offers", status_code=201, tags=["offers"])
async def create_offer(body: OfferNew, a: Act = allow("negotiations", "create")):
    """API-NEG-002"""
    listing = await _listing_for_buyer(a, body.listing_id)
    await _open_request(a, body.request_id, listing, a.org_id)
    if body.currency != listing.currency:
        raise invalid("CURRENCY_MISMATCH", f"This listing trades in {listing.currency}", f"ការលក់នេះប្រើរូបិយប័ណ្ណ {listing.currency}")
    data = body.model_dump()
    data["expires_at"] = _future(body.expires_at, "The offer expiry")
    o = Offer(doc_no=await next_doc_no(a.db, "OFR"), status="DRAFT", buyer_id=a.org_id, created_by=a.cu.id, **data)
    a.db.add(o)
    return await offers.done(a, o, "CREATE")


@router.patch("/offers/{id}", tags=["offers"])
async def edit_offer(id: uuid.UUID, body: OfferEdit, a: Act = allow("negotiations", "update")):
    """API-NEG-004"""
    o = await offers.lock(a, id)
    a.party(o.buyer_id)
    if o.status != "DRAFT":
        raise conflict("INVALID_STATE", "A submitted offer is changed with a counteroffer", "សំណើដែលបានដាក់ស្នើត្រូវកែតាមសំណើតប")
    if any(v is None for v in body.model_dump(exclude_unset=True).values()):
        raise invalid("VALUE_REQUIRED", "Fields cannot be empty")
    patch(o, body)
    _future(o.expires_at, "The offer expiry")
    return await offers.done(a, o, "UPDATE")


@router.post("/offers/{id}/submit", tags=["offers"])
async def submit_offer(id: uuid.UUID, body: Versioned, a: Act = allow("negotiations", "manage")):
    """API-NEG-005 / FR-052: price, minimum, step, expiry and availability are checked. Revision 1 records the offer."""
    a.trader()
    o = await offers.lock(a, id)
    a.party(o.buyer_id)
    check_version(o, body.row_version)
    assert_transition(OFFER_TRANSITIONS, o.status, "SUBMITTED", "Offer")
    _future(o.expires_at, "The offer expiry")
    listing = await a.find(Listing, o.listing_id)
    capacity.check_quantity(listing, o.quantity)
    await capacity.check_sellable(a.db, listing, o.quantity)
    await _open_request(a, o.request_id, listing, o.buyer_id)
    pool = await a.find(SupplyPool, listing.pool_id)
    free = await capacity.available_for(a.db, listing, pool)
    if free < o.quantity:
        raise capacity.capacity_changed(pool, free)
    window = await a.find(Forecast, pool.forecast_id)
    o.status = "SUBMITTED"
    a.db.add(Counter(offer_id=o.id, revision=1, proposer_id=o.buyer_id, quantity=o.quantity, price=o.price, due_on=window.end_on, expires_at=o.expires_at, quoted=o.quoted, created_by=a.cu.id))
    await alerts.queue(a.db, await alerts.members(a.db, listing.seller_id), kind="OFFER", title=f"New offer {o.doc_no}", message=f"{jsonable(o.quantity)} kg at {jsonable(o.price)} {o.currency}", href=f"/neg/offers?open={o.id}", entity=o)
    return await offers.done(a, o, "SUBMIT")


async def _accept(a: Act, o: Offer, terms: Counter) -> dict[str, Any]:
    """FR-053 / FR-055: latest, unexpired, accepted by the other side, with a capacity hold in the same transaction."""
    listing = await a.find(Listing, o.listing_id)
    mine = a.party(o.buyer_id, listing.seller_id)
    if o.status == "ACCEPTED" and o.reservation_id:
        raise conflict("INVALID_STATE", "This offer is already accepted", "សំណើនេះបានទទួលយករួចហើយ", {"reservation_id": str(o.reservation_id)})
    assert_transition(OFFER_TRANSITIONS, o.status, "ACCEPTED", "Offer")
    last = await _latest(a, o.id)
    if last is None or last.id != terms.id:
        raise conflict("OFFER_SUPERSEDED", "A newer counteroffer replaced these terms", "សំណើតបថ្មីបានជំនួសលក្ខខណ្ឌនេះ",
                       {"latest": {"counter_id": str(last.id), "revision": last.revision, "price": jsonable(last.price), "quantity": jsonable(last.quantity)}} if last else None)
    if terms.expires_at <= clock.now():
        raise conflict("OFFER_EXPIRED", "These terms have expired", "លក្ខខណ្ឌនេះបានផុតកំណត់")
    if terms.proposer_id == mine:
        raise AppException(403, "MANDATE_INVALID", "The other party must accept these terms", "ភាគីម្ខាងទៀតត្រូវទទួលយកលក្ខខណ្ឌនេះ")
    request = await _open_request(a, o.request_id, listing, o.buyer_id)
    r = await capacity.claim(a.db, listing=listing, buyer_id=o.buyer_id, quantity=terms.quantity, unit_price=terms.price, operation_key=f"offer:{o.id}",
                             source_kind="OFFER", source_ref=str(o.id), source_revision=terms.revision, actor=a.cu.id)
    r.quoted = terms.quoted
    await a.audit("RESERVE", r, quantity=r.quantity, source=o.doc_no)
    o.status, o.reservation_id = "ACCEPTED", r.id
    if request is not None:
        request.filled_quantity += terms.quantity
        if request.filled_quantity >= request.quantity:
            request.status = "CLOSED"
            await a.audit("CLOSE", request, reason="Filled")
    other = listing.seller_id if mine == o.buyer_id else o.buyer_id
    await alerts.queue(a.db, await alerts.members(a.db, other, o.buyer_id), kind="OFFER", title=f"Offer {o.doc_no} accepted", message=f"Hold {r.doc_no} is active. Place the order before it expires.", href=f"/res/reservations?open={r.id}", entity=o)
    return {"reservation_id": str(r.id), "reservation_no": r.doc_no, "hold_expires_at": jsonable(r.expires_at)}


@router.post("/offers/{id}/accept", tags=["offers"])
async def accept_offer(id: uuid.UUID, body: Versioned, a: Act = allow("negotiations", "manage")):
    """API-NEG-006 / FR-053: the seller accepts the original terms, provided nothing newer exists."""
    a.trader()
    o = await offers.lock(a, id)
    check_version(o, body.row_version)
    first = (await a.db.execute(select(Counter).where(Counter.offer_id == o.id, Counter.revision == 1))).scalar_one_or_none()
    if first is None:
        assert_transition(OFFER_TRANSITIONS, o.status, "ACCEPTED", "Offer")
        raise unavailable()
    extra = await _accept(a, o, first)
    return await offers.done(a, o, "ACCEPT", extra=extra)


@router.post("/offers/{id}/decline", tags=["offers"])
async def decline_offer(id: uuid.UUID, body: Empty, a: Act = allow("negotiations", "manage")):
    """API-NEG-007: either party ends the negotiation."""
    o = await offers.lock(a, id)
    listing = await a.find(Listing, o.listing_id)
    mine = a.party(o.buyer_id, listing.seller_id)
    assert_transition(OFFER_TRANSITIONS, o.status, "DECLINED", "Offer")
    o.status = "DECLINED"
    await alerts.queue(a.db, await alerts.members(a.db, listing.seller_id if mine == o.buyer_id else o.buyer_id), kind="OFFER", title=f"Offer {o.doc_no} declined", message=body.note or "", href=f"/neg/offers?open={o.id}", entity=o)
    return await offers.done(a, o, "DECLINE", reason=body.note)


# ================================================================ counters
async def counter_view(a: Act, rows: Sequence[Counter]) -> list[dict[str, Any]]:
    ids = {c.offer_id for c in rows}
    last = {i: r for i, r in (await a.db.execute(select(Counter.offer_id, func.max(Counter.revision)).where(Counter.offer_id.in_(ids)).group_by(Counter.offer_id))).all()} if ids else {}
    offs = {o.id: o for o in (await a.db.execute(select(Offer).where(Offer.id.in_(ids)))).scalars().all()} if ids else {}
    out = []
    for c in rows:
        o = offs[c.offer_id]
        if c.revision != last[c.offer_id]:
            state = "SUPERSEDED"
        elif o.status == "SUBMITTED":
            state = "EXPIRED" if c.expires_at <= clock.now() else "OPEN"
        else:
            state = o.status
        out.append({**serialize(c), "currency": o.currency, "state": state, "mine": c.proposer_id == a.org_id})
    return await add_labels(a.db, out)


counters = Resource(router, "/counters", Counter, "negotiations", ("API-NEG-009", "API-NEG-011", "API-NEG-015"),
                    lambda a: None if a.cu.role_code == "SUPER_ADMIN" else Counter.offer_id.in_(select(Offer.id).where(_offer_scope(a))), counter_view,
                    filters=("offer_id", "proposer_id"), sort=("revision", "price"))


class CounterTerms(Measured):
    PRICES = ("price",)

    quantity: Qty
    price: Money
    due_on: date
    expires_at: datetime


class CounterNew(CounterTerms):
    offer_id: uuid.UUID


async def _counter(a: Act, offer_id: uuid.UUID, body: CounterTerms, base: Optional[Counter] = None) -> Counter:
    """FR-054: a new immutable revision from the party that did not make the latest proposal."""
    a.trader()
    o = await offers.lock(a, offer_id)
    listing = await a.find(Listing, o.listing_id)
    mine = a.party(o.buyer_id, listing.seller_id)
    if o.status != "SUBMITTED":
        raise conflict("INVALID_STATE", "This negotiation is closed", "ការចរចានេះបានបិទហើយ", {"current": o.status})
    last = await _latest(a, o.id)
    if base is not None and last.id != base.id:
        raise conflict("OFFER_SUPERSEDED", "A newer counteroffer replaced these terms", "សំណើតបថ្មីបានជំនួសលក្ខខណ្ឌនេះ", {"latest": {"counter_id": str(last.id), "revision": last.revision}})
    if last.proposer_id == mine:
        raise conflict("NOT_YOUR_TURN", "Wait for the other party to answer", "សូមរង់ចាំភាគីម្ខាងទៀតឆ្លើយតប")
    capacity.check_quantity(listing, body.quantity)
    await capacity.check_sellable(a.db, listing, body.quantity)
    if body.due_on < clock.today():
        raise invalid("INVALID_DATE", "The delivery date has passed", "កាលបរិច្ឆេទប្រគល់បានកន្លងផុត")
    c = Counter(offer_id=o.id, revision=last.revision + 1, proposer_id=mine, quantity=body.quantity, price=body.price, due_on=body.due_on, expires_at=_future(body.expires_at, "The counteroffer expiry"), quoted=body.quoted, created_by=a.cu.id)
    a.db.add(c)
    await a.db.flush()
    other = listing.seller_id if mine == o.buyer_id else o.buyer_id
    await alerts.queue(a.db, await alerts.members(a.db, other), kind="OFFER", title=f"Counteroffer on {o.doc_no}", message=f"{jsonable(c.quantity)} kg at {jsonable(c.price)} {o.currency}", href=f"/neg/offers?open={o.id}", entity=o)
    return c


@router.post("/counters", status_code=201, tags=["counters"])
async def create_counter(body: CounterNew, a: Act = allow("negotiations", "create")):
    """API-NEG-010"""
    c = await _counter(a, body.offer_id, body)
    return await counters.done(a, c, "COUNTER", revision=c.revision, price=c.price)


@router.patch("/counters/{id}", tags=["counters"])
async def edit_counter(id: uuid.UUID, body: dict[str, Any], a: Act = allow("negotiations", "update")):
    """API-NEG-012: always refused. Revisions are immutable (FR-054)."""
    await counters.visible(a, id)
    raise conflict("INVALID_STATE", "Counteroffers are immutable. Submit a new revision.", "សំណើតបមិនអាចកែបានទេ។ សូមដាក់ស្នើកំណែថ្មី។")


@router.post("/counters/{id}/submit", tags=["counters"])
async def submit_counter(id: uuid.UUID, body: CounterTerms, a: Act = allow("negotiations", "manage")):
    """API-NEG-013: answers revision {id} with new terms. Sellers use this path because they hold M, not C."""
    base = await counters.visible(a, id)
    c = await _counter(a, base.offer_id, body, base)
    return await counters.done(a, c, "COUNTER", revision=c.revision, price=c.price)


@router.post("/counters/{id}/accept", tags=["counters"])
async def accept_counter(id: uuid.UUID, body: Empty, a: Act = allow("negotiations", "manage")):
    """API-NEG-014 / FR-055"""
    a.trader()
    c = await counters.visible(a, id)
    o = await offers.lock(a, c.offer_id)
    extra = await _accept(a, o, c)
    await a.audit("ACCEPT", o)
    return await counters.done(a, c, "ACCEPT", extra=extra)


# ================================================================ auctions
async def auction_view(a: Act, rows: Sequence[Auction]) -> list[dict[str, Any]]:
    owner = {i: s for i, s in (await a.db.execute(select(Listing.id, Listing.seller_id).where(Listing.id.in_([x.listing_id for x in rows])))).all()} if rows else {}
    out = []
    for x in rows:
        seller = owner[x.listing_id] == a.org_id or a.cu.role_code == "SUPER_ADMIN"
        d = serialize(x, () if seller else ("reserve_rate", "winning_bid_id", "reservation_id"))
        d["phase"] = x.status if x.status != "OPEN" else "SCHEDULED" if clock.now() < x.opens_at else "BIDDING" if clock.now() < x.closes_at else "ENDED"
        d["is_mine"] = owner[x.listing_id] == a.org_id
        if seller:
            d["bid_count"] = (await a.db.execute(select(func.count(Bid.id)).where(Bid.auction_id == x.id, Bid.submitted_at.is_not(None)))).scalar()
        out.append(d)
    return await add_labels(a.db, out)


auctions = Resource(router, "/auctions", Auction, "negotiations", ("API-NEG-016", "API-NEG-017", "API-NEG-020"), lambda a: None, auction_view,
                    search=(Auction.doc_no,), filters=("status", "listing_id"), sort=("opens_at", "closes_at"))


class AuctionOpen(Body):
    listing_id: uuid.UUID
    opens_at: Optional[datetime] = None
    closes_at: datetime
    minimum_rate: Money
    increment: Money
    reserve_rate: Optional[Money] = None
    tie_rule: str = Field(default="EARLIEST_VALID_BID", pattern="^EARLIEST_VALID_BID$")


@router.post("/auctions/open", tags=["auctions"])
async def open_auction(body: AuctionOpen, a: Act = allow("negotiations", "manage")):
    """API-NEG-019 / FR-056: closing instant, ranking and floor are fixed from here on."""
    a.trader()
    listing = await listings.lock(a, body.listing_id)
    a.party(listing.seller_id, message="Only the seller may open an auction")
    await capacity.check_sellable(a.db, listing, Decimal(0))
    opens, closes = utc(body.opens_at) if body.opens_at else clock.now(), _future(body.closes_at, "The closing time")
    if closes <= opens:
        raise invalid("INVALID_WINDOW", "The auction must close after it opens", "ការដេញថ្លៃត្រូវបិទក្រោយពេលបើក")
    if closes > listing.expires_at:
        raise invalid("INVALID_WINDOW", "The auction must close before the listing expires", "ការដេញថ្លៃត្រូវបិទមុនពេលការលក់ផុតកំណត់")
    reserve = body.reserve_rate or body.minimum_rate
    if reserve < body.minimum_rate:
        raise invalid("INVALID_RESERVE", "The reserve cannot be below the minimum rate", "តម្លៃបម្រុងមិនអាចទាបជាងតម្លៃអប្បបរមា")
    if (await a.db.execute(select(Auction.id).where(Auction.listing_id == listing.id, Auction.status.in_(("OPEN", "CLOSED"))))).first():
        raise conflict("DUPLICATE_AUCTION", "This listing already has a running auction", "ការលក់នេះមានការដេញថ្លៃរួចហើយ")
    x = Auction(doc_no=await next_doc_no(a.db, "AUC"), status="OPEN", listing_id=listing.id, opens_at=opens, closes_at=closes, minimum_rate=body.minimum_rate,
                increment=body.increment, tie_rule=body.tie_rule, reserve_rate=reserve, created_by=a.cu.id)
    a.db.add(x)
    return await auctions.done(a, x, "OPEN", closes_at=closes)


async def rank_bids(db: Any, x: Auction) -> list[Bid]:
    """FR-057: price high to low, then recorded time, then stable id. Only bids before the closing instant."""
    rows = (await db.execute(select(Bid).where(Bid.auction_id == x.id, Bid.submitted_at.is_not(None), Bid.submitted_at < x.closes_at))).scalars().all()
    rows = sorted(rows, key=lambda b: (-b.amount, b.submitted_at, str(b.id)))
    for i, b in enumerate(rows, 1):
        b.rank = i
    return rows


async def close_auction_now(db: Any, x: Auction) -> list[Bid]:
    """Also used by the deadline worker."""
    assert_transition(AUCTION_TRANSITIONS, x.status, "CLOSED", "Auction")
    x.status = "CLOSED"
    ranked = await rank_bids(db, x)
    if not any(b.amount >= x.reserve_rate for b in ranked):
        x.status = "UNFILLED"  # FR-060: no hold is created
    await db.flush()
    return ranked


@router.post("/auctions/{id}/close", tags=["auctions"])
async def close_auction(id: uuid.UUID, body: Empty, a: Act = allow("negotiations", "manage")):
    """API-NEG-018 / FR-057. The declared closing instant cannot be brought forward."""
    x = await auctions.lock(a, id)
    a.party((await a.find(Listing, x.listing_id)).seller_id, message="Only the seller may close this auction")
    if x.status == "OPEN" and clock.now() < x.closes_at:
        raise conflict("INVALID_STATE", "The auction stays open until its declared closing time", "ការដេញថ្លៃនៅបើករហូតដល់ពេលបិទដែលបានប្រកាស", {"closes_at": jsonable(x.closes_at)})
    ranked = await close_auction_now(a.db, x)
    return await auctions.done(a, x, "CLOSE", extra={"ranking": await bid_view(a, ranked)})


# ================================================================ bids
async def bid_view(a: Act, rows: Sequence[Bid]) -> list[dict[str, Any]]:
    """FR-058: the seller sees amounts while bidding runs, and bidder names only after closing."""
    running = {i for i, s in (await a.db.execute(select(Auction.id, Auction.status).where(Auction.id.in_([b.auction_id for b in rows])))).all() if s == "OPEN"} if rows else set()
    out = []
    for b in rows:
        mine = b.buyer_id == a.org_id
        d = serialize(b, () if mine or b.auction_id not in running else ("buyer_id", "created_by", "updated_by"))
        d["mine"] = mine
        d["state"] = "SUBMITTED" if b.submitted_at else "DRAFT"
        out.append(d)
    return await add_labels(a.db, out)


bids = Resource(router, "/bids", Bid, "negotiations", ("API-NEG-021", "API-NEG-023", "API-NEG-027"),
                lambda a: or_(Bid.buyer_id == a.org_id, Bid.submitted_at.is_not(None) & Bid.auction_id.in_(select(Auction.id).join(Listing, Listing.id == Auction.listing_id).where(Listing.seller_id == a.org_id))),
                bid_view, filters=("auction_id",), sort=("amount", "submitted_at", "rank"))


class BidNew(Body):
    auction_id: uuid.UUID
    amount: Money
    quantity: Qty


class BidEdit(Edit):
    amount: Optional[Money] = None
    quantity: Optional[Qty] = None


def _check_bid_open(x: Auction) -> None:
    """FR-056: a bid at exactly closes_at is refused."""
    if x.status != "OPEN" or clock.now() >= x.closes_at:
        raise conflict("AUCTION_CLOSED", "Bidding has closed", "ការដេញថ្លៃបានបិទហើយ")
    if clock.now() < x.opens_at:
        raise conflict("AUCTION_NOT_OPEN", "Bidding has not started", "ការដេញថ្លៃមិនទាន់ចាប់ផ្តើម")


@router.post("/bids", status_code=201, tags=["bids"])
async def create_bid(body: BidNew, a: Act = allow("negotiations", "create")):
    """API-NEG-022"""
    x = await auctions.visible(a, body.auction_id)
    await _listing_for_buyer(a, x.listing_id)
    _check_bid_open(x)
    b = Bid(**body.model_dump(), buyer_id=a.org_id, created_by=a.cu.id)
    a.db.add(b)
    return await bids.done(a, b, "CREATE")


@router.patch("/bids/{id}", tags=["bids"])
async def edit_bid(id: uuid.UUID, body: BidEdit, a: Act = allow("negotiations", "update")):
    """API-NEG-024"""
    b = await bids.lock(a, id)
    a.party(b.buyer_id)
    if b.submitted_at:
        raise conflict("INVALID_STATE", "A submitted bid cannot be edited. Place a new bid.", "ការដេញថ្លៃដែលបានដាក់ស្នើមិនអាចកែបានទេ")
    if any(v is None for v in body.model_dump(exclude_unset=True).values()):
        raise invalid("VALUE_REQUIRED", "Fields cannot be empty")
    patch(b, body)
    return await bids.done(a, b, "UPDATE")


@router.post("/bids/{id}/submit", tags=["bids"])
async def submit_bid(id: uuid.UUID, body: Versioned, a: Act = allow("negotiations", "manage")):
    """API-NEG-025 / FR-058: binding once recorded by the server clock."""
    a.trader()
    b = await bids.visible(a, id)
    x = await auctions.lock(a, b.auction_id)
    b = await bids.lock(a, id)
    a.party(b.buyer_id)
    check_version(b, body.row_version)
    if b.submitted_at:
        raise conflict("INVALID_STATE", "This bid is already submitted", "ការដេញថ្លៃនេះបានដាក់ស្នើរួចហើយ")
    _check_bid_open(x)
    listing = await _listing_for_buyer(a, x.listing_id)
    capacity.check_quantity(listing, b.quantity)
    await capacity.check_sellable(a.db, listing, b.quantity)
    if b.amount < x.minimum_rate:
        raise invalid("BID_BELOW_FLOOR", f"The minimum rate is {jsonable(x.minimum_rate)}", f"តម្លៃអប្បបរមាគឺ {jsonable(x.minimum_rate)}", {"minimum_rate": jsonable(x.minimum_rate)})
    if (b.amount - x.minimum_rate) % x.increment != 0:
        raise invalid("BID_INCREMENT_INVALID", f"Bids rise in steps of {jsonable(x.increment)}", f"ការដេញថ្លៃកើនតាមជំហាន {jsonable(x.increment)}", {"increment": jsonable(x.increment)})
    b.submitted_at = clock.now()
    b.sequence = ((await a.db.execute(select(func.max(Bid.sequence)).where(Bid.auction_id == x.id))).scalar() or 0) + 1
    return await bids.done(a, b, "SUBMIT")


@router.post("/bids/{id}/award", tags=["bids"])
async def award_bid(id: uuid.UUID, body: Empty, a: Act = allow("negotiations", "manage")):
    """API-NEG-026 / FR-059 / FR-060: the first ranked bid whose full quantity fits gets one atomic hold."""
    b = await bids.visible(a, id)
    x = await auctions.lock(a, b.auction_id)
    listing = await a.find(Listing, x.listing_id)
    a.party(listing.seller_id, message="Only the seller may award this auction")
    if x.status == "AWARDED" and x.winning_bid_id == b.id:  # replay: same winner, same hold
        r = await a.find(Reservation, x.reservation_id)
        return {"success": True, "data": {**await bids.one(a, b), "reservation_id": str(r.id), "reservation_no": r.doc_no}}
    if x.status == "OPEN" and clock.now() >= x.closes_at:
        await close_auction_now(a.db, x)
    if x.status == "UNFILLED":
        await a.audit("CLOSE", x)
        await a.db.commit()
        return {"success": True, "data": {**await bids.one(a, b), "auction_status": "UNFILLED", "reservation_id": None}}
    assert_transition(AUCTION_TRANSITIONS, x.status, "AWARDED", "Auction")
    pool = await capacity.lock_pool(a.db, listing.pool_id)
    free = await capacity.available_for(a.db, listing, pool)
    winner = next((c for c in await rank_bids(a.db, x) if c.amount >= x.reserve_rate and c.quantity <= free), None)
    if winner is None:
        x.status = "UNFILLED"
        await a.audit("UNFILLED", x, reason="No ranked bid fits the available quantity")
        await a.db.commit()
        return {"success": True, "data": {**await bids.one(a, b), "auction_status": "UNFILLED", "reservation_id": None}}
    if winner.id != b.id:
        raise conflict("NOT_WINNING_BID", "A higher-ranked bid must be awarded", "ត្រូវប្រគល់ជូនអ្នកដេញថ្លៃលំដាប់ខ្ពស់ជាង", {"winning_bid_id": str(winner.id)})
    r = await capacity.claim(a.db, listing=listing, buyer_id=b.buyer_id, quantity=b.quantity, unit_price=b.amount, operation_key=f"auction:{x.id}",
                             source_kind="BID", source_ref=str(b.id), source_revision=1, actor=a.cu.id)
    x.status, x.winning_bid_id, x.reservation_id = "AWARDED", b.id, r.id
    await a.audit("RESERVE", r, quantity=r.quantity, source=x.doc_no)
    await a.audit("AWARD", x)
    await alerts.queue(a.db, await alerts.members(a.db, b.buyer_id), kind="AUCTION", title=f"You won auction {x.doc_no}", message=f"Hold {r.doc_no} is active. Place the order before it expires.", href=f"/res/reservations?open={r.id}", entity=x)
    return await bids.done(a, b, "AWARD", extra={"auction_status": "AWARDED", "reservation_id": str(r.id), "reservation_no": r.doc_no})
