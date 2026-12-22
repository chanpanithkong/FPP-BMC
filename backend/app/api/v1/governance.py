"""M16 Analytics and governance: reports, audits, partner events, exports."""
from datetime import date, datetime, time, timedelta
from typing import Any, Optional, Sequence
import csv
import hashlib
import hmac
import io
import json
import uuid

from fastapi import APIRouter, Response
from pydantic import Field
from sqlalchemy import false, or_, select

from app.api.v1.farming import Empty
from app.core import clock
from app.core.act import Act, allow, invalid
from app.core.config import get_settings
from app.core.exceptions import AppException, conflict, forbidden
from app.models.access import Organization
from app.models.auth import AuditLog
from app.models.finance import Payment
from app.models.oversight import Export, PartnerEvent, ReconciliationException, Report
from app.schemas.common import ok
from app.services import alerts, finance_service, reconcile
from app.services.common import get_system_settings
from app.services.export_service import render_document_pdf, render_excel_workbook
from app.services.reports import CATALOGUE, Run, totals
from app.services.resource import Body, Reason, Resource, add_labels, jsonable, serialize
from app.services.storage_service import load_object, store_object

router = APIRouter()
AUDITORS = ("SUPER_ADMIN", "MARKETPLACE_AUDITOR", "PLATFORM_ADMINISTRATOR")
EVENT_READERS = ("SUPER_ADMIN", "MARKETPLACE_AUDITOR", "FINANCE_OFFICER", "SERVICE_WORKER")
PUBLIC_CODES = [k for k, r in CATALOGUE.items() if r.public]


# ================================================================ reports
def report_scope(a: Act):
    """FR-131: own runs, runs for your organization, and market reports without private data."""
    if a.cu.role_code in AUDITORS:
        return None
    w = [Report.owner_id == a.cu.id, (Report.report_code.in_(PUBLIC_CODES)) & Report.organization_id.is_(None)]
    if a.org_id:
        w.append(Report.organization_id == a.org_id)
    return or_(*w)


async def report_view(a: Act, rows: Sequence[Report]) -> list[dict[str, Any]]:
    alone = len(rows) == 1
    return await add_labels(a.db, [{**serialize(r, () if alone else ("rows", "columns")), "row_count": len(r.rows), "scope": "ORGANIZATION" if r.organization_id else "MARKET"} for r in rows])


reports = Resource(router, "/reports", Report, "governance", ("API-GOV-001", "API-GOV-002", "API-GOV-005"), report_scope, report_view,
                   search=(Report.title, Report.report_code), filters=("report_code", "organization_id", "owner_id"), sort=("cutoff", "report_code"))


class RunReport(Body):
    report_code: str = Field(pattern="^[A-Z0-9-]{3,20}$")
    start: Optional[date] = None
    end: Optional[date] = Field(default=None, description="Business date of the cutoff (Phnom Penh). Empty: now")
    organization_id: Optional[uuid.UUID] = None
    crop_id: Optional[uuid.UUID] = None


class Format(Body):
    format: str = Field(default="CSV", pattern="^(CSV|PDF|XLSX)$")


def may_run(a: Act, code: str) -> bool:
    return a.cu.has_permission("governance", "manage") and a.cu.has_permission(CATALOGUE[code].module, "view")


@router.get("/workspace/report-catalogue", tags=["workspace"])
async def catalogue(a: Act = allow("governance", "view")):
    """What the caller may run."""
    return ok([{"id": k, "code": k, "title": r.title, "columns": [c[1] for c in r.columns], "public": r.public} for k, r in CATALOGUE.items() if may_run(a, k)])


