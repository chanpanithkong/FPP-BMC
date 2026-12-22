"""PostgreSQL row-level security (SRS 12.3): a second lock behind the organization checks in the API.

The requests of traders run as role `kf_trader`, with their organization and user set for the current transaction only. The policies
below then hide the money, contract, identity and exact-location rows of other organizations, even if a query forgets its filter.
Staff requests, background jobs and migrations keep the login role. On SQLite nothing happens.
"""
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator, Optional
import uuid

from sqlalchemy import event, text
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import Base
from app.models.kf_base import LedgerMixin

ROLE = "kf_trader"
KEY = "row_scope"

_ORG = "(SELECT nullif(current_setting('kf.org', true), '')::uuid)"
_USER = "(SELECT nullif(current_setting('kf.user', true), '')::uuid)"
_PARTY = f"EXISTS (SELECT 1 FROM orders o WHERE o.id = {{t}}.order_id AND (o.buyer_id = {_ORG} OR o.seller_id = {_ORG}))"
_CARRIED = f"EXISTS (SELECT 1 FROM shipments s JOIN cargo c ON c.shipment_id = s.id JOIN lots l ON l.id = c.lot_id JOIN seasons n ON n.id = l.season_id WHERE n.farm_id = locations.farm_id AND s.carrier_id = {_USER})"

RULES: dict[str, str] = {
    **{t: _PARTY.format(t=t) for t in ("agreements", "intents", "payments", "invoices", "refunds")},
    "acceptances": "EXISTS (SELECT 1 FROM agreements g WHERE g.id = acceptances.agreement_id)",
    "amendments": "EXISTS (SELECT 1 FROM agreements g WHERE g.id = amendments.agreement_id)",
    "verifications": f"organization_id = {_ORG}",
    "locations": f"""EXISTS (SELECT 1 FROM farms f WHERE f.id = locations.farm_id AND f.organization_id = {_ORG})
        OR EXISTS (SELECT 1 FROM mandates m WHERE m.farm_id = locations.farm_id AND m.agent_id = {_ORG})
        OR EXISTS (SELECT 1 FROM reservations r JOIN supply_pools p ON p.id = r.pool_id JOIN seasons n ON n.id = p.season_id WHERE n.farm_id = locations.farm_id AND r.buyer_id = {_ORG})
        OR {_CARRIED}""",
}


def _ledgers() -> list[str]:
    """Tables whose rows never change (SEC-27)."""
    fixed = [m.class_.__tablename__ for m in Base.registry.mappers if issubclass(m.class_, LedgerMixin) and not m.class_.__stamps__]
    return sorted({*fixed, "audit_logs"})


def install(conn: Connection) -> None:
    """Creates the role, the grants and the policies. Safe to repeat; needs a login role that may create roles."""
    if conn.dialect.name != "postgresql":
        return
    run = conn.exec_driver_sql
    # The role belongs to the whole server, so two databases may try to create it together.
    run(f"DO $$ BEGIN CREATE ROLE {ROLE} NOLOGIN; EXCEPTION WHEN duplicate_object OR unique_violation THEN NULL; END $$")
    run("SELECT pg_advisory_xact_lock(7213)")
    run(f"DO $$ BEGIN IF NOT pg_has_role(current_user, '{ROLE}', 'MEMBER') THEN EXECUTE format('GRANT {ROLE} TO %I', current_user); END IF; END $$")
    run(f"GRANT USAGE ON SCHEMA public TO {ROLE}")
    run(f"GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {ROLE}")
    run(f"GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {ROLE}")
    run(f"ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO {ROLE}")
    run(f"ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO {ROLE}")
    for t in _ledgers():
        run(f"REVOKE UPDATE, DELETE ON {t} FROM {ROLE}")
    for t, rule in RULES.items():
        run(f"ALTER TABLE {t} ENABLE ROW LEVEL SECURITY")
        run(f"DROP POLICY IF EXISTS trade_parties ON {t}")
        run(f"CREATE POLICY trade_parties ON {t} USING ({rule}) WITH CHECK ({rule})")


def uninstall(conn: Connection) -> None:
    """A table cannot be dropped while a policy reads it."""
    if conn.dialect.name != "postgresql":
        return
    for t in RULES:
        if conn.exec_driver_sql(f"SELECT to_regclass('public.{t}')").scalar():
            conn.exec_driver_sql(f"DROP POLICY IF EXISTS trade_parties ON {t}")
            conn.exec_driver_sql(f"ALTER TABLE {t} DISABLE ROW LEVEL SECURITY")


@event.listens_for(Base.metadata, "before_drop")
def _before_drop(_target: Any, connection: Connection, **_: Any) -> None:
    uninstall(connection)


@event.listens_for(Base.metadata, "after_create")
def _after_create(_target: Any, connection: Connection, **_: Any) -> None:
    install(connection)


_SCOPE = text("SELECT set_config('kf.org', :org, true), set_config('kf.user', :user, true), set_config('role', :role, true)")


@event.listens_for(Session, "after_begin")
def _scope_transaction(session: Session, _transaction: Any, connection: Connection) -> None:
    """The settings end with each transaction, so a pooled connection never carries them to the next request."""
    scope = session.info.get(KEY)
    if scope:
        connection.execute(_SCOPE, scope)


async def restrict(db: AsyncSession, org_id: Optional[uuid.UUID], user_id: uuid.UUID) -> None:
    if db.get_bind().dialect.name != "postgresql" or not get_settings().ROW_SECURITY:
        return
    db.info[KEY] = {"org": str(org_id or ""), "user": str(user_id), "role": ROLE}
    if db.in_transaction():
        await db.execute(_SCOPE, db.info[KEY])


@asynccontextmanager
async def unrestricted(db: AsyncSession) -> AsyncIterator[None]:
    """For the few steps that must see or create something beyond the caller's organization."""
    scope = db.info.pop(KEY, None)
    if scope is None:
        yield
        return
    await db.flush()
    await db.execute(text("SELECT set_config('role', 'none', true)"))
    try:
        yield
    finally:
        db.info[KEY] = scope
        if db.is_active:
            await db.execute(_SCOPE, scope)
