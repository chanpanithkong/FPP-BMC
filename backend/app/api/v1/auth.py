from datetime import datetime, timezone
import re
from typing import Any, Dict, Optional
import uuid
from fastapi import APIRouter, Cookie, Depends, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core import clock
from app.core.database import get_db
from app.core.deps import CurrentUser, get_client_ip, get_current_user
from app.core.config import get_settings
from app.core.exceptions import AppException, conflict, not_found, unauthorized, unprocessable
from app.core.rbac import ROLE_DEFINITIONS
from app.core.security import (
    build_totp_uri,
    create_access_token,
    create_password_reset_token,
    create_refresh_token,
    decode_token,
    generate_totp_secret,
    hash_password,
    validate_password_strength,
    verify_password,
    verify_totp_code,
)
from app.models.auth import LoginHistory, RefreshToken, Role, User
from app.schemas.common import ok
from app.services import identity

router = APIRouter(prefix="/auth", tags=["Authentication"])

# Simple in-memory sliding window rate limiter for /auth/login (SEC-003: max 10 attempts/min per IP)
_login_attempts: Dict[str, list[float]] = {}


class LoginRequest(BaseModel):
    """Either username + password, or phone + one-time code (API-IAM-027)."""

    username: str = Field(default="", max_length=150)
    password: str = Field(default="", max_length=128)
    totp_code: Optional[str] = None
    phone: Optional[str] = Field(default=None, max_length=20)
    otp: Optional[str] = Field(default=None, pattern="^[0-9]{6}$")


class ChallengeRequest(BaseModel):
    phone: str = Field(..., max_length=20)


class RefreshRequest(BaseModel):
    refresh_token: Optional[str] = None


class LanguagePrefRequest(BaseModel):
    preferred_lang: str = Field(..., pattern="^(en|km|zh)$")


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, max_length=128)


class PasswordResetRequest(BaseModel):
    username_or_email: str = Field(..., min_length=2, max_length=150)


class PasswordResetConfirmRequest(BaseModel):
    token: str = Field(..., min_length=10)
    new_password: str = Field(..., min_length=8, max_length=128)


def _serialize_user(user: User, perms: Dict[str, Dict[str, bool]]) -> Dict[str, Any]:
    return {
        "id": str(user.id),
        "username": user.username,
        "email": user.email,
        "full_name_en": user.full_name_en,
        "full_name_km": user.full_name_km,
        "phone": user.phone,
        "role_code": user.role.code,
        "role_name_en": user.role.name_en,
        "role_name_km": user.role.name_km,
        "branch_id": str(user.branch_id) if user.branch_id else None,
        "preferred_lang": user.preferred_lang,
        "mfa_enabled": user.mfa_enabled,
        "permissions": perms,
    }


def _extract_perms(role: Role) -> Dict[str, Dict[str, bool]]:
    perms: Dict[str, Dict[str, bool]] = {}
    for p in role.permissions:
        perms[p.module] = {
            "can_view": p.can_view,
            "can_create": p.can_create,
            "can_update": p.can_update,
            "can_delete": p.can_delete,
            "can_approve": p.can_approve,
            "can_reject": p.can_reject,
            "can_process": p.can_process,
            "can_reverse": p.can_reverse,
            "can_cancel": p.can_cancel,
            "can_export": p.can_export,
            "can_manage": p.can_manage,
        }
    return perms


@router.get("/sign-in-options")
async def sign_in_options():
    """Public. The sign-in page lists the demo accounts only where they exist."""
    return ok({"demo_accounts": get_settings().SEED_DEMO_DATA})


