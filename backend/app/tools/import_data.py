"""Data migration (SRS Appendix L). A trial run is the default and leaves the database unchanged.

    python -m app.tools.import_data <folder> --source OLD-SYSTEM --user admin             # trial run
    python -m app.tools.import_data <folder> --source OLD-SYSTEM --user admin --commit    # real import

The folder holds UTF-8 CSV files (see TEMPLATES for the columns; `--templates <folder>` writes empty ones).
Bad rows go to `quarantine.csv` with a reason, and `result.json` compares the totals with the signed `controls.csv`.
`--commit` saves everything together, and only when no row is quarantined and no total differs. Running it again skips rows
that were already imported, because each source ID is remembered.
"""
import argparse
import asyncio
import csv
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
import hashlib
import io
import json
from pathlib import Path
import re
import sys
from types import SimpleNamespace
from typing import Any, Awaitable, Callable, Optional
import uuid

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import clock
from app.core.act import Act
from app.core.database import AsyncSessionLocal
from app.models.access import ORG_KINDS, SELLER_KINDS, Organization
from app.models.auth import User
from app.models.farming import Crop, Farm, Plot, Season
from app.models.finance import Payment
from app.models.harvest import Forecast, SupplyPool
from app.models.kf_base import ZERO
from app.models.market import Listing
from app.models.oversight import ImportRecord
from app.models.trade import Order, Reservation
from app.services import order_service
from app.services.capacity import line_total, lock_pool
from app.services.fx import current_rate
from app.services.geo import CENTRES
from app.services.resource import _number, jsonable, next_doc_no

TEMPLATES: dict[str, tuple[str, ...]] = {
    "organizations": ("source_id", "kind", "name_en", "name_km", "province"),
    "farms": ("source_id", "organization_id", "name", "province", "district", "commune"),
    "plots": ("source_id", "farm_id", "plot_code", "area_ha"),
    "seasons": ("source_id", "plot_id", "crop", "variety", "planted_on", "area_ha"),
    "supply": ("source_id", "season_id", "start_on", "end_on", "estimate", "unit", "reserve_rate"),
    "commitments": ("source_id", "supply_id", "buyer_id", "grade", "quantity", "unit", "unit_price", "currency", "ordered_on", "advance", "advance_reference"),
}
CONTROLS = ("seller_id", "crop", "currency", "quantity_kg", "amount", "advance")
OPTIONAL = {"advance", "advance_reference", "reserve_rate"}
KG = {"kg": Decimal(1), "t": Decimal(1000)}


class Bad(ValueError):
    """Why a row is quarantined."""


@dataclass
class Result:
    created: dict[str, int] = field(default_factory=dict)
    skipped: dict[str, int] = field(default_factory=dict)
    quarantine: list[dict[str, Any]] = field(default_factory=list)
    differences: list[dict[str, Any]] = field(default_factory=list)
    totals: list[dict[str, Any]] = field(default_factory=list)
    saved: bool = False

    @property
    def clean(self) -> bool:
        return not self.quarantine and not self.differences


def read_csv(path: Path, columns: tuple[str, ...]) -> list[dict[str, str]]:
    try:
        content = path.read_bytes().decode("utf-8-sig")
    except UnicodeDecodeError as e:
        raise Bad(f"{path.name} is not UTF-8 (byte {e.start})")
    rows = csv.DictReader(io.StringIO(content, newline=""))
    missing = [c for c in columns if c not in (rows.fieldnames or []) and c not in OPTIONAL]
    if missing:
        raise Bad(f"{path.name} has no column {', '.join(missing)}")
    return [{k: (v or "").strip() for k, v in r.items() if k} for r in rows]


def number(r: dict[str, str], name: str, places: int, zero: bool = False, default: Optional[str] = None) -> Decimal:
    raw = r.get(name) or default
    if not raw:
        raise Bad(f"{name} is empty")
    try:
        v = Decimal(_number(raw))
    except (InvalidOperation, ValueError):
        raise Bad(f"{name} '{raw}' is not a plain number")
    if not v.is_finite() or v < 0 or (v == 0 and not zero):
        raise Bad(f"{name} must be {'zero or more' if zero else 'more than zero'}")
    if v != v.quantize(Decimal(1).scaleb(-places)):
        raise Bad(f"{name} has more than {places} decimals")
    return v