@router.post("/reports/run", tags=["reports"])
async def run_report(body: RunReport, a: Act = allow("governance", "manage")):
    """API-GOV-004 / FR-130: stores the rows with their cutoff. Later changes do not touch a saved report."""
    r = CATALOGUE.get(body.report_code)
    if r is None:
        raise invalid("UNKNOWN_REPORT", "This report does not exist", "របាយការណ៍នេះមិនមានទេ")
    if not may_run(a, body.report_code):
        raise forbidden(f"This report needs access to {r.module}")
    now = clock.now()
    cutoff = min(now, datetime.combine(body.end + timedelta(days=1), time.min, tzinfo=clock.LOCAL_TZ) - timedelta(microseconds=1)) if body.end else now
    if body.start and body.start > cutoff.astimezone(clock.LOCAL_TZ).date():
        raise invalid("INVALID_WINDOW", "The start is after the cutoff", "ថ្ងៃចាប់ផ្តើមស្ថិតនៅក្រោយថ្ងៃកំណត់")
    if body.organization_id:
        await a.find(Organization, body.organization_id)
    rows = await r.build(Run(a.db, body.start, cutoff, body.organization_id, body.crop_id))
    x = Report(owner_id=a.cu.id, organization_id=body.organization_id, report_code=body.report_code, title=r.title, filters=jsonable(body.model_dump(exclude={"report_code"}, exclude_none=True)), cutoff=cutoff,
               columns=[{"key": k, "label": label, "type": kind} for k, label, kind in r.columns], rows=jsonable(rows), totals=jsonable(totals(r, rows)), created_by=a.cu.id)
    a.db.add(x)
    return await reports.done(a, x, "RUN", report=x.report_code, cutoff=jsonable(cutoff), row_count=len(rows))


@router.post("/reports/{id}/export", tags=["reports"])
async def export_report(id: uuid.UUID, body: Format, a: Act = allow("governance", "manage")):
    """API-GOV-003 / FR-131"""
    x = await _export(a, await reports.visible(a, id), body.format)
    return await exports.done(a, x, "GENERATE", format=x.format, checksum=x.checksum)


# ================================================================ exports
def _cell(kind: str, v: Any) -> str:
    """Local time for people, plain numbers for spreadsheets."""
    if v is None or v == "":
        return ""
    if kind == "datetime":
        return datetime.fromisoformat(str(v).replace("Z", "+00:00")).astimezone(clock.LOCAL_TZ).strftime("%Y-%m-%d %H:%M")
    return str(v)


def _safe_csv(v: str, kind: str) -> str:
    """A text cell that starts like a formula must not run in a spreadsheet."""
    return f"'{v}" if kind == "text" and v[:1] in ("=", "+", "-", "@", "\t", "\r") else v


async def _export(a: Act, r: Report, fmt: str) -> Export:
    """FR-136: made from the stored rows only. The file is private, checksummed and short-lived (SEC-22)."""
    cols, cfg = r.columns, await get_system_settings(a.db)
    table = [[_cell(c["type"], row.get(c["key"])) for c in cols] for row in r.rows]
    until = r.cutoff.astimezone(clock.LOCAL_TZ).strftime("%Y-%m-%d %H:%M")
    if fmt == "CSV":
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\r\n")
        w.writerow([c["label"] for c in cols])
        w.writerows([[_safe_csv(v, c["type"]) for v, c in zip(line, cols)] for line in table])
        w.writerow([])
        w.writerows([[k, v] for k, v in r.totals.items()])
        w.writerow(["Cutoff (Phnom Penh)", until])
        data, ctype = buf.getvalue().encode("utf-8-sig"), "text/csv; charset=utf-8"  # the mark lets Excel show Khmer
    elif fmt == "PDF":
        data, ctype = bytes(render_document_pdf(
            title=r.title.upper(), subtitle=f"{r.report_code} · cutoff {until}", org_name=cfg.org_name_en, org_info=cfg.address, meta_lines=[(k.replace("_", " ").title(), str(v)) for k, v in r.filters.items() if not k.endswith("_id")],
            headers=[c["label"] for c in cols], rows=table, totals=[(k, "-" if v is None else str(v)) for k, v in r.totals.items()], footer_note="Confidential. Made from the saved report.")), "application/pdf"
    else:
        values = [[float(v) if v and c["type"] in ("kg", "money", "number", "percent") else v for v, c in zip(line, cols)] for line in table]
        data, ctype = render_excel_workbook(sheet_title=r.report_code, headers=[c["label"] for c in cols], rows=values), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    key = f"exports/{uuid.uuid4().hex}.{fmt.lower()}"
    x = Export(report_id=r.id, format=fmt, checksum=hashlib.sha256(data).hexdigest(), artifact_ref=key, storage_backend=await store_object(key, data, ctype), expires_at=clock.now() + timedelta(minutes=get_settings().EXPORT_TTL_MINUTES), requested_by=a.cu.id, created_by=a.cu.id)
    a.db.add(x)
    await a.db.flush()
    (await a.lock(Report, r.id)).output_ref = f"export:{x.id}"
    return x


def export_scope(a: Act):
    """Never wider than the report behind the file."""
    w = report_scope(a)
    return None if w is None else Export.report_id.in_(select(Report.id).where(w))