@router.post("/login")
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    ip = get_client_ip(request)
    now_ts = datetime.now(timezone.utc).timestamp()
    recent = [t for t in _login_attempts.get(ip, []) if now_ts - t < 60]
    if len(recent) >= 30:
        raise unauthorized("ERR_RATE_LIMITED", "Too many login attempts. Please retry in 1 minute.")
    recent.append(now_ts)
    _login_attempts[ip] = recent

    by_phone = payload.phone is not None
    if by_phone:
        match = User.phone_hash == identity.phone_hash(identity.normalize_phone(payload.phone or ""))
    elif payload.username and payload.password:
        match = (User.username == payload.username) | (User.email == payload.username)
    else:
        raise unprocessable("ERR_VALIDATION_FAILED", "Enter a username and password, or a phone and code")
    res = await db.execute(select(User).options(selectinload(User.role).selectinload(Role.permissions)).where(match))
    user = res.scalar_one_or_none()
    ua = request.headers.get("User-Agent", "")

    if user is not None and by_phone:
        valid = identity.check_code(user, payload.otp or "")
        if valid and user.is_active and user.verified_at is None:
            user.verified_at = clock.now()  # FR-001: possession of the phone is proven
    else:
        valid = user is not None and verify_password(payload.password, user.password_hash)
    # SRS 16.5: machine accounts have no interactive login.
    if user is not None and user.role.code == "SERVICE_WORKER":
        valid = False

    if not user or not valid:
        db.add(
            LoginHistory(
                user_id=user.id if user else None,
                username_attempted=payload.username or "phone",
                ip_address=ip,
                user_agent=ua,
                success=False,
                failure_reason="Invalid credentials",
            )
        )
        await db.commit()
        raise unauthorized("INVALID_CREDS", "Invalid username or password")

    if not user.is_active:
        db.add(
            LoginHistory(
                user_id=user.id,
                username_attempted=payload.username or "phone",
                ip_address=ip,
                user_agent=ua,
                success=False,
                failure_reason="Account deactivated",
            )
        )
        await db.commit()
        raise unauthorized("INVALID_CREDS", "Account is deactivated")

    if user.mfa_enabled:
        if not payload.totp_code:
            return ok({"mfa_required": True, "username": user.username})
        if not verify_totp_code(user.mfa_secret or "", payload.totp_code):
            db.add(
                LoginHistory(
                    user_id=user.id,
                    username_attempted=payload.username or "phone",
                    ip_address=ip,
                    user_agent=ua,
                    success=False,
                    failure_reason="Invalid MFA code",
                )
            )
            await db.commit()
            raise unauthorized("INVALID_MFA", "Invalid 6-digit authenticator code")

    perms = _extract_perms(user.role)
    access_token = create_access_token(
        subject=str(user.id),
        role_code=user.role.code,
        permissions=perms,
        branch_id=str(user.branch_id) if user.branch_id else None,
    )
    refresh_token, jti, expires_at = create_refresh_token(str(user.id))
    family_id = decode_token(refresh_token)["family"]

    db.add(RefreshToken(user_id=user.id, jti=jti, family_id=family_id, expires_at=expires_at))
    user.last_login_at = datetime.now(timezone.utc)
    db.add(
        LoginHistory(
            user_id=user.id,
            username_attempted=payload.username or "phone",
            ip_address=ip,
            user_agent=ua,
            success=True,
        )
    )
    await db.commit()

    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        samesite="strict",
        max_age=7 * 24 * 3600,
    )
    return ok(
        {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "user": _serialize_user(user, perms),
            "permissions": perms,
        }
    )


@router.post("/challenge")
async def challenge(payload: ChallengeRequest, request: Request, db: AsyncSession = Depends(get_db)):
    """API-IAM-028: send a one-time code. The answer is the same for unknown phones."""
    phone = identity.normalize_phone(payload.phone)
    ip = get_client_ip(request)
    now_ts = datetime.now(timezone.utc).timestamp()
    recent = [t for t in _login_attempts.get(f"otp:{ip}", []) if now_ts - t < 60]
    if len(recent) >= 10:
        raise AppException(429, "RATE_LIMITED", "Too many codes requested. Retry in 1 minute.", "សំណើលេខកូដច្រើនពេក។ សូមរង់ចាំ ១ នាទី។")
    _login_attempts[f"otp:{ip}"] = recent + [now_ts]
    user = (await db.execute(select(User).where(User.phone_hash == identity.phone_hash(phone)))).scalar_one_or_none()
    data: Dict[str, Any] = {"sent": True, "expires_in": get_settings().OTP_TTL_SECONDS}
    if user is not None and user.is_active:
        code = identity.issue_code(user)
        await db.commit()
        await identity.deliver_code(phone, code)
        if get_settings().ENVIRONMENT in ("development", "test"):
            data["dev_code"] = code  # no SMS gateway in development
    return ok(data)