def day(r: dict[str, str], name: str) -> date:
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", r.get(name, "")):
        raise Bad(f"{name} '{r.get(name, '')}' is not a date like 2027-01-31")
    try:
        return date.fromisoformat(r[name])
    except ValueError:
        raise Bad(f"{name} '{r[name]}' does not exist")


def factor(r: dict[str, str]) -> Decimal:
    if r.get("unit") not in KG:
        raise Bad(f"unit '{r.get('unit', '')}' is not kg or t. Sacks and crates must be weighed first")
    return KG[r["unit"]]


def text_of(r: dict[str, str], name: str, longest: int) -> str:
    v = r.get(name, "")
    if not v or len(v) > longest:
        raise Bad(f"{name} is empty or longer than {longest} characters")
    return v


def province_of(r: dict[str, str]) -> str:
    v = text_of(r, "province", 80)
    if v.lower() not in CENTRES:
        raise Bad(f"province '{v}' is not known")
    return v


class Importer:
    def __init__(self, db: AsyncSession, user: User, source: str):
        self.db, self.source, self.user = db, source, user
        request: Any = SimpleNamespace(method="IMPORT", url=SimpleNamespace(path=source), headers={}, client=None)
        self.a = Act(request, SimpleNamespace(id=user.id, role_code="SUPER_ADMIN", org_id=None, org=None, is_staff=True), db)  # type: ignore[arg-type]
        self.result = Result()
        self.done: dict[tuple[str, str], uuid.UUID] = {}
        self.sums: dict[tuple[str, str, str], list[Decimal]] = {}

    async def target(self, entity: str, model: Any, source_id: str) -> Any:
        i = self.done.get((entity, source_id))
        if i is None:
            raise Bad(f"{entity} '{source_id}' is missing or was quarantined")
        return await self.a.find(model, i)

    # ------------------------------------------------------------ one row each
    async def organizations(self, r: dict[str, str]) -> Any:
        if r["kind"] not in ORG_KINDS:
            raise Bad(f"kind must be one of {', '.join(ORG_KINDS)}")
        # The verified badge comes only from an approved verification, so it is never imported (FR-008).
        return Organization(kind=r["kind"], name_en=text_of(r, "name_en", 150), name_km=text_of(r, "name_km", 150), region=province_of(r), active=True, created_by=self.user.id)

    async def farms(self, r: dict[str, str]) -> Any:
        org = await self.target("organizations", Organization, r["organization_id"])
        if org.kind not in SELLER_KINDS:
            raise Bad("the organization is a buyer and cannot own a farm")
        province, district, commune = province_of(r), text_of(r, "district", 80), text_of(r, "commune", 80)
        name = text_of(r, "name", 150)
        if (await self.db.execute(select(Farm.id).where(Farm.organization_id == org.id, Farm.display_name == name))).first():
            raise Bad("this organization already has a farm with this name")
        return Farm(organization_id=org.id, display_name=name, province=province, district=district, commune=commune, public_area=f"{commune}, {district}, {province}"[:200], created_by=self.user.id)

    async def plots(self, r: dict[str, str]) -> Any:
        farm = await self.target("farms", Farm, r["farm_id"])
        code = text_of(r, "plot_code", 30).upper()
        if (await self.db.execute(select(Plot.id).where(Plot.farm_id == farm.id, Plot.plot_code == code))).first():
            raise Bad(f"plot {code} is already registered on this farm")
        return Plot(farm_id=farm.id, plot_code=code, area_ha=number(r, "area_ha", 6), created_by=self.user.id)

    async def seasons(self, r: dict[str, str]) -> Any:
        plot = await self.target("plots", Plot, r["plot_id"])
        crop = (await self.db.execute(select(Crop).where(func.lower(Crop.name_en) == r["crop"].lower(), func.lower(Crop.variety) == r["variety"].lower(), Crop.published_at.is_not(None), Crop.retired_at.is_(None)))).scalar_one_or_none()
        if crop is None:
            raise Bad(f"crop '{r['crop']} {r['variety']}' is not in the published catalogue")
        planted, area = day(r, "planted_on"), number(r, "area_ha", 6)
        if planted > clock.today():
            raise Bad("planted_on is in the future")
        used = Decimal(str((await self.db.execute(select(func.coalesce(func.sum(Season.area_ha), 0)).where(Season.plot_id == plot.id, Season.status != "CLOSED"))).scalar()))
        if used + area > plot.area_ha:
            raise Bad(f"only {jsonable(plot.area_ha - used)} ha is free on this plot")
        return Season(doc_no=await next_doc_no(self.db, "SEA"), status="OPEN", plot_id=plot.id, farm_id=plot.farm_id, crop_id=crop.id, planted_on=planted, area_ha=area, owner_id=self.user.id, created_by=self.user.id)

    async def supply(self, r: dict[str, str]) -> Any:
        from app.api.v1.harvest import _publish

        season = await self.target("seasons", Season, r["season_id"])
        start, end = day(r, "start_on"), day(r, "end_on")
        if end < start or start < season.planted_on or end < clock.today():
            raise Bad("the harvest window is reversed, starts before planting or has already passed")
        if (await self.db.execute(select(Forecast.id).where(Forecast.season_id == season.id))).first():
            raise Bad("this season already has a forecast")
        reserve = number(r, "reserve_rate", 8, zero=True, default="0.10")
        if reserve > 1:
            raise Bad("reserve_rate must be between 0 and 1")
        f = Forecast(doc_no=await next_doc_no(self.db, "FCT"), status="DRAFT", season_id=season.id, revision=1, start_on=start, end_on=end, estimate=number(r, "estimate", 6) * factor(r),
                     reserve_rate=reserve, source=f"IMPORT {self.source}"[:80], created_by=self.user.id)
        self.db.add(f)
        await self.db.flush()
        await _publish(self.a, f, season)
        return f

    async def commitments(self, r: dict[str, str]) -> Any:
        """An order that was agreed before the move: the same records as a purchase in the app, already confirmed."""
        f = await self.target("supply", Forecast, r["supply_id"])
        buyer = await self.target("organizations", Organization, r["buyer_id"])
        season = await self.a.find(Season, f.season_id)
        farm, crop = await self.a.find(Farm, season.farm_id), await self.a.find(Crop, season.crop_id)
        k = factor(r)
        qty, price = number(r, "quantity", 6) * k, number(r, "unit_price", 4) / k
        if price != price.quantize(Decimal("0.0001")):
            raise Bad("the price per tonne has no exact price per kg")
        if r["currency"] not in ("USD", "KHR"):
            raise Bad("currency must be USD or KHR")
        if r["grade"] not in crop.grade_scheme:
            raise Bad(f"grade must be one of {', '.join(crop.grade_scheme)}")
        if buyer.id == farm.organization_id:
            raise Bad("the buyer and the seller are the same organization")
        ordered = day(r, "ordered_on")
        if ordered > clock.today():
            raise Bad("ordered_on is in the future")
        advance = number(r, "advance", 4, zero=True, default="0")
        total = line_total(qty, price, r["currency"])
        if advance > total:
            raise Bad("the advance is higher than the order")
        if advance and not r.get("advance_reference"):
            raise Bad("advance_reference is empty")
        ref = f"{self.source}:{r.get('advance_reference', '')}"[:120].upper()
        if advance and (await self.db.execute(select(Payment.id).where(Payment.provider == "IMPORT", Payment.transfer_ref == ref))).first():
            raise Bad("this advance_reference is used by another commitment")
        pool = await lock_pool(self.db, (await self.db.execute(select(SupplyPool.id).where(SupplyPool.season_id == season.id))).scalar_one())
        if qty > pool.available:
            raise Bad(f"only {jsonable(pool.available)} kg of this supply is free")
        at = datetime(ordered.year, ordered.month, ordered.day, tzinfo=clock.LOCAL_TZ).astimezone(timezone.utc)
        listing = Listing(doc_no=await next_doc_no(self.db, "LST"), status="CLOSED", pool_id=pool.id, seller_id=farm.organization_id, crop_id=crop.id, headline=f"Imported commitment {r['source_id']}"[:200], mode="FORWARD",
                          minimum=qty, step=qty, rate=price, currency=r["currency"], expires_at=clock.now(), grade=r["grade"], terms={"fulfillment": ["PICKUP"]}, created_by=self.user.id)
        self.db.add(listing)
        await self.db.flush()
        hold = Reservation(doc_no=await next_doc_no(self.db, "RSV"), status="CONFIRMED", listing_id=listing.id, pool_id=pool.id, buyer_id=buyer.id, seller_id=farm.organization_id, quantity=qty, expires_at=clock.now(),
                           operation_key=f"import:{self.source}:{r['source_id']}"[:120], source_kind="LISTING", source_ref=str(listing.id), source_revision=1, unit_price=price, currency=r["currency"], created_by=self.user.id)
        pool.held += qty
        self.db.add(hold)
        await self.db.flush()
        rate = await current_rate(self.db)
        o = Order(doc_no=await next_doc_no(self.db, "KF"), status="PLACED", reservation_id=hold.id, buyer_id=buyer.id, seller_id=farm.organization_id, kind="PERSONAL" if buyer.kind == "INDIVIDUAL" else "FORWARD",
                  total=total, currency=r["currency"], currency_rate=rate.rate if rate else None, placed_at=at, created_by=self.user.id)
        self.db.add(o)
        await self.db.flush()
        await order_service.convert_hold(self.a, pool, hold, o, listing)
        await order_service.confirm_order(self.a, o)
        if advance:
            self.db.add(Payment(order_id=o.id, purpose="DEPOSIT", method="TRANSFER", amount=advance, currency=o.currency, transfer_ref=ref, receiver_ref="OPENING-BALANCE", provider="IMPORT", received_at=at,
                                confirmed_at=clock.now(), verified_by=self.user.id, statement_ref=f"import:{self.source}"[:255], result="APPLIED", actor_id=self.user.id))
            o.advance_received = advance
        return o

    # ------------------------------------------------------------ whole files
    async def load(self, entity: str, rows: list[dict[str, str]]) -> None:
        make: Callable[[dict[str, str]], Awaitable[Any]] = getattr(self, entity)
        seen: set[str] = set()
        known = {x.source_id: x for x in (await self.db.execute(select(ImportRecord).where(ImportRecord.source_system == self.source, ImportRecord.entity == entity))).scalars().all()}
        for line, r in enumerate(rows, start=2):
            sid = r.get("source_id", "")
            digest = hashlib.sha256(json.dumps({k: r.get(k, "") for k in TEMPLATES[entity]}, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
            try:
                if not sid or len(sid) > 120:
                    raise Bad("source_id is empty or longer than 120 characters")
                if sid in seen:
                    raise Bad(f"source_id '{sid}' appears more than once")
                seen.add(sid)
                if sid in known:
                    if known[sid].digest != digest:
                        raise Bad("this row changed after it was imported. Correct the record in the app")
                    self.done[entity, sid] = known[sid].target_id
                    self.result.skipped[entity] = self.result.skipped.get(entity, 0) + 1
                else:
                    async with self.db.begin_nested():  # a refused row leaves nothing behind
                        row = await make(r)
                        self.db.add(row)
                        await self.db.flush()
                        self.db.add(ImportRecord(source_system=self.source, entity=entity, source_id=sid, target_id=row.id, digest=digest))
                        await self.a.audit("IMPORT", row, source=self.source, source_id=sid)
                    self.done[entity, sid] = row.id
                    self.result.created[entity] = self.result.created.get(entity, 0) + 1
                if entity == "commitments":
                    await self.count(r)
            except Bad as e:
                self.result.quarantine.append({"file": f"{entity}.csv", "line": line, "source_id": sid, "reason": str(e)})

    async def count(self, r: dict[str, str]) -> None:
        season = await self.a.find(Season, (await self.target("supply", Forecast, r["supply_id"])).season_id)
        farm, crop = await self.a.find(Farm, season.farm_id), await self.a.find(Crop, season.crop_id)
        seller = next(sid for (e, sid), i in self.done.items() if e == "organizations" and i == farm.organization_id)
        qty = number(r, "quantity", 6) * factor(r)
        s = self.sums.setdefault((seller, crop.name_en.lower(), r["currency"]), [ZERO, ZERO, ZERO])
        s[0] += qty
        s[1] += line_total(qty, number(r, "unit_price", 4) / factor(r), r["currency"])
        s[2] += number(r, "advance", 4, zero=True, default="0")

    def compare(self, controls: list[dict[str, str]]) -> None:
        want: dict[tuple[str, str, str], list[Decimal]] = {}
        for line, r in enumerate(controls, start=2):
            key = (r["seller_id"], r["crop"].lower(), r["currency"])
            try:
                if key in want:
                    raise Bad("this seller, crop and currency appears twice")
                want[key] = [number(r, "quantity_kg", 6, zero=True), number(r, "amount", 4, zero=True), number(r, "advance", 4, zero=True, default="0")]
            except Bad as e:
                self.result.quarantine.append({"file": "controls.csv", "line": line, "source_id": r["seller_id"], "reason": str(e)})
        for key in sorted({*want, *self.sums}):
            for name, control, got in zip(CONTROLS[3:], want.get(key, [ZERO] * 3), self.sums.get(key, [ZERO] * 3)):
                row = {"seller_id": key[0], "crop": key[1], "currency": key[2], "measure": name, "control": jsonable(control), "imported": jsonable(got)}
                self.result.totals.append(row)
                if control != got:
                    self.result.differences.append({**row, "difference": jsonable(got - control)})


async def run(db: AsyncSession, folder: Path, source: str, user: User, commit: bool) -> Result:
    x = Importer(db, user, source)
    if db.get_bind().dialect.name == "sqlite" and not (await (await db.connection()).get_raw_connection()).driver_connection.in_transaction:
        await db.execute(text("BEGIN"))  # the SQLite driver opens no transaction before a savepoint, and would keep every row
    try:
        for entity, columns in TEMPLATES.items():
            if (folder / f"{entity}.csv").exists():
                await x.load(entity, read_csv(folder / f"{entity}.csv", columns))
        if (folder / "controls.csv").exists():
            x.compare(read_csv(folder / "controls.csv", CONTROLS))
        elif (folder / "commitments.csv").exists():
            raise Bad("controls.csv is missing. Commitments need signed totals per seller, crop and currency")
    except Bad as e:  # a whole file cannot be used
        x.result.quarantine.append({"file": "-", "line": 0, "source_id": "", "reason": str(e)})
    if commit and x.result.clean:
        await db.commit()
        x.result.saved = True
    else:
        await db.rollback()
    return x.result


def write_result(folder: Path, r: Result) -> None:
    with (folder / "quarantine.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, ("file", "line", "source_id", "reason"))
        w.writeheader()
        w.writerows(r.quarantine)
    (folder / "result.json").write_text(json.dumps({"saved": r.saved, "created": r.created, "already_imported": r.skipped, "quarantined": len(r.quarantine), "totals": r.totals, "differences": r.differences}, indent=2, ensure_ascii=False), encoding="utf-8")


async def main(argv: Optional[list[str]] = None) -> int:
    p = argparse.ArgumentParser(description="Import data from another system (SRS Appendix L)")
    p.add_argument("folder", type=Path)
    p.add_argument("--source", help="name of the old system; keep it the same for every run")
    p.add_argument("--user", default="admin", help="administrator who is recorded as the importer")
    p.add_argument("--commit", action="store_true", help="save the data. Without it this is a trial run")
    p.add_argument("--templates", action="store_true", help="write empty CSV files into the folder and stop")
    o = p.parse_args(argv)
    if o.templates:
        o.folder.mkdir(parents=True, exist_ok=True)
        for name, columns in {**TEMPLATES, "controls": CONTROLS}.items():
            if not (o.folder / f"{name}.csv").exists():
                (o.folder / f"{name}.csv").write_text(",".join(columns) + "\n", encoding="utf-8")
        print(f"Templates are in {o.folder}")
        return 0
    if not o.source or not o.folder.is_dir():
        p.error("give an existing folder and --source")
    async with AsyncSessionLocal() as db:
        user = (await db.execute(select(User).where(User.username == o.user, User.is_active.is_(True)))).scalar_one_or_none()
        if user is None:
            p.error(f"user '{o.user}' does not exist")
        r = await run(db, o.folder, o.source.strip()[:60], user, o.commit)
    write_result(o.folder, r)
    print(f"Created: {r.created or 'nothing'}\nAlready imported: {r.skipped or 'nothing'}\nQuarantined rows: {len(r.quarantine)}\nDifferent totals: {len(r.differences)}")
    print("SAVED" if r.saved else "Trial run: nothing was saved" if r.clean else "NOT SAVED: correct the rows in quarantine.csv and the differences in result.json")
    return 0 if r.clean else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
