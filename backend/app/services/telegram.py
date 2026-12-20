"""Telegram channel: signed Mini App identity and message sending (SRS M15). The inbox always works without it."""
from dataclasses import dataclass
from datetime import timedelta
from typing import Optional
from urllib.parse import parse_qsl
import hashlib
import hmac
import json

import httpx

from app.core import clock
from app.core.config import get_settings
from app.core.exceptions import AppException

INIT_DATA_TTL = timedelta(minutes=5)  # SRS 21.2: older launch data is refused


def require_bot() -> str:
    token = get_settings().TELEGRAM_BOT_TOKEN
    if not token:
        raise AppException(503, "PARTNER_UNAVAILABLE", "Telegram is not connected yet. Your alerts stay in the inbox.", "តេឡេក្រាមមិនទាន់បានភ្ជាប់ទេ។ ការជូនដំណឹងរបស់អ្នកនៅតែមានក្នុងប្រអប់សំបុត្រ។")
    return token


def chat_of(init_data: str) -> tuple[str, str]:
    """FR-121: the chat id comes from data that Telegram signed for this bot, never from a typed number. Returns (chat id, locale)."""
    fields = dict(parse_qsl(init_data, keep_blank_values=True))
    given = fields.pop("hash", "")
    check = "\n".join(f"{k}={fields[k]}" for k in sorted(fields))
    secret = hmac.new(b"WebAppData", require_bot().encode(), hashlib.sha256).digest()
    good = hmac.compare_digest(hmac.new(secret, check.encode(), hashlib.sha256).hexdigest(), given)
    try:
        age = clock.now().timestamp() - int(fields.get("auth_date", "0"))
        user = json.loads(fields.get("user", "{}"))
        chat = str(int(user["id"]))
    except (KeyError, TypeError, ValueError):
        good = False
    if not good or not -60 <= age <= INIT_DATA_TTL.total_seconds():
        raise AppException(422, "INVALID_TELEGRAM_DATA", "Open this page from the Telegram bot and try again", "សូមបើកទំព័រនេះពីតេឡេក្រាមបត ហើយព្យាយាមម្តងទៀត")
    return chat, "km" if user.get("language_code", "km").startswith("km") else "en"


@dataclass
class Result:
    ok: bool
    ref: Optional[str] = None
    error: Optional[str] = None
    permanent: bool = False


async def send(chat_id: str, text: str) -> Result:
    """One attempt. Retries belong to the delivery queue."""
    token = get_settings().TELEGRAM_BOT_TOKEN
    if not token:
        return Result(False, error="Telegram is not configured")
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.post(f"https://api.telegram.org/bot{token}/sendMessage", json={"chat_id": chat_id, "text": text, "link_preview_options": {"is_disabled": True}})
        body = r.json()
    except (httpx.HTTPError, ValueError) as exc:
        return Result(False, error=type(exc).__name__)  # never the URL: it holds the bot token
    if body.get("ok"):
        return Result(True, ref=str(body["result"]["message_id"]))
    return Result(False, error=str(body.get("description", r.status_code))[:255], permanent=r.status_code in (400, 403))