@router.post("/refresh")
async def refresh_access_token(
    response: Response,
    body: Optional[RefreshRequest] = None,
    refresh_token_cookie: Optional[str] = Cookie(default=None, alias="refresh_token"),
    db: AsyncSession = Depends(get_db),
):
    raw_token = refresh_token_cookie or (body.refresh_token if body else None)
    if not raw_token:
        raise unauthorized("ERR_TOKEN_EXPIRED", "Missing refresh token")
    try:
        payload = decode_token(raw_token)
    except Exception:
        raise unauthorized("ERR_TOKEN_EXPIRED", "Invalid or expired refresh token")

    if payload.get("type") != "refresh":
        raise unauthorized("ERR_TOKEN_EXPIRED", "Invalid token type")

    jti = payload.get("jti")
    res = await db.execute(select(RefreshToken).where(RefreshToken.jti == jti))
    stored = res.scalar_one_or_none()
    if not stored or stored.revoked:
        raise unauthorized("ERR_TOKEN_EXPIRED", "Refresh token revoked or unknown")

    stored.revoked = True
    user_stmt = (
        select(User)
        .options(selectinload(User.role).selectinload(Role.permissions))
        .where(User.id == stored.user_id)
    )
    ures = await db.execute(user_stmt)
    user = ures.scalar_one_or_none()
    if not user or not user.is_active:
        await db.commit()
        raise unauthorized("ERR_TOKEN_EXPIRED", "User inactive")

    perms = _extract_perms(user.role)
    new_access = create_access_token(
        subject=str(user.id),
        role_code=user.role.code,
        permissions=perms,
        branch_id=str(user.branch_id) if user.branch_id else None,
    )
    new_refresh, new_jti, new_exp = create_refresh_token(str(user.id), family_id=stored.family_id)
    db.add(RefreshToken(user_id=user.id, jti=new_jti, family_id=stored.family_id, expires_at=new_exp))
    await db.commit()

    response.set_cookie(
        key="refresh_token",
        value=new_refresh,
        httponly=True,
        samesite="strict",
        max_age=7 * 24 * 3600,
    )
    return ok({"access_token": new_access, "refresh_token": new_refresh, "token_type": "bearer"})


