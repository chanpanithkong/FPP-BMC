from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any, Dict, Optional
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import clock
from app.core.act import invalid
from app.core.database import get_db
from app.core.deps import CurrentUser, get_client_ip, get_current_user, require_permission
from app.core.exceptions import forbidden
from app.models.auth import Branch
from app.models.oversight import ExchangeRate
from app.schemas.common import ok
from app.services import retention
from app.services.common import get_system_settings, record_audit_log
from app.services.fx import current_rate, latest_rate
from app.services.resource import Body, Reason, add_labels, jsonable, serialize, utc

router = APIRouter(prefix="/settings", tags=["Settings & Administration"])


async def _serialize(db: AsyncSession, s) -> Dict[str, Any]:
    rate = await current_rate(db)
    return {
        "id": str(s.id),
        "org_name_en": s.org_name_en,
        "org_name_km": s.org_name_km,
        "logo_url": s.logo_url,
        "address": s.address,
        "phone": s.phone,
        "email": s.email,
        "vat_tin": s.vat_tin,
        "default_lang": s.default_lang,
        "timezone": s.timezone,
        "primary_currency": s.primary_currency,
        "secondary_currency": s.secondary_currency,
        "exchange_rate_khr": float(rate.rate) if rate else None,
        "exchange_rate_expires_at": jsonable(rate.expires_at) if rate else None,
        "vat_rate_pct": float(s.vat_rate_pct),
        "khr_rounding_step": s.khr_rounding_step,
        "print_template_default": s.print_template_default,
        "number_prefixes": s.number_prefixes or {},
        "extra": s.extra or {},
    }


class SettingsUpdate(BaseModel):
    """The exchange rate has its own endpoint: a rate needs a source and a period (LOC-06)."""

    model_config = {"extra": "forbid"}

    org_name_en: Optional[str] = Field(default=None, min_length=2, max_length=150)
    org_name_km: Optional[str] = None
    logo_url: Optional[str] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    vat_tin: Optional[str] = None
    default_lang: Optional[str] = Field(default=None, pattern="^(en|km|zh)$")
    vat_rate_pct: Optional[Decimal] = Field(default=None, ge=0, le=100)
    khr_rounding_step: Optional[int] = Field(default=None, ge=1)
    print_template_default: Optional[str] = None
    number_prefixes: Optional[Dict[str, str]] = None
    extra: Optional[Dict[str, Any]] = None


@router.get("/public")
async def get_public_settings(db: AsyncSession = Depends(get_db), _: CurrentUser = Depends(get_current_user)):
    """Settings every signed-in user may read (names, currency, exchange rate)."""
    return ok(await _serialize(db, await get_system_settings(db)))


@router.get("")
async def get_settings_full(
    current_user: CurrentUser = Depends(require_permission("settings", "view")),
    db: AsyncSession = Depends(get_db),
):
    return ok(await _serialize(db, await get_system_settings(db)))


@router.patch("")
async def update_settings(
    payload: SettingsUpdate,
    request: Request,
    current_user: CurrentUser = Depends(require_permission("settings", "update")),
    db: AsyncSession = Depends(get_db),
):
    s = await get_system_settings(db)
    old = await _serialize(db, s)
    changes = payload.model_dump(exclude_unset=True)
    if "extra" in changes:  # clean-up periods have their own endpoint with limits and a reason
        kept = {retention.KEY: (s.extra or {})[retention.KEY]} if retention.KEY in (s.extra or {}) else {}
        changes["extra"] = {**{k: v for k, v in (changes["extra"] or {}).items() if k != retention.KEY}, **kept}
    for k, v in changes.items():
        setattr(s, k, v)
    await record_audit_log(
        db,
        user_id=current_user.id,
        role_code=current_user.role_code,
        client_ip=get_client_ip(request),
        endpoint=str(request.url.path),
        action="UPDATE",
        entity_type="SystemSetting",
        entity_id=str(s.id),
        old_values=old,
        new_values=payload.model_dump(exclude_unset=True),
    )
    await db.commit()
    return ok(await _serialize(db, s))


class RateNew(Body):
    rate: Decimal = Field(gt=0, le=100000, max_digits=18, decimal_places=8, description="KHR for 1 USD")
    source: str = Field(min_length=3, max_length=200, description="For example: National Bank of Cambodia, official rate")
    effective_at: Optional[datetime] = Field(default=None, description="Empty: now")
    expires_at: Optional[datetime] = Field(default=None, description="Empty: until the next rate")
    reason: Optional[str] = Field(default=None, max_length=500)


