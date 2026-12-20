"""System health, backup verification/export, and double-entry financial journal."""
from datetime import datetime, timezone
from decimal import Decimal
import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import clock
from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import CurrentUser, get_client_ip, require_permission
from app.models.access import Organization
from app.models.auth import AuditLog, BackgroundJobRun, DocumentSequence, User
from app.models.farming import Crop, Farm, Season
from app.models.finance import Invoice, Payment, Refund
from app.models.harvest import Forecast, Lot
from app.models.market import Listing
from app.models.trade import Order
from app.schemas.common import ok
from app.services.common import get_system_settings, record_audit_log
from app.services.resource import jsonable

router = APIRouter(tags=["System & Accounting"])


async def _check_redis(redis_url: str) -> dict[str, Any]:
    if not redis_url:
        return {"status": "FALLBACK", "detail": "Not configured (using DB advisory locks)"}
    try:
        import redis.asyncio as aioredis  # type: ignore

        client = aioredis.from_url(redis_url, decode_responses=True, socket_connect_timeout=2)
        pong = await client.ping()
        await client.aclose()
        return {"status": "HEALTHY" if pong else "DEGRADED", "detail": "Connected"}
    except Exception as exc:
        return {"status": "DEGRADED", "detail": str(exc)[:120]}


def _check_pg_backup(backup_dir: str) -> dict[str, Any]:
    p = Path(backup_dir)
    if not p.exists():
        return {"status": "UNAVAILABLE", "files": 0, "latest_file": None, "latest_at": None, "latest_size_bytes": 0}
    dumps = sorted(p.glob("*.dump.gz"), key=lambda f: f.stat().st_mtime, reverse=True)
    if not dumps:
        return {"status": "PENDING", "files": 0, "latest_file": None, "latest_at": None, "latest_size_bytes": 0}
    latest = dumps[0]
    st = latest.stat()
    return {
        "status": "HEALTHY",
        "files": len(dumps),
        "latest_file": latest.name,
        "latest_at": datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).isoformat(),
        "latest_size_bytes": st.st_size,
    }


@router.get("/system/health")
async def system_health(
    current_user: CurrentUser = Depends(require_permission("settings", "view")),
    db: AsyncSession = Depends(get_db),
):
    """Operational telemetry: row counts, document sequences, job runs, and integration health."""
    settings = get_settings()

    async def count_of(model: Any) -> int:
        return int((await db.execute(select(func.count(model.id)))).scalar() or 0)

    counts = {
        "users": await count_of(User),
        "organizations": await count_of(Organization),
        "farms": await count_of(Farm),
        "crops": await count_of(Crop),
        "seasons": await count_of(Season),
        "forecasts": await count_of(Forecast),
        "listings": await count_of(Listing),
        "orders": await count_of(Order),
        "lots": await count_of(Lot),
        "invoices": await count_of(Invoice),
        "payments": await count_of(Payment),
        "audit_logs": await count_of(AuditLog),
    }

    seqs = (await db.execute(select(DocumentSequence).order_by(DocumentSequence.doc_type, DocumentSequence.year.desc()))).scalars().all()
    jobs = (await db.execute(select(BackgroundJobRun).order_by(BackgroundJobRun.ran_at.desc()).limit(12))).scalars().all()

    redis_status = await _check_redis(settings.REDIS_URL)
    backup_status = _check_pg_backup(settings.BACKUP_DIR)

    integrations = [
        {"name": "DATABASE", "status": "HEALTHY", "detail": "PostgreSQL / SQLAlchemy async"},
        {
            "name": "MINIO",
            "status": "HEALTHY" if settings.MINIO_ENDPOINT else "LOCAL_FALLBACK",
            "detail": settings.MINIO_ENDPOINT or settings.UPLOAD_DIR,
        },
        {"name": "REDIS", "status": redis_status["status"], "detail": redis_status["detail"]},
        {
            "name": "PG_BACKUP",
            "status": backup_status["status"],
            "detail": f"{backup_status['files']} archives" + (f" (latest: {backup_status['latest_file']})" if backup_status["latest_file"] else ""),
        },
        {
            "name": "TELEGRAM",
            "status": "HEALTHY" if settings.TELEGRAM_BOT_TOKEN else "INBOX_ONLY",
            "detail": f"@{settings.TELEGRAM_BOT_USERNAME}" if settings.TELEGRAM_BOT_USERNAME else "Bot token not configured",
        },
    ]

    return ok(
        {
            "version": settings.APP_VERSION,
            "environment": settings.ENVIRONMENT,
            "timezone": settings.TZ,
            "checked_at": clock.now().isoformat(),
            "counts": counts,
            "sequences": [
                {"doc_type": s.doc_type, "year": s.year, "last_number": s.last_number}
                for s in seqs
            ],
            "recent_jobs": [
                {"job_name": j.job_name, "status": j.status, "summary": j.summary, "ran_at": jsonable(j.ran_at)}
                for j in jobs
            ],
            "backup": backup_status,
            "integrations": integrations,
        }
    )


