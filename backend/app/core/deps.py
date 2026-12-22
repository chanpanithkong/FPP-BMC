from typing import Any, Callable, Dict, Optional
import uuid
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core import clock
from app.core.config import get_settings
from app.core.exceptions import AppException, forbidden, unauthorized
from app.core.limits import limit
from app.core.rbac import MEMBERSHIP_ROLES, STAFF_ROLES
from app.core.security import decode_token
from app.models import row_security
from app.models.access import Membership, Organization
from app.models.auth import Role, User

bearer_scheme = HTTPBearer(auto_error=False)


class CurrentUser:
    def __init__(self, user: User, role_code: str, permissions: Dict[str, Dict[str, bool]], org: Optional[Organization] = None):
        self.user = user
        self.id: uuid.UUID = user.id
        self.username: str = user.username
        self.role_code: str = role_code
        self.branch_id = user.branch_id
        self.permissions = permissions
        # Organization selected with X-Org-Id, only when an active membership exists (FR-005, FR-006)
        self.org = org
        self.org_id: Optional[uuid.UUID] = org.id if org else None
        # Cross-organization reading belongs to the account role, never to a delegated duty.
        delegated = role_code != user.role.code or (org is not None and role_code in MEMBERSHIP_ROLES)
        self.is_staff: bool = role_code in STAFF_ROLES and not delegated

    def has_permission(self, module: str, action: str) -> bool:
        if self.role_code == "SUPER_ADMIN":
            return True
        mod_perms = self.permissions.get(module, {})
        # M grants the module actions only; it does not imply C or U (SRS 16.2: Farmer has "VM" on orders).
        flag_map = {
            "view": "can_view",
            "create": "can_create",
            "update": "can_update",
            "delete": "can_delete",
            "approve": "can_approve",
            "reject": "can_reject",
            "process": "can_process",
            "reverse": "can_reverse",
            "cancel": "can_cancel",
            "export": "can_export",
            "manage": "can_manage",
        }
        key = flag_map.get(action.lower(), action)
        return bool(mod_perms.get(key, False))


def role_permissions(role: Role) -> Dict[str, Dict[str, bool]]:
    flags = ("can_view", "can_create", "can_update", "can_delete", "can_approve", "can_reject", "can_process",
             "can_reverse", "can_cancel", "can_export", "can_manage")
    return {p.module: {f: getattr(p, f) for f in flags} for p in role.permissions}


async def active_memberships(db: AsyncSession, user_id: uuid.UUID) -> list[tuple[Membership, Organization]]:
    """A membership is active from starts_at up to, but not including, ends_at."""
    now = clock.now()
    stmt = (
        select(Membership, Organization).join(Organization, Organization.id == Membership.organization_id)
        .where(Membership.user_id == user_id, Membership.starts_at <= now, or_(Membership.ends_at.is_(None), Membership.ends_at > now))
        .order_by(Membership.created_at, Membership.id)
    )
    return [(m, o) for m, o in (await db.execute(stmt)).all()]


MFA_ROLES = ("SUPER_ADMIN", "PLATFORM_ADMINISTRATOR", "MARKETPLACE_MODERATOR", "FINANCE_OFFICER")


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> CurrentUser:
    if credentials is None or not credentials.credentials:
        raise unauthorized("SESSION_EXPIRED", "Missing Bearer access token")

    try:
        payload = decode_token(credentials.credentials)
    except Exception:
        raise unauthorized("SESSION_EXPIRED", "Invalid or expired access token")

    if payload.get("type") != "access" or not payload.get("sub"):
        raise unauthorized("SESSION_EXPIRED", "Invalid token type")

    try:
        user_id = uuid.UUID(payload["sub"])
    except ValueError:
        raise unauthorized("SESSION_EXPIRED", "Malformed subject claim")
    await limit(f"user:{user_id}", get_settings().USER_REQUESTS_PER_MINUTE)

    stmt = (
        select(User)
        .options(selectinload(User.role).selectinload(Role.permissions))
        .where(User.id == user_id)
    )
    res = await db.execute(stmt)
    user = res.scalar_one_or_none()
    if not user or not user.is_active:
        raise unauthorized("SESSION_EXPIRED", "User account inactive or missing")

    if get_settings().REQUIRE_STAFF_MFA and user.role.code in MFA_ROLES and not user.mfa_enabled and "/auth/" not in request.url.path:
        raise AppException(403, "MFA_SETUP_REQUIRED", "Connect an authenticator app on your account page first", "សូមភ្ជាប់កម្មវិធីផ្ទៀងផ្ទាត់នៅទំព័រគណនីរបស់អ្នកជាមុនសិន")

    role = user.role
    org: Optional[Organization] = None
    memberships = await active_memberships(db, user.id)
    wanted = (request.headers.get("X-Org-Id") or "").strip()
    if wanted:
        chosen = next(((m, o) for m, o in memberships if str(o.id) == wanted.lower()), None)
        if chosen is None:
            raise AppException(403, "MANDATE_INVALID", "You have no active membership in the selected organization",
                               "អ្នកមិនមានសមាជិកភាពសកម្មក្នុងអង្គភាពដែលបានជ្រើសរើសទេ")
    else:
        chosen = memberships[0] if memberships else None
    if chosen is not None:
        membership, org = chosen
        # Duties follow the selected organization, not the account's default role (FR-005).
        if role.code in MEMBERSHIP_ROLES and membership.role_code in MEMBERSHIP_ROLES and membership.role_code != role.code:
            found = (await db.execute(select(Role).options(selectinload(Role.permissions)).where(Role.code == membership.role_code))).scalar_one_or_none()
            role = found or role

    cu = CurrentUser(user=user, role_code=role.code, permissions=role_permissions(role), org=org)
    if not cu.is_staff:
        await row_security.restrict(db, cu.org_id, user.id)
    return cu


def require_permission(module: str, action: str) -> Callable[..., CurrentUser]:
    async def _checker(current_user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if not current_user.has_permission(module, action):
            raise forbidden(f"Missing permission '{module}.{action}' for role {current_user.role_code}")
        return current_user

    return _checker


def resolve_branch_id(request: Request, explicit_branch_id: Optional[uuid.UUID] = None) -> Optional[uuid.UUID]:
    """Resolve optional branch scope from query parameter or X-Branch-Id header."""
    if explicit_branch_id is not None:
        return explicit_branch_id
    raw = (request.headers.get("X-Branch-Id") or "").strip()
    if not raw:
        return None
    try:
        return uuid.UUID(raw)
    except ValueError:
        return None


def get_client_ip(request: Request) -> str:
    """Nginx overwrites X-Real-IP. The first X-Forwarded-For value comes from the caller, so it proves nothing."""
    real = (request.headers.get("X-Real-IP") or "").strip()
    if real:
        return real[:45]
    return request.client.host if request.client else "127.0.0.1"