async def export_view(a: Act, rows: Sequence[Export]) -> list[dict[str, Any]]:
    now = clock.now()
    return await add_labels(a.db, [{**serialize(x, ("artifact_ref", "storage_backend")), "state": "REVOKED" if x.revoked_at else "EXPIRED" if x.expires_at <= now else "READY", "is_mine": x.requested_by == a.cu.id} for x in rows])


exports = Resource(router, "/exports", Export, "governance", ("API-GOV-014", "API-GOV-015", "API-GOV-018"), export_scope, export_view, search=(Export.checksum,), filters=("report_id", "format", "requested_by"), sort=("expires_at",))


class ExportNew(Format):
    report_id: uuid.UUID


class Reasoned(Body):
    reason: Reason


@router.post("/exports/generate", tags=["exports"])
async def generate_export(body: ExportNew, a: Act = allow("governance", "manage")):
    """API-GOV-017 / FR-136"""
    x = await _export(a, await reports.visible(a, body.report_id), body.format)
    return await exports.done(a, x, "GENERATE", format=x.format, checksum=x.checksum)


@router.post("/exports/{id}/revoke", tags=["exports"])
async def revoke_export(id: uuid.UUID, body: Reasoned, a: Act = allow("governance", "manage")):
    """API-GOV-016 / FR-137"""
    x = await exports.lock(a, id)
    if x.requested_by != a.cu.id and a.cu.role_code not in AUDITORS:
        raise forbidden("Only the requester or an auditor may revoke an export")
    if x.revoked_at:
        raise conflict("INVALID_STATE", "The export is already revoked", "ឯកសារនេះត្រូវបានដកហូតរួចហើយ")
    x.revoked_at, x.revoke_reason = clock.now(), body.reason
    return await exports.done(a, x, "REVOKE", reason=body.reason)


@router.get("/exports/{id}/download", tags=["exports"])
async def download_export(id: uuid.UUID, a: Act = allow("governance", "view")):
    """FR-137: authority, expiry and integrity are checked on every retrieval. There is no link that works by itself."""
    x = await exports.visible(a, id)
    if x.revoked_at or x.expires_at <= clock.now():
        raise AppException(410, "EXPORT_EXPIRED", "This file is no longer available. Export the report again.", "ឯកសារនេះលែងមានទៀតហើយ។ សូមនាំចេញរបាយការណ៍ម្តងទៀត។")
    data = await load_object(x.artifact_ref, x.storage_backend)
    if data is None or hashlib.sha256(data).hexdigest() != x.checksum:
        raise AppException(410, "EXPORT_EXPIRED", "This file is damaged or missing. Export the report again.", "ឯកសារនេះខូច ឬបាត់។ សូមនាំចេញម្តងទៀត។")
    r = await a.find(Report, x.report_id)
    await a.audit("DOWNLOAD", x, format=x.format)
    await a.db.commit()
    ctype = {"CSV": "text/csv; charset=utf-8", "PDF": "application/pdf", "XLSX": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}[x.format]
    name = f"{r.report_code}-{r.cutoff.astimezone(clock.LOCAL_TZ):%Y%m%d}.{x.format.lower()}"
    return Response(data, media_type=ctype, headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "private, no-store"})


# ================================================================ audits
def audit_scope(a: Act):
    return None if a.cu.role_code in AUDITORS else AuditLog.user_id == a.cu.id


async def audit_view(a: Act, rows: Sequence[AuditLog]) -> list[dict[str, Any]]:
    out = []
    for x in rows:
        out.append({"id": str(x.id), "actor_id": str(x.user_id) if x.user_id else None, "role_code": x.role_code, "action": x.action, "object_ref": f"{x.entity_type}:{x.entity_id}" if x.entity_id else x.entity_type, "entity_type": x.entity_type,
                    "outcome": x.outcome, "at_time": jsonable(x.created_at), "correlation_ref": x.correlation_ref, "reason": x.reason, "old_values": x.old_values, "new_values": x.new_values})
    return await add_labels(a.db, out)


audits = Resource(router, "/audits", AuditLog, "governance", ("API-GOV-006", "API-GOV-007", ""), audit_scope, audit_view, search=(AuditLog.entity_id, AuditLog.action, AuditLog.reason, AuditLog.correlation_ref),
                  filters=("entity_type", "entity_id", "action", "user_id", "outcome", "correlation_ref"))


