"""Request context for marketplace commands: user + selected organization + session.

Usage in a router:
    async def publish(id: UUID, a: Act = allow("listings", "manage")): ...

Module grants are ceilings (SRS 16.3). Every command then narrows them by organization,
ownership, mandate dates and record state with the helpers below.
"""
from typing import Any, Optional, Type, TypeVar
import uuid

from fastapi import Depends, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import CurrentUser, get_client_ip, require_permission
from app.core.exceptions import AppException
from app.services.common import record_audit_log

T = TypeVar("T")


def unavailable() -> AppException:
    """Neutral answer for missing and inaccessible ids (SRS 18)."""
    return AppException(404, "RESOURCE_UNAVAILABLE", "This record is not available", "កំណត់ត្រានេះមិនអាចប្រើបានទេ")


def mandate_invalid(message: str, message_km: Optional[str] = None) -> AppException:
    return AppException(403, "MANDATE_INVALID", message, message_km or "អង្គភាពដែលបានជ្រើសរើសមិនមានសិទ្ធិធ្វើសកម្មភាពនេះទេ")


def invalid(code: str, message: str, message_km: Optional[str] = None, details: Any = None) -> AppException:
    return AppException(422, code, message, message_km, details)


def check_version(row: Any, row_version: Optional[int]) -> None:
    if row_version is not None and row.row_version != row_version:
        raise AppException(
            412,
            "VERSION_CHANGED",
            "This record changed since you opened it. Reload and compare before saving.",
            "កំណត់ត្រានេះបានផ្លាស់ប្តូរ។ សូមផ្ទុកឡើងវិញមុនពេលរក្សាទុក។",
            {"current_version": row.row_version},
        )


class Act:
    def __init__(self, request: Request, cu: CurrentUser, db: AsyncSession):
        self.request = request
        self.cu = cu
        self.db = db

    # ------------------------------------------------------------------ who
    @property
    def org_id(self) -> Optional[uuid.UUID]:
        return self.cu.org_id

    @property
    def is_staff(self) -> bool:
        return self.cu.is_staff

    @property
    def operation_key(self) -> str:
        return (self.request.headers.get("Idempotency-Key") or uuid.uuid4().hex)[:120]

    def require_org(self) -> uuid.UUID:
        if self.cu.org_id is None:
            raise mandate_invalid("Select an organization where you hold an active membership")
        return self.cu.org_id

    def party(self, *org_ids: Optional[uuid.UUID], message: str = "Your organization is not a party to this record") -> uuid.UUID:
        """Binding actions need a real membership, also for administrators (SRS 16.4)."""
        mine = self.require_org()
        if mine not in org_ids:
            raise mandate_invalid(message)
        return mine

    def trader(self) -> uuid.UUID:
        """FR-001 / FR-004: verified identity and an organization that is open for new trade."""
        mine = self.require_org()
        if self.cu.user.verified_at is None:
            raise AppException(403, "IDENTITY_UNVERIFIED", "Verify your phone before trading", "សូមផ្ទៀងផ្ទាត់លេខទូរស័ព្ទមុនពេលធ្វើជំនួញ")
        if not self.cu.org.active:
            raise AppException(403, "ORGANIZATION_SUSPENDED", "This organization cannot start new trades", "អង្គភាពនេះមិនអាចចាប់ផ្តើមជំនួញថ្មីបានទេ")
        return mine

    # ------------------------------------------------------------------ rows
    async def find(self, model: Type[T], id: Any, *where: Any) -> T:
        """Load one row or answer with the neutral 404."""
        row = (await self.db.execute(select(model).where(model.id == id, *where))).scalar_one_or_none()
        if row is None:
            raise unavailable()
        return row

    async def lock(self, model: Type[T], id: Any, *where: Any) -> T:
        """Load the current row and lock it until commit (row lock on PostgreSQL)."""
        await self.db.flush()
        stmt = select(model).where(model.id == id, *where).with_for_update().execution_options(populate_existing=True)
        row = (await self.db.execute(stmt)).scalar_one_or_none()
        if row is None:
            raise unavailable()
        return row

    async def audit(self, action: str, row: Any, *, reason: Optional[str] = None, old: Optional[dict] = None, **new: Any) -> None:
        if hasattr(row, "updated_by"):
            row.updated_by = self.cu.id
        await self.db.flush()
        if getattr(row, "status", None) is not None:
            new.setdefault("status", row.status)
        await record_audit_log(
            self.db,
            user_id=self.cu.id,
            role_code=self.cu.role_code,
            client_ip=get_client_ip(self.request),
            endpoint=f"{self.request.method} {self.request.url.path}"[:200],
            action=action,
            entity_type=type(row).__name__,
            entity_id=str(row.id),
            old_values=old,
            new_values=new or None,
            reason=reason,
            correlation_ref=self.operation_key,
        )


def allow(module: str, action: str) -> Any:
    """Dependency: permission check + command context."""
    checker = require_permission(module, action)

    async def _dep(request: Request, cu: CurrentUser = Depends(checker), db: AsyncSession = Depends(get_db)) -> Act:
        return Act(request, cu, db)

    return Depends(_dep)
