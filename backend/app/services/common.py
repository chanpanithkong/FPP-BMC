from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, Optional
import re
import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.memo import remember
from app.models.auth import AuditLog, DocumentSequence, SystemSetting


async def get_system_settings(db: AsyncSession) -> SystemSetting:
    res = await db.execute(select(SystemSetting).limit(1))
    setting = res.scalar_one_or_none()
    if setting is None:
        setting = SystemSetting()
        db.add(setting)
        await db.flush()
    return setting


async def next_document_number(
    db: AsyncSession,
    doc_type: str,
    prefix: Optional[str] = None,
    with_year: bool = True,
    pad: int = 5,
) -> str:
    """Generate sequential, gapless business document numbers e.g. WO-2026-00001 or CUST-00001."""
    year = datetime.now(timezone.utc).year
    seq_year = year if with_year else 0

    stmt = select(DocumentSequence).where(
        DocumentSequence.doc_type == doc_type,
        DocumentSequence.year == seq_year,
    )
    try:
        stmt_locked = stmt.with_for_update()
        res = await db.execute(stmt_locked)
    except Exception:
        res = await db.execute(stmt)

    seq = res.scalar_one_or_none()
    if seq is None:
        seq = DocumentSequence(doc_type=doc_type, year=seq_year, last_number=1)
        db.add(seq)
        await db.flush()
        num = 1
    else:
        seq.last_number += 1
        num = seq.last_number
        await db.flush()

    pfx = prefix or doc_type
    if with_year:
        return f"{pfx}-{year}-{num:0{pad}d}"
    return f"{pfx}-{num:0{pad}d}"


async def record_audit_log(
    db: AsyncSession,
    *,
    user_id: Optional[uuid.UUID],
    role_code: Optional[str],
    client_ip: Optional[str],
    endpoint: Optional[str],
    action: str,
    entity_type: str,
    entity_id: Optional[str],
    old_values: Optional[Dict[str, Any]] = None,
    new_values: Optional[Dict[str, Any]] = None,
    reason: Optional[str] = None,
    outcome: str = "SUCCESS",
    correlation_ref: Optional[str] = None,
) -> AuditLog:
    """FR-010, BR-010, SEC-006: Append-only immutable audit trail."""
    entry = AuditLog(
        user_id=user_id,
        role_code=role_code,
        client_ip=client_ip,
        endpoint=endpoint,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        old_values=_json_safe(old_values),
        new_values=_json_safe(new_values),
        reason=reason,
        outcome=outcome,
        correlation_ref=correlation_ref,
    )
    db.add(entry)
    await db.flush()
    return entry


_SECRET_KEYS = re.compile(r"password|secret|token|otp|init_data|signature$|release_code", re.I)


def _json_safe(val: Any) -> Any:
    """FR-132: credentials never reach the audit log, whatever a caller passes."""
    if val is None:
        return None
    if isinstance(val, dict):
        return {str(k): "[removed]" if _SECRET_KEYS.search(str(k)) and v is not None else _json_safe(v) for k, v in val.items()}
    if isinstance(val, list):
        return [_json_safe(v) for v in val]
    if isinstance(val, Decimal):
        return str(val)
    if isinstance(val, (uuid.UUID, datetime)):
        return str(val)
    return val


# ----------------------------------------------------------------------------- list helpers
async def paginate(db: AsyncSession, stmt, page: int = 1, page_size: int = 25, max_page_size: int = 100):
    """Server-side pagination for list endpoints. Returns (rows, total, page, page_size).

    Usage in a router:
        rows, total, page, page_size = await paginate(db, stmt, page, page_size)
        return ok([serialize(r) for r in rows], page=page, page_size=page_size, total=total)
    """
    from sqlalchemy import func

    page = max(1, int(page or 1))
    page_size = max(1, min(int(page_size or 25), max_page_size))
    rows = (await db.execute(stmt.offset((page - 1) * page_size).limit(page_size))).scalars().all()
    if len(rows) < page_size and (rows or page == 1):
        return rows, (page - 1) * page_size + len(rows), page, page_size  # the last page tells the total

    async def count() -> int:
        return int((await db.execute(select(func.count()).select_from(stmt.order_by(None).subquery()))).scalar() or 0)

    # The key holds the whole statement with its values, the caller's scope included. Small totals are always counted fresh.
    c = stmt.order_by(None).compile()
    total = await remember(("count", str(c), repr(sorted(c.params.items()))), count, keep=lambda n: n > 1000)
    return rows, total, page, page_size


def apply_sort(stmt, model, sort: Optional[str], allowed: tuple[str, ...], default: str = "-created_at"):
    """`sort` like "name_en" or "-created_at"; only columns in `allowed` are accepted."""
    key = (sort or default).strip()
    desc = key.startswith("-")
    col = key.lstrip("-")
    if col not in allowed:
        col, desc = default.lstrip("-"), default.startswith("-")
    column = getattr(model, col)
    return stmt.order_by(column.desc() if desc else column.asc())


# ----------------------------------------------------------------------------- state machines
def assert_transition(transitions: Dict[str, list[str]], current: str, target: str, entity: str = "Record") -> None:
    """Enforce an SRS 'Allowed transitions' table. Raises 409 INVALID_STATE otherwise (SRS Appendix H).

    Example:
        PO_TRANSITIONS = {"DRAFT": ["PENDING_APPROVAL", "CANCELLED"], "PENDING_APPROVAL": ["APPROVED", "REJECTED"]}
        assert_transition(PO_TRANSITIONS, po.status, "APPROVED", "Purchase order")
    """
    from app.core.exceptions import conflict

    if target not in transitions.get(current, []):
        raise conflict(
            "INVALID_STATE",
            f"{entity} cannot move from {current} to {target}",
            f"{entity} មិនអាចប្តូរពី {current} ទៅ {target} បានទេ",
            {"current": current, "target": target, "allowed": transitions.get(current, [])},
        )


def assert_not_self_approval(created_by: Optional[uuid.UUID], approver_id: uuid.UUID) -> None:
    """Segregation of duties: the creator of a document may not approve it."""
    from app.core.exceptions import forbidden

    if created_by is not None and created_by == approver_id:
        raise forbidden("You cannot approve a record you created (segregation of duties)")
