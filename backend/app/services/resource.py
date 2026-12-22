"""Shared read side: list / get / history endpoints, serialization, reference labels, input types."""
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Annotated, Any, Awaitable, Callable, ClassVar, Iterable, Optional, Sequence
import uuid

from fastapi import APIRouter, Query
from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, model_validator
from pydantic.json_schema import SkipJsonSchema
from sqlalchemy import cast, or_, select, String, text, update
from sqlalchemy import inspect as sa_inspect
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import clock
from app.core.act import Act, allow, check_version, invalid, unavailable
from app.core.config import get_settings
from app.models import access, contract, farming, finance, fulfilment, harvest, market, oversight, row_security, trade
from app.models.auth import AuditLog, DocumentSequence, User
from app.schemas.common import ok
from app.services.common import apply_sort, paginate

# ---------------------------------------------------------------- input types
_KHMER_DIGITS = str.maketrans("០១២៣៤៥៦៧៨៩", "0123456789")


def _number(v: Any) -> Any:
    """LOC-02: accept Khmer digits; reject grouping separators, which are ambiguous."""
    if isinstance(v, str):
        v = v.strip().translate(_KHMER_DIGITS)
        if "," in v or " " in v or "_" in v:
            raise ValueError("Use digits and one decimal point, without separators")
    return v


Qty = Annotated[Decimal, BeforeValidator(_number), Field(gt=0, max_digits=18, decimal_places=6)]
Qty0 = Annotated[Decimal, BeforeValidator(_number), Field(ge=0, max_digits=18, decimal_places=6)]
Money = Annotated[Decimal, BeforeValidator(_number), Field(gt=0, max_digits=18, decimal_places=4)]
Rate01 = Annotated[Decimal, BeforeValidator(_number), Field(ge=0, le=1, max_digits=9, decimal_places=8)]
Coord = Annotated[Decimal, BeforeValidator(_number), Field(max_digits=11, decimal_places=8)]
Currency = Annotated[str, Field(pattern="^(USD|KHR)$")]
Text1 = Annotated[str, Field(min_length=1, max_length=150)]
Reason = Annotated[str, Field(min_length=3, max_length=500)]