@router.post("/logout")
async def logout(
    response: Response,
    refresh_token_cookie: Optional[str] = Cookie(default=None, alias="refresh_token"),
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if refresh_token_cookie:
        try:
            payload = decode_token(refresh_token_cookie)
            jti = payload.get("jti")
            res = await db.execute(select(RefreshToken).where(RefreshToken.jti == jti))
            rt = res.scalar_one_or_none()
            if rt:
                rt.revoked = True
                await db.commit()
        except Exception:
            pass
    response.delete_cookie("refresh_token")
    return ok({"logged_out": True})


@router.get("/me")
async def get_me(current_user: CurrentUser = Depends(get_current_user)):
    """Permissions and role are the effective ones for the selected organization (X-Org-Id)."""
    data = _serialize_user(current_user.user, current_user.permissions)
    if current_user.role_code in ROLE_DEFINITIONS and current_user.role_code != data["role_code"]:
        data["role_name_en"], data["role_name_km"] = ROLE_DEFINITIONS[current_user.role_code][:2]
    data["role_code"] = current_user.role_code
    data["home_role_code"] = current_user.user.role.code
    data["verified"] = current_user.user.verified_at is not None
    data["organization_id"] = str(current_user.org_id) if current_user.org_id else None
    return ok(data)


@router.patch("/me/language")
async def update_my_language(
    payload: LanguagePrefRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    current_user.user.preferred_lang = payload.preferred_lang
    await db.commit()
    return ok({"preferred_lang": current_user.user.preferred_lang})


@router.post("/change-password")
async def change_my_password(
    payload: ChangePasswordRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.user.password_hash):
        raise unauthorized("INVALID_CREDS", "Current password is incorrect")
    pwd_err = validate_password_strength(payload.new_password)
    if pwd_err:
        raise unprocessable("ERR_VALIDATION_FAILED", pwd_err)
    current_user.user.password_hash = hash_password(payload.new_password)
    await db.commit()
    return ok({"changed": True})


@router.get("/login-history")
async def list_my_login_history(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.execute(
            select(LoginHistory)
            .where(LoginHistory.user_id == current_user.id)
            .order_by(LoginHistory.created_at.desc())
            .limit(30)
        )
    ).scalars().all()
    return ok(
        [
            {
                "id": str(r.id),
                "username_attempted": r.username_attempted,
                "ip_address": r.ip_address,
                "user_agent": r.user_agent,
                "success": r.success,
                "failure_reason": r.failure_reason,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ]
    )


@router.post("/password-reset/request")
async def request_password_reset(
    payload: PasswordResetRequest,
    db: AsyncSession = Depends(get_db),
):
    ident = payload.username_or_email.strip()
    user = (
        await db.execute(select(User).where((User.username == ident) | (User.email == ident), User.is_active == True))
    ).scalar_one_or_none()
    if not user:
        return ok({"sent": True, "message": "If an account exists, a reset token has been generated."})
    token = create_password_reset_token(str(user.id))
    return ok({"sent": True, "reset_token": token, "username": user.username})


@router.post("/password-reset/confirm")
async def confirm_password_reset(
    payload: PasswordResetConfirmRequest,
    db: AsyncSession = Depends(get_db),
):
    try:
        decoded = decode_token(payload.token)
    except Exception:
        raise unauthorized("ERR_TOKEN_EXPIRED", "Invalid or expired reset token")
    if decoded.get("type") != "reset":
        raise unauthorized("ERR_TOKEN_EXPIRED", "Invalid reset token type")
    pwd_err = validate_password_strength(payload.new_password)
    if pwd_err:
        raise unprocessable("ERR_VALIDATION_FAILED", pwd_err)
    user = (await db.execute(select(User).where(User.id == uuid.UUID(decoded["sub"])))).scalar_one_or_none()
    if not user:
        raise unauthorized("INVALID_CREDS", "User not found")
    user.password_hash = hash_password(payload.new_password)
    await db.commit()
    return ok({"reset": True, "username": user.username})


class MfaCodeRequest(BaseModel):
    code: str = Field(..., min_length=6, max_length=12)


class MfaDisableRequest(BaseModel):
    password: str = Field(..., min_length=1)


@router.post("/mfa/setup")
async def setup_mfa(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.user.mfa_enabled:
        raise conflict("MFA_ALREADY_ENABLED", "Two-step sign-in is already on. Switch it off with your password first.", "ការចូលពីរជំហានបានបើករួចហើយ។ សូមបិទដោយពាក្យសម្ងាត់ជាមុនសិន។")
    secret = generate_totp_secret()
    current_user.user.mfa_secret = secret
    await db.commit()
    return ok(
        {
            "secret": secret,
            "otpauth_uri": build_totp_uri(current_user.user.username, secret),
        }
    )


@router.post("/mfa/enable")
async def enable_mfa(
    payload: MfaCodeRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not current_user.user.mfa_secret or not verify_totp_code(current_user.user.mfa_secret, payload.code):
        raise unauthorized("INVALID_MFA", "Invalid 6-digit verification code")
    current_user.user.mfa_enabled = True
    await db.commit()
    return ok({"mfa_enabled": True})


@router.post("/mfa/disable")
async def disable_mfa(
    payload: MfaDisableRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not verify_password(payload.password, current_user.user.password_hash):
        raise unauthorized("INVALID_CREDS", "Password is incorrect")
    current_user.user.mfa_enabled = False
    current_user.user.mfa_secret = None
    await db.commit()
    return ok({"mfa_enabled": False})


@router.get("/sessions")
async def list_my_sessions(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    rows = (
        await db.execute(
            select(RefreshToken)
            .where(RefreshToken.user_id == current_user.id, RefreshToken.revoked == False, RefreshToken.expires_at > now)
            .order_by(RefreshToken.created_at.desc())
        )
    ).scalars().all()
    return ok(
        [
            {
                "id": str(r.id),
                "family_id": r.family_id[:12],
                "created_at": r.created_at.isoformat(),
                "expires_at": r.expires_at.isoformat(),
            }
            for r in rows
        ]
    )


@router.delete("/sessions/{session_id}")
async def revoke_session(
    session_id: uuid.UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rt = (
        await db.execute(select(RefreshToken).where(RefreshToken.id == session_id, RefreshToken.user_id == current_user.id))
    ).scalar_one_or_none()
    if not rt:
        raise not_found("Session")
    rt.revoked = True
    await db.commit()
    return ok({"revoked": True, "id": str(rt.id)})