class AuditNew(Body):
    action: str = Field(pattern="^(OVERRIDE|RESTRICTED_APPROVAL|EXCEPTION|REVIEW_NOTE)$")
    object_ref: str = Field(min_length=3, max_length=110, pattern=r"^[A-Za-z]{2,40}:\S+$", description="Type and id, for example SupplyPool:<id>")
    reason: Reason
    previous_ref: Optional[str] = Field(default=None, max_length=200)


@router.post("/audits/record", tags=["audits"])
async def record_audit(body: AuditNew, a: Act = allow("governance", "manage")):
    """API-GOV-009 / FR-132: the justification of an override, next to the automatic trail. Nobody can edit or delete it."""
    from app.core.deps import get_client_ip
    from app.services.common import record_audit_log

    kind, ref = body.object_ref.split(":", 1)
    x = await record_audit_log(a.db, user_id=a.cu.id, role_code=a.cu.role_code, client_ip=get_client_ip(a.request), endpoint="POST /audits/record", action=body.action, entity_type=kind, entity_id=ref[:64], old_values={"previous_ref": body.previous_ref} if body.previous_ref else None, reason=body.reason, correlation_ref=a.operation_key)
    await a.db.commit()
    return ok(await audits.one(a, x))


@router.post("/audits/{id}/export", tags=["audits"])
async def export_audit(id: uuid.UUID, body: Format, a: Act = allow("governance", "manage")):
    """API-GOV-008 / FR-133: the trail of one record as a file. It copies; it never moves or deletes."""
    x = await audits.visible(a, id)
    w = audit_scope(a)
    trail = (await a.db.execute(select(AuditLog).where(AuditLog.entity_type == x.entity_type, AuditLog.entity_id == x.entity_id, *([] if w is None else [w])).order_by(AuditLog.created_at))).scalars().all()
    cols = [("at_time", "Time", "datetime"), ("actor_label", "Person", "text"), ("role_code", "Role", "text"), ("action", "Action", "text"), ("outcome", "Outcome", "text"), ("reason", "Reason", "text"), ("correlation_ref", "Operation", "text")]
    r = Report(owner_id=a.cu.id, report_code="AUDIT", title=f"Audit trail of {x.entity_type}", filters={"object": f"{x.entity_type}:{x.entity_id}"}, cutoff=clock.now(), columns=[{"key": k, "label": n, "type": t} for k, n, t in cols],
               rows=[{k: d.get(k) for k, _, _ in cols} for d in await audit_view(a, trail)], totals={"rows": len(trail)}, created_by=a.cu.id)
    a.db.add(r)
    await a.db.flush()
    e = await _export(a, r, body.format)
    return await exports.done(a, e, "GENERATE", format=e.format, checksum=e.checksum, object=f"{x.entity_type}:{x.entity_id}")


# ================================================================ partner events
def event_scope(a: Act):
    return None if a.cu.role_code in EVENT_READERS else false()


events = Resource(router, "/events", PartnerEvent, "governance", ("API-GOV-010", "API-GOV-011", ""), event_scope, search=(PartnerEvent.event_ref, PartnerEvent.transaction_ref), filters=("result", "source"), sort=("received_at",), default_sort="-received_at")


class PartnerPayment(Body):
    external_ref: str = Field(min_length=3, max_length=80)
    transfer_ref: str = Field(min_length=3, max_length=120)
    receiver_ref: str = Field(min_length=3, max_length=120)
    amount: str = Field(pattern=r"^\d{1,14}(\.\d{1,4})?$")
    currency: str = Field(pattern="^(USD|KHR)$")


class Ingest(Body):
    source: str = Field(min_length=2, max_length=30, pattern="^[A-Z0-9_-]+$")
    event_ref: str = Field(min_length=3, max_length=120)
    payload: PartnerPayment
    signature: str = Field(min_length=10, max_length=128)