class Body(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Edit(Body):
    row_version: int


KG_IN = {"kg": Decimal(1), "t": Decimal(1000)}


class Measured(Body):
    """LOC-05: quantities may be typed in tonnes. The row stores kilograms, and `quoted` keeps what was typed, its unit and its factor."""

    QUANTITIES: ClassVar[tuple[str, ...]] = ("quantity",)
    PRICES: ClassVar[tuple[str, ...]] = ()

    unit: str = Field(default="kg", max_length=20, exclude=True)
    quoted: SkipJsonSchema[Optional[dict[str, Any]]] = None  # always written by the server

    @model_validator(mode="after")
    def _to_kg(self):
        factor = KG_IN.get(self.unit)
        if factor is None:
            raise ValueError("Use kg or t. Sacks, crates and other packages must be weighed first")
        given = {k: getattr(self, k) for k in (*self.QUANTITIES, *self.PRICES) if k in self.model_fields_set and getattr(self, k) is not None}
        self.model_fields_set.discard("quoted")
        for k, v in given.items():
            x = v * factor if k in self.QUANTITIES else v / factor
            if k in self.PRICES and x != x.quantize(Decimal("0.0001")):
                raise ValueError("This price per tonne has no exact price per kg. Use at most four decimals per kg")
            setattr(self, k, x)
        if given:
            self.quoted = {k: {"value": jsonable(v), "unit": self.unit, "factor": jsonable(factor)} for k, v in given.items()}
        return self


def utc(v: datetime) -> datetime:
    """Instants without an offset are read as Phnom Penh local time (LOC-03)."""
    return (v if v.tzinfo else v.replace(tzinfo=clock.LOCAL_TZ)).astimezone(timezone.utc)


def patch(row: Any, body: Edit) -> dict[str, Any]:
    check_version(row, body.row_version)
    changes = body.model_dump(exclude_unset=True, exclude={"row_version"})
    if "quoted" in changes:
        changes["quoted"] = {**(row.quoted or {}), **changes["quoted"]}
    for k, v in changes.items():
        setattr(row, k, utc(v) if isinstance(v, datetime) else v)
    return changes


# ---------------------------------------------------------------- numbering
async def _next_in_sequence(db: AsyncSession, doc_class: str, year: int) -> int:
    """One PostgreSQL sequence per class and year. A counter row would stay locked until the caller commits, so every hold in
    the market would wait in one line. Gaps are allowed and a number is never used twice (Appendix G)."""
    name = f"docno_{doc_class.lower()}_{year}"
    if not name.replace("_", "").isalnum():
        raise ValueError(f"Bad document class {doc_class!r}")
    take = text("SELECT CASE WHEN to_regclass(:n) IS NOT NULL THEN nextval(to_regclass(:n)) END").bindparams(n=name)
    n = (await db.execute(take)).scalar()
    if n is None:  # first document of this class this year
        await db.execute(text("SELECT pg_advisory_xact_lock(hashtext(:n))").bindparams(n=name))
        last = (await db.execute(select(DocumentSequence.last_number).where(DocumentSequence.doc_type == doc_class, DocumentSequence.year == year))).scalar() or 0
        async with row_security.unrestricted(db):
            await db.execute(text(f"CREATE SEQUENCE IF NOT EXISTS {name} START {int(last) + 1}"))
        n = (await db.execute(take)).scalar_one()
    return int(n)


async def next_doc_no(db: AsyncSession, doc_class: str) -> str:
    """Appendix G: CLASS-MARKET-YEAR-000001. Orders use the trade prefix KF. Safe under concurrency."""
    year = clock.today().year
    if db.get_bind().dialect.name == "postgresql":
        return f"{doc_class}-{get_settings().MARKET_CODE}-{year}-{await _next_in_sequence(db, doc_class, year):06d}"
    where = (DocumentSequence.doc_type == doc_class, DocumentSequence.year == year)
    done = await db.execute(update(DocumentSequence).where(*where).values(last_number=DocumentSequence.last_number + 1).execution_options(synchronize_session=False))
    if done.rowcount == 0:
        db.add(DocumentSequence(doc_type=doc_class, year=year, last_number=1))
        await db.flush()
        n = 1
    else:
        n = (await db.execute(select(DocumentSequence.last_number).where(*where))).scalar_one()
    return f"{doc_class}-{get_settings().MARKET_CODE}-{year}-{n:06d}"


# ---------------------------------------------------------------- output
def jsonable(v: Any) -> Any:
    if isinstance(v, Decimal):
        s = format(v, "f")
        return (s.rstrip("0").rstrip(".") or "0") if "." in s else s
    if isinstance(v, datetime):
        return (v if v.tzinfo else v.replace(tzinfo=timezone.utc)).astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    if isinstance(v, (date, uuid.UUID)):
        return str(v)
    if isinstance(v, dict):
        return {k: jsonable(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [jsonable(x) for x in v]
    return v


def serialize(row: Any, exclude: Iterable[str] = ()) -> dict[str, Any]:
    skip = set(exclude)
    return {a.key: jsonable(getattr(row, a.key)) for a in sa_inspect(row).mapper.column_attrs if a.key not in skip and not a.columns[0].info.get("internal")}


_LABELS: dict[str, tuple[Any, tuple[Any, ...], str]] = {}


def _label(cols: str, model: Any, *attrs: Any, sep: str = " · ") -> None:
    for c in cols.split():
        _LABELS[c] = (model, attrs, sep)


_label("organization_id buyer_id seller_id agent_id proposer_id proposed_by_org party_id target_id target_org_id author_org_id reporter_org_id requester_org_id cancel_requested_by next_org_id", access.Organization, access.Organization.name_en)
_label("user_id owner_id actor_id confirmed_by verified_by review_by submitted_by approved_by inspector_id opened_by carrier_id requested_by reporter_id requester_id reviewer_id author_id moderated_by fee_approved_by", User, User.full_name_en)
_label("farm_id", farming.Farm, farming.Farm.display_name)
_label("plot_id", farming.Plot, farming.Plot.plot_code)
_label("crop_id", farming.Crop, farming.Crop.name_en, farming.Crop.variety, sep=" ")
_label("season_id", farming.Season, farming.Season.doc_no)
_label("forecast_id", harvest.Forecast, harvest.Forecast.doc_no)
_label("pool_id", harvest.SupplyPool, harvest.SupplyPool.code)
_label("lot_id", harvest.Lot, harvest.Lot.lot_code)
_label("listing_id", market.Listing, market.Listing.headline)
_label("request_id", market.BuyerRequest, market.BuyerRequest.doc_no)
_label("offer_id", trade.Offer, trade.Offer.doc_no)
_label("auction_id", trade.Auction, trade.Auction.doc_no)
_label("reservation_id", trade.Reservation, trade.Reservation.doc_no)
_label("order_id", trade.Order, trade.Order.doc_no)

_label("agreement_id", contract.Agreement, contract.Agreement.doc_no)
_label("inspection_id", fulfilment.Inspection, fulfilment.Inspection.doc_no)
_label("shipment_id", fulfilment.Shipment, fulfilment.Shipment.doc_no)
_label("intent_id", finance.Intent, finance.Intent.doc_no)
_label("invoice_id", finance.Invoice, finance.Invoice.doc_no)
_label("payment_id", finance.Payment, finance.Payment.transfer_ref)
_label("complaint_id", oversight.Complaint, oversight.Complaint.doc_no)
_label("report_id", oversight.Report, oversight.Report.title)


async def add_labels(db: AsyncSession, items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Adds `<name>_label` next to every foreign key so screens never show raw ids."""
    wanted: dict[Any, set[str]] = {}
    for it in items:
        for col, (model, _, _) in _LABELS.items():
            if it.get(col):
                wanted.setdefault(model, set()).add(it[col])
    found: dict[tuple[Any, str], Any] = {}
    for model, ids in wanted.items():
        attrs = next(a for m, a, _ in _LABELS.values() if m is model)
        for r in (await db.execute(select(model.id, *attrs).where(model.id.in_([uuid.UUID(i) for i in ids])))).all():
            found[(model, str(r[0]))] = r[1:]
    for it in items:
        for col, (model, _, sep) in _LABELS.items():
            if it.get(col) and (model, it[col]) in found:
                it[f"{col.removesuffix('_id')}_label"] = sep.join(str(x) for x in found[(model, it[col])])
    return items


View = Callable[[Act, Sequence[Any]], Awaitable[list[dict[str, Any]]]]


async def default_view(a: Act, rows: Sequence[Any]) -> list[dict[str, Any]]:
    return await add_labels(a.db, [serialize(r) for r in rows])


class Resource:
    """Wires the read endpoints of one SRS resource and renders single rows for command replies."""

    def __init__(self, router: APIRouter, path: str, model: Any, module: str, api: tuple[str, str, str],
                 scope: Callable[[Act], Any], view: View = default_view, search: tuple[Any, ...] = (),
                 filters: tuple[str, ...] = (), sort: tuple[str, ...] = (), default_sort: str = "-created_at", tag: str = ""):
        self.model, self.scope, self.view, self.module = model, scope, view, module
        sortable = tuple(dict.fromkeys(("created_at", "updated_at", *sort, *filters)))
        tags = [tag or path.strip("/")]

        async def list_rows(
            a: Act = allow(module, "view"),
            q: Optional[str] = Query(None, max_length=100),
            sort: Optional[str] = None,
            page: int = Query(1, ge=1),
            page_size: int = Query(20, ge=1, le=100),
        ) -> dict[str, Any]:
            stmt = select(model).where(*self._where(a))
            if q and search:
                like = f"%{q.strip()}%"
                stmt = stmt.where(or_(*[cast(c, String).ilike(like) for c in search]))
            for f in filters:
                raw = a.request.query_params.get(f)
                if raw:
                    stmt = stmt.where(getattr(model, f) == self._coerce(f, raw))
            rows, total, page, page_size = await paginate(a.db, apply_sort(stmt, model, sort, sortable, default_sort), page, page_size)
            return ok(await self.view(a, rows), page=page, page_size=page_size, total=total)

        async def get_row(id: uuid.UUID, a: Act = allow(module, "view")) -> dict[str, Any]:
            return ok(await self.one(a, await self.visible(a, id)))

        async def history(id: uuid.UUID, a: Act = allow(module, "view")) -> dict[str, Any]:
            await self.visible(a, id)
            logs = (await a.db.execute(
                select(AuditLog).where(AuditLog.entity_type == model.__name__, AuditLog.entity_id == str(id)).order_by(AuditLog.created_at, AuditLog.id)
            )).scalars().all()
            # Only state and reason: other parties' values stay private.
            return ok([{"action": x.action, "at": jsonable(x.created_at), "role_code": x.role_code,
                        "status": (x.new_values or {}).get("status"), "reason": x.reason} for x in logs])

        router.add_api_route(path, list_rows, methods=["GET"], tags=tags, summary=api[0], name=f"list {path}")
        router.add_api_route(path + "/{id}", get_row, methods=["GET"], tags=tags, summary=api[1], name=f"get {path}")
        if api[2]:
            router.add_api_route(path + "/{id}/history", history, methods=["GET"], tags=tags, summary=api[2], name=f"history {path}")

    def _where(self, a: Act) -> list[Any]:
        w = self.scope(a)
        if w is None:
            return []
        return list(w) if isinstance(w, (list, tuple)) else [w]

    def _coerce(self, col: str, raw: str) -> Any:
        py = getattr(self.model, col).type.python_type
        try:
            if py is bool:
                return raw.lower() in ("1", "true", "yes")
            if py is uuid.UUID:
                return uuid.UUID(raw)
            if py is date:
                return date.fromisoformat(raw)
            return raw
        except ValueError:
            raise invalid("INVALID_FILTER", f"Filter '{col}' is not valid")

    async def visible(self, a: Act, id: uuid.UUID) -> Any:
        row = (await a.db.execute(select(self.model).where(self.model.id == id, *self._where(a)))).scalar_one_or_none()
        if row is None:
            raise unavailable()
        return row

    async def lock(self, a: Act, id: uuid.UUID) -> Any:
        return await a.lock(self.model, id, *self._where(a))

    async def one(self, a: Act, row: Any) -> dict[str, Any]:
        return (await self.view(a, [row]))[0]

    async def done(self, a: Act, row: Any, action: str, *, reason: Optional[str] = None, extra: Optional[dict] = None, **new: Any) -> dict[str, Any]:
        """Audit, commit and render in one step."""
        await a.audit(action, row, reason=reason, **new)
        await a.db.commit()
        return ok({**await self.one(a, row), **(extra or {})})