def _rate_view(r: ExchangeRate, live: Optional[ExchangeRate]) -> Dict[str, Any]:
    now = clock.now()
    state = "ACTIVE" if live is not None and r.id == live.id else "SCHEDULED" if r.effective_at > now else "EXPIRED" if r.expires_at and r.expires_at <= now else "REPLACED"
    return {**serialize(r), "direction": f"{r.base_currency}/{r.quote_currency}", "state": state}


@router.get("/exchange-rates")
async def list_rates(cu: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """LOC-06: the rate in force and its history."""
    live = await current_rate(db)
    rows = (await db.execute(select(ExchangeRate).order_by(ExchangeRate.effective_at.desc(), ExchangeRate.created_at.desc()).limit(50))).scalars().all()
    items = [_rate_view(r, live) for r in rows]
    return ok(await add_labels(db, items) if cu.is_staff else [{k: v for k, v in x.items() if k not in ("approved_by", "reason")} for x in items])


@router.post("/exchange-rates", status_code=201)
async def approve_rate(body: RateNew, request: Request, cu: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """LOC-06 / Appendix J: finance approves a rate. Earlier orders and signed agreements keep the rate they froze."""
    if cu.role_code != "FINANCE_OFFICER" and not cu.has_permission("settings", "update"):
        raise forbidden("Only finance or an administrator approves exchange rates")
    now = clock.now()
    start = utc(body.effective_at) if body.effective_at else now
    end = utc(body.expires_at) if body.expires_at else None
    if start < now - timedelta(minutes=5):
        raise invalid("INVALID_WINDOW", "A new rate applies from now or later", "អត្រាថ្មីត្រូវអនុវត្តចាប់ពីពេលនេះ ឬពេលក្រោយ")
    if end and end <= max(start, now):
        raise invalid("INVALID_WINDOW", "The expiry must be after the start", "ពេលផុតកំណត់ត្រូវនៅក្រោយពេលចាប់ផ្តើម")
    before = await latest_rate(db)
    r = ExchangeRate(base_currency="USD", quote_currency="KHR", rate=body.rate, source=body.source, effective_at=start, expires_at=end, reason=body.reason, prior_rate=before.rate if before else None, approved_by=cu.id)
    db.add(r)
    await db.flush()
    await record_audit_log(db, user_id=cu.id, role_code=cu.role_code, client_ip=get_client_ip(request), endpoint=str(request.url.path), action="APPROVE", entity_type="ExchangeRate", entity_id=str(r.id),
                           old_values={"rate": jsonable(before.rate)} if before else None, new_values=jsonable({"rate": r.rate, "source": r.source, "effective_at": start, "expires_at": end}), reason=body.reason)
    await db.commit()
    return ok(_rate_view(r, await current_rate(db)))


class RetentionEdit(Body):
    """SEC-23. Empty means: keep for ever."""

    sign_ins: Optional[int] = Field(default=None, ge=retention.MIN_DAYS, le=retention.MAX_DAYS)
    sessions: Optional[int] = Field(default=None, ge=retention.MIN_DAYS, le=retention.MAX_DAYS)
    notifications: Optional[int] = Field(default=None, ge=retention.MIN_DAYS, le=retention.MAX_DAYS)


class RetentionSave(RetentionEdit):
    reason: Reason


@router.get("/retention")
async def get_retention(_: CurrentUser = Depends(require_permission("settings", "view")), db: AsyncSession = Depends(get_db)):
    return ok(await retention.preview(db, await retention.periods(db)))


@router.post("/retention/preview")
async def preview_retention(body: RetentionEdit, _: CurrentUser = Depends(require_permission("settings", "update")), db: AsyncSession = Depends(get_db)):
    """What these periods would delete tonight. Changes nothing."""
    return ok(await retention.preview(db, body.model_dump()))


@router.put("/retention")
async def set_retention(body: RetentionSave, request: Request, cu: CurrentUser = Depends(require_permission("settings", "update")), db: AsyncSession = Depends(get_db)):
    s = await get_system_settings(db)
    before = await retention.periods(db)
    s.extra = {**(s.extra or {}), retention.KEY: body.model_dump(exclude={"reason"})}
    await record_audit_log(db, user_id=cu.id, role_code=cu.role_code, client_ip=get_client_ip(request), endpoint=str(request.url.path), action="UPDATE", entity_type="Retention", entity_id=str(s.id),
                           old_values=before, new_values=body.model_dump(exclude={"reason"}), reason=body.reason)
    await db.commit()
    return ok(await retention.preview(db, await retention.periods(db)))


@router.get("/branches")
async def list_branches(db: AsyncSession = Depends(get_db), _: CurrentUser = Depends(get_current_user)):
    rows = (await db.execute(select(Branch).where(Branch.is_active == True).order_by(Branch.code))).scalars().all()  # noqa: E712
    return ok([{"id": str(b.id), "code": b.code, "name_en": b.name_en, "name_km": b.name_km} for b in rows])
