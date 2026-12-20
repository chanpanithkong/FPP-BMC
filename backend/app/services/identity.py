"""Phone identity: keyed phone hash and one-time codes (FR-001)."""
import hashlib
import hmac
import logging
import re
import secrets

from app.core import clock
from app.core.config import get_settings
from app.core.exceptions import unprocessable
from app.models.auth import User

logger = logging.getLogger("app.identity")
MAX_ATTEMPTS = 5


def normalize_phone(raw: str) -> str:
    phone = re.sub(r"[\s\-]", "", raw or "").translate(str.maketrans("០១២៣៤៥៦៧៨៩", "0123456789"))
    if phone.startswith("+855"):
        phone = "0" + phone[4:]
    if not re.fullmatch(r"0[1-9][0-9]{7,8}", phone):
        raise unprocessable("INVALID_PHONE", "Enter a Cambodian phone number", "សូមបញ្ចូលលេខទូរស័ព្ទកម្ពុជា")
    return phone


def _mac(text: str) -> str:
    return hmac.new(get_settings().PHONE_HASH_KEY.encode(), text.encode(), hashlib.sha256).hexdigest()


def phone_hash(phone: str) -> str:
    return _mac(f"phone:{phone}")


def mask_phone(phone: str) -> str:
    return phone[:3] + "•" * (len(phone) - 5) + phone[-2:]


def issue_code(user: User) -> str:
    code = f"{secrets.randbelow(1_000_000):06d}"
    expires = int(clock.now().timestamp()) + get_settings().OTP_TTL_SECONDS
    user.otp_verifier = f"{_mac(f'otp:{user.id}:{code}')}|{expires}|0"
    return code


def check_code(user: User, code: str) -> bool:
    """Single use, five attempts, five minutes. The caller commits."""
    if not user.otp_verifier:
        return False
    digest, expires, attempts = user.otp_verifier.split("|")
    if clock.now().timestamp() >= int(expires) or int(attempts) >= MAX_ATTEMPTS:
        user.otp_verifier = None
        return False
    if hmac.compare_digest(digest, _mac(f"otp:{user.id}:{code}")):
        user.otp_verifier = None
        return True
    user.otp_verifier = f"{digest}|{expires}|{int(attempts) + 1}"
    return False


async def deliver_code(phone: str, code: str) -> None:
    """SMS / Telegram delivery is connected with M15. Codes are never written to the log."""
    logger.info("One-time code issued for %s", mask_phone(phone))