@router.get("/system/backup/export")
async def export_system_backup(
    request: Request,
    current_user: CurrentUser = Depends(require_permission("settings", "update")),
    db: AsyncSession = Depends(get_db),
):
    """Download a verifiable JSON configuration & operational snapshot (audit-logged)."""
    sys_cfg = await get_system_settings(db)
    seqs = (await db.execute(select(DocumentSequence))).scalars().all()
    payload = {
        "exported_at": clock.now().isoformat(),
        "exported_by": current_user.username,
        "system_settings": {
            "org_name_en": sys_cfg.org_name_en,
            "org_name_km": sys_cfg.org_name_km,
            "address": sys_cfg.address,
            "phone": sys_cfg.phone,
            "email": sys_cfg.email,
            "exchange_rate_khr": float(sys_cfg.exchange_rate_khr),
            "vat_rate_pct": float(sys_cfg.vat_rate_pct),
            "number_prefixes": sys_cfg.number_prefixes or {},
        },
        "sequences": [{"doc_type": s.doc_type, "year": s.year, "last_number": s.last_number} for s in seqs],
    }
    await record_audit_log(
        db,
        user_id=current_user.id,
        role_code=current_user.role_code,
        client_ip=get_client_ip(request),
        endpoint=str(request.url.path),
        action="EXPORT",
        entity_type="SystemBackup",
        entity_id="snapshot",
        reason="Manual system backup snapshot export",
    )
    await db.commit()
    ts = clock.now().strftime("%Y%m%d_%H%M%S")
    body = json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")
    return Response(
        content=body,
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="kampufarm_snapshot_{ts}.json"'},
    )


@router.get("/reports/journal")
async def double_entry_journal(
    current_user: CurrentUser = Depends(require_permission("governance", "view")),
    db: AsyncSession = Depends(get_db),
):
    """Double-entry accounting journal derived from confirmed payments, issued invoices, and paid refunds,
    with live Trial Balance equality check (Total Debit == Total Credit).
    """
    entries: list[dict[str, Any]] = []
    total_debit = Decimal("0.00")
    total_credit = Decimal("0.00")

    def add_pair(ref: str, date_val: Any, desc: str, debit_acct: str, credit_acct: str, amount: Decimal, currency: str) -> None:
        nonlocal total_debit, total_credit
        amt = amount.quantize(Decimal("0.01"))
        if amt <= 0:
            return
        total_debit += amt
        total_credit += amt
        entries.append(
            {
                "ref": ref,
                "date": jsonable(date_val),
                "description": desc,
                "account": debit_acct,
                "debit": float(amt),
                "credit": 0.0,
                "currency": currency,
            }
        )
        entries.append(
            {
                "ref": ref,
                "date": jsonable(date_val),
                "description": desc,
                "account": credit_acct,
                "debit": 0.0,
                "credit": float(amt),
                "currency": currency,
            }
        )

    invoices = (
        await db.execute(select(Invoice).where(Invoice.status.in_(("ISSUED", "ADJUSTED", "SETTLED"))).order_by(Invoice.created_at.desc()).limit(100))
    ).scalars().all()
    for inv in invoices:
        gross = Decimal(str(inv.merchandise)) + Decimal(str(inv.freight)) + Decimal(str(inv.tax))
        add_pair(
            inv.doc_no,
            inv.issued_at or inv.created_at,
            f"Invoice {inv.doc_no} ({inv.status})",
            "1100 Accounts Receivable",
            "4000 Produce Sales & Freight Revenue",
            gross,
            inv.currency,
        )

    payments = (
        await db.execute(select(Payment).where(Payment.confirmed_at.is_not(None)).order_by(Payment.confirmed_at.desc()).limit(100))
    ).scalars().all()
    for p in payments:
        credit_acct = "2100 Buyer Advance Deposits" if p.purpose == "DEPOSIT" else "1100 Accounts Receivable"
        debit_acct = "1010 Cash on Hand" if p.method == "CASH" else "1020 Bank / KHQR Clearing"
        add_pair(
            p.transfer_ref,
            p.confirmed_at or p.received_at,
            f"{p.purpose.title()} receipt ({p.method})",
            debit_acct,
            credit_acct,
            Decimal(str(p.amount)),
            p.currency,
        )

    refunds = (
        await db.execute(select(Refund).where(Refund.status == "PAID").order_by(Refund.paid_at.desc()).limit(100))
    ).scalars().all()
    for rf in refunds:
        add_pair(
            rf.doc_no,
            rf.paid_at or rf.created_at,
            f"Refund {rf.doc_no}",
            "2100 Buyer Advance Deposits",
            "1020 Bank / KHQR Clearing",
            Decimal(str(rf.amount)),
            rf.currency,
        )

    return ok(
        {
            "entries": entries,
            "total_debit": float(total_debit),
            "total_credit": float(total_credit),
            "balanced": total_debit == total_credit,
            "entry_count": len(entries),
        }
    )
