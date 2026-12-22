"""Idempotent seed: roles, permissions, branch, settings, demo users.

Extend with the SRS "Sample dataset" appendix (master data + a few transactions) so that
the demo and the acceptance tests have realistic records. Every function must be safe
to run on every start-up (check before insert).
"""
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.rbac import DEFAULT_RBAC_MATRIX, MODULES, ROLE_DEFINITIONS, parse_flags
from app.core.security import hash_password
from app.core import clock
from app.core.config import get_settings
from app.models.auth import Branch, Role, RolePermission, SystemSetting, User
from app.models.oversight import ExchangeRate
from app.services.identity import mask_phone

# (username, password, role_code, full_name_en, full_name_km, email)
# Keep in sync with DEMO_ACCOUNTS in frontend/src/app/login/page.tsx and README.md.
SEED_USERS = [
    ("admin", "Admin@2026!", "SUPER_ADMIN", "System Administrator", "អ្នកគ្រប់គ្រងប្រព័ន្ធ", "admin@example.com"),
    # __SEED_USERS__
]


async def sync_roles_and_permissions(db: AsyncSession) -> dict[str, Role]:
    roles: dict[str, Role] = {r.code: r for r in (await db.execute(select(Role))).scalars().all()}
    for code, (name_en, name_km, desc) in ROLE_DEFINITIONS.items():
        if code not in roles:
            role = Role(code=code, name_en=name_en, name_km=name_km, description=desc, is_system=True)
            db.add(role)
            await db.flush()
            roles[code] = role
    for code, role in roles.items():
        existing = {
            p.module for p in (await db.execute(select(RolePermission).where(RolePermission.role_id == role.id))).scalars().all()
        }
        matrix = DEFAULT_RBAC_MATRIX.get(code, {})
        for mod in MODULES:
            if mod not in existing:
                db.add(RolePermission(role_id=role.id, module=mod, **parse_flags(matrix.get(mod, ""))))
    await db.flush()
    return roles


async def seed_initial_data(db: AsyncSession) -> None:
    roles = await sync_roles_and_permissions(db)

    if (await db.execute(select(SystemSetting).limit(1))).scalar_one_or_none() is None:
        db.add(SystemSetting())
        await db.flush()

    if (await db.execute(select(ExchangeRate.id).limit(1))).first() is None:
        s = (await db.execute(select(SystemSetting).limit(1))).scalar_one_or_none()
        db.add(ExchangeRate(base_currency="USD", quote_currency="KHR", rate=s.exchange_rate_khr if s else Decimal("4050"), source="Opening rate from settings", effective_at=datetime(2020, 1, 1, tzinfo=timezone.utc)))
        await db.flush()

    branch = (await db.execute(select(Branch).limit(1))).scalar_one_or_none()
    if branch is None:
        branch = Branch(code="HQ", name_en="Head Office", name_km="ការិយាល័យកណ្តាល", address="Phnom Penh")
        db.add(branch)
        await db.flush()

    existing_users = {u.username for u in (await db.execute(select(User))).scalars().all()}
    for username, password, role_code, name_en, name_km, email in SEED_USERS:
        if username in existing_users or role_code not in roles:
            continue
        db.add(
            User(
                username=username,
                email=email,
                password_hash=hash_password(password),
                full_name_en=name_en,
                full_name_km=name_km,
                phone=mask_phone("012000000"),
                verified_at=clock.now(),
                role_id=roles[role_code].id,
                branch_id=branch.id,
            )
        )

    await db.flush()
    if get_settings().SEED_DEMO_DATA:
        from app.services.seed_demo import seed_demo

        await seed_demo(db, roles, branch.id)
    # __SEED_MASTER_DATA__  (call module seed functions here, e.g. await seed_customers(db))
    await db.commit()
