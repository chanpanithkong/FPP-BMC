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
from app.core.act import Act, allow
from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import CurrentUser, get_client_ip, require_permission
from app.models.access import Organization
from app.models.auth import AuditLog, BackgroundJobRun, DocumentSequence, User
from app.models.farming import Crop, Farm, Season
from app.models.finance import Invoice, Payment
from app.models.harvest import Forecast, Lot
from app.models.market import Listing
from app.models.trade import Order
from app.schemas.common import ok
from app.services.common import get_system_settings, record_audit_log
from app.services.fx import current_rate
from app.services.reports import CATALOGUE, Run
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


def _recovery_point(folder: Path) -> datetime | None:
    """Every change up to this moment is in the backup. The pg_backup service writes it about once a minute."""
    try:
        return datetime.strptime((folder / "recovery_point").read_text().strip(), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except (OSError, ValueError):
        return None


def _check_pg_backup(backup_dir: str) -> dict[str, Any]:
    p = Path(backup_dir)
    if not p.exists():
        return {"status": "UNAVAILABLE", "files": 0, "latest_file": None, "latest_at": None, "latest_size_bytes": 0}
    dumps = sorted((f for pattern in ("*.db.enc", "*.dump.gz") for f in p.glob(pattern)), key=lambda f: f.stat().st_mtime, reverse=True)
    if not dumps:
        return {"status": "PENDING", "files": 0, "latest_file": None, "latest_at": None, "latest_size_bytes": 0}
    latest = dumps[0]
    st = latest.stat()
    fresh = datetime.now(timezone.utc).timestamp() - st.st_mtime < 26 * 3600
    point = _recovery_point(p)
    current = point is not None and (datetime.now(timezone.utc) - point).total_seconds() < 300  # NFR-35
    return {
        "status": "HEALTHY" if fresh and current and latest.suffix == ".enc" else "DEGRADED",  # late, or an old backup without encryption
        "recovery_point": point.isoformat() if point else None,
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
            "detail": f"{backup_status['files']} archives" + (f" (latest: {backup_status['latest_file']})" if backup_status["latest_file"] else "")
            + (f", restorable up to {backup_status['recovery_point']}" if backup_status.get("recovery_point") else ""),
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
            "exchange_rate_khr": float(fx.rate) if (fx := await current_rate(db)) else None,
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


JOURNAL_ROWS = 300  # shown on the page; the totals always cover every posting


@router.get("/reports/journal")
async def double_entry_journal(a: Act = allow("settlement", "view")):
    """The Appendix F journal (same postings as report JOURNAL) with one trial balance per currency.

    Finance and audit see every organization. A trader sees only the orders of the selected organization (FR-131, SEC-01).
    """
    rows = [] if not a.is_staff and a.org_id is None else await CATALOGUE["JOURNAL"].build(Run(a.db, None, clock.now(), None if a.is_staff else a.org_id))
    totals: dict[str, dict[str, Decimal]] = {}
    for r in rows:
        t = totals.setdefault(r["currency"], {"debit": Decimal(0), "credit": Decimal(0)})
        t["debit"] += r["debit"] or 0
        t["credit"] += r["credit"] or 0
    out = [{"currency": c, **jsonable(t), "balanced": t["debit"] == t["credit"]} for c, t in sorted(totals.items())]
    entries = [
        {"ref": r["document"], "order": r["order"], "date": jsonable(r["at_time"]), "description": r["event"], "account": r["account"], "account_name": r["name"],
         "debit": jsonable(r["debit"]), "credit": jsonable(r["credit"]), "currency": r["currency"]}
        for r in reversed(rows[-JOURNAL_ROWS:])
    ]
    return ok({"entries": entries, "totals": out, "balanced": all(t["balanced"] for t in out), "entry_count": len(rows)})