def canonical(source: str, event_ref: str, payload: dict[str, Any]) -> bytes:
    return json.dumps({"source": source, "event_ref": event_ref, "payload": payload}, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


@router.post("/events/ingest", tags=["events"])
async def ingest_event(body: Ingest, a: Act = allow("governance", "manage")):
    """API-GOV-013 / FR-134 / FR-135: signature first, then duplicates, then money."""
    secret = get_settings().PAYMENT_WEBHOOK_SECRET
    if a.cu.role_code not in EVENT_READERS:
        raise forbidden()
    if not secret:
        raise AppException(503, "PARTNER_UNAVAILABLE", "No payment partner is connected", "មិនមានដៃគូទូទាត់ត្រូវបានភ្ជាប់ទេ")
    payload = body.payload.model_dump()
    payload["transfer_ref"] = payload["transfer_ref"].strip().upper()
    raw = canonical(body.source, body.event_ref, body.payload.model_dump())
    digest = hashlib.sha256(raw).hexdigest()
    event_id = uuid.uuid4()
    paid: Optional[Payment] = None
    if not hmac.compare_digest(hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest(), body.signature.lower()):
        # Kept as evidence under its own digest, so it can never block the genuine event.
        result, digest = "UNVERIFIED", hashlib.sha256(raw + body.signature.encode() + event_id.bytes).hexdigest()
    else:
        known = (await a.db.execute(select(PartnerEvent).where(PartnerEvent.source == body.source, PartnerEvent.event_ref == body.event_ref, PartnerEvent.result != "UNVERIFIED"))).scalars().all()
        same = next((e for e in known if e.digest == digest), None)
        if same is not None:
            return ok({**await events.one(a, same), "duplicate": True})
        result, paid = ("CONFLICT", None) if known else await finance_service.partner_receipt(a, body.source, payload, event_id)
    e = PartnerEvent(id=event_id, source=body.source, event_ref=body.event_ref, digest=digest, payload=payload, received_at=clock.now(), result=result, transaction_ref=paid.transfer_ref if paid else None, created_by=a.cu.id)
    a.db.add(e)
    await a.db.flush()
    if result not in ("APPLIED", "DUPLICATE"):
        await alerts.queue(a.db, await alerts.role_users(a.db, "FINANCE_OFFICER"), kind="PARTNER_EVENT", title=f"Payment event {e.event_ref}: {result.lower()}", message=f"{payload['amount']} {payload['currency']}, reference {payload['transfer_ref']}", href=f"/gov/events?open={e.id}", entity=e, key=f"event:{e.id}")
    return await events.done(a, e, "INGEST", result=result, extra={"duplicate": False})


@router.post("/events/{id}/replay", tags=["events"])
async def replay_event(id: uuid.UUID, body: Empty, a: Act = allow("governance", "manage")):
    """API-GOV-012: tries a genuine event again after its cause was fixed. An applied event never posts twice."""
    e = await events.lock(a, id)
    if e.result in ("UNVERIFIED", "CONFLICT"):
        raise conflict("INVALID_STATE", "This event needs a manual review and cannot be replayed", "ព្រឹត្តិការណ៍នេះត្រូវការការពិនិត្យដោយដៃ", {"current": e.result})
    result, _ = await finance_service.partner_receipt(a, e.source, e.payload, e.id)
    if e.replayed_at is None and result != "UNMATCHED":
        e.replayed_at, e.replay_result = clock.now(), result
    return await events.done(a, e, "REPLAY", result=result, reason=body.note, extra={"replayed": result})


# ================================================================ reconciliation
async def reconciliation_view(a: Act, rows: Sequence[ReconciliationException]) -> list[dict[str, Any]]:
    return await add_labels(a.db, [{**serialize(x), "state": reconcile.state_of(x), "difference": jsonable(x.actual - x.expected)} for x in rows])


reconciliations = Resource(router, "/reconciliations", ReconciliationException, "governance", ("", "", ""), lambda a: None if a.cu.role_code in (*AUDITORS, "FINANCE_OFFICER") else false(), reconciliation_view,
                           search=(ReconciliationException.source_no, ReconciliationException.detail), filters=("kind",), sort=("found_at", "kind"), default_sort="-found_at")


class Resolution(Body):
    resolution: Reason


@router.post("/reconciliations/{id}/resolve", tags=["reconciliations"])
async def resolve_exception(id: uuid.UUID, body: Resolution, a: Act = allow("governance", "view")):
    """SRS 10.3.1: records the independent review. It changes no stock and no money; corrections use their own commands."""
    if a.cu.role_code not in ("SUPER_ADMIN", "PLATFORM_ADMINISTRATOR", "FINANCE_OFFICER"):
        raise forbidden("Only finance or an administrator closes a difference")
    x = await reconciliations.lock(a, id)
    if x.resolved_at is not None:
        raise conflict("INVALID_STATE", "This difference is already closed", "ភាពខុសគ្នានេះបានបិទរួចហើយ")
    x.resolved_at, x.resolved_by, x.resolution = clock.now(), a.cu.id, body.resolution
    return await reconciliations.done(a, x, "RESOLVE", reason=body.resolution)


__all__ = ["router"]
