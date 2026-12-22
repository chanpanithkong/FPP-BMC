"""Idempotency-Key handling for every marketplace mutation (SRS 15.1).

- Same caller + key + identical command  -> the original successful result is replayed.
- Same caller + key + different command  -> 409 IDEMPOTENCY_CONFLICT.
- Failed commands are not stored: they changed nothing, so a retry is evaluated again.
"""
import asyncio
from datetime import timedelta
import hashlib
import json
import logging
import random
import re

from sqlalchemy import delete, select, update
from sqlalchemy.exc import DBAPIError, IntegrityError
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core import clock
from app.core.config import get_settings
from app.core.security import decode_token

RESOURCES = (
    "organizations|memberships|verifications|farms|plots|locations|mandates|crops|seasons|observations|milestones|"
    "forecasts|supply-pools|shortfalls|readiness|lots|listings|listing-media|searches|watchlists|requests|matches|"
    "price-samples|price-bulletins|offers|counters|auctions|bids|reservations|orders|order-lines|allocations|"
    "agreements|acceptances|amendments|schedules|weighings|movements|lot-links|inspections|findings|decisions|disputes|"
    "shipments|cargo|handoffs|proofs|intents|payments|invoices|refunds|reviews|scores|complaints|appeals|subscriptions|"
    "deliveries|chat-links|reports|audits|events|exports|reconciliations|certifications"
)
_PREFIX = re.escape(get_settings().API_V1_PREFIX)
GUARDED = re.compile(rf"^{_PREFIX}/((?:{RESOURCES})(?:/|$)|users/register$|users/[0-9a-fA-F-]+/disable$|notifications/generate$|notifications/[0-9a-fA-F-]+/acknowledge$)")
# Replies that show a secret once are never stored. Asking again issues a new one.
SHOWN_ONCE = re.compile(r"/chat-links/[0-9a-fA-F-]+/issue$")
IN_PROGRESS_TTL = timedelta(seconds=60)
DEADLOCK_TRIES = 3  # SRS 10.4: with the original key. The failed attempt was rolled back completely.
logger = logging.getLogger("app.database")


def is_deadlock(exc: DBAPIError) -> bool:
    """PostgreSQL 40P01 (deadlock) and 40001 (serialization failure)."""
    return any(getattr(e, "sqlstate", None) in ("40P01", "40001") for e in (exc.orig, getattr(exc.orig, "__cause__", None)))


def _error(status: int, code: str, message: str, message_km: str) -> tuple[int, bytes]:
    body = {"success": False, "error": {"code": code, "message": message, "message_km": message_km, "details": None}}
    return status, json.dumps(body, ensure_ascii=False).encode()


async def _reply(send: Send, status: int, body: bytes, replayed: bool = False) -> None:
    headers = [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())]
    if replayed:
        headers.append((b"idempotent-replayed", b"true"))
    await send({"type": "http.response.start", "status": status, "headers": headers})
    await send({"type": "http.response.body", "body": body})


class IdempotencyMiddleware:
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["method"] not in ("POST", "PATCH", "PUT", "DELETE") or not GUARDED.match(scope["path"]):
            return await self.app(scope, receive, send)
        headers = {k.decode().lower(): v.decode("latin-1") for k, v in scope["headers"]}
        try:
            caller = str(decode_token(headers.get("authorization", "").removeprefix("Bearer "))["sub"])
        except Exception:
            return await self.app(scope, receive, send)  # the route answers 401

        key = headers.get("idempotency-key", "").strip()
        if not key or len(key) > 120:
            return await _reply(send, *_error(422, "IDEMPOTENCY_KEY_REQUIRED", "Send an Idempotency-Key header (1-120 characters)", "ត្រូវការ Idempotency-Key"))

        body = b""
        while True:
            msg = await receive()
            body += msg.get("body", b"")
            if not msg.get("more_body"):
                break
        # A multipart boundary is random per attempt, so it is removed before hashing.
        ctype = headers.get("content-type", "")
        boundary = ctype.split("boundary=")[-1].strip('"').encode() if "boundary=" in ctype else b""
        hashed = body.replace(boundary, b"") if boundary else body
        command = f"{scope['method']} {scope['path']} {headers.get('x-org-id', '')} ".encode() + hashed
        digest = hashlib.sha256(command).hexdigest()

        from app.core.database import AsyncSessionLocal
        from app.models.access import IdempotencyRecord as Rec

        mine = (Rec.caller == caller, Rec.operation_key == key)
        async with AsyncSessionLocal() as db:
            try:
                db.add(Rec(caller=caller, operation_key=key, request_hash=digest, created_at=clock.now()))
                await db.commit()
            except IntegrityError:
                await db.rollback()
                rec = (await db.execute(select(Rec).where(*mine))).scalar_one_or_none()
                if rec is not None:
                    if rec.request_hash != digest:
                        return await _reply(send, *_error(409, "IDEMPOTENCY_CONFLICT", "This operation key was used for a different command", "លេខកូដប្រតិបត្តិការនេះត្រូវបានប្រើសម្រាប់ពាក្យបញ្ជាផ្សេង"))
                    if rec.status_code is not None:
                        return await _reply(send, rec.status_code, (rec.response_body or "").encode(), replayed=True)
                    if clock.now() - rec.created_at < IN_PROGRESS_TTL:
                        return await _reply(send, *_error(409, "OPERATION_IN_PROGRESS", "The first attempt is still running. Retry shortly.", "ប្រតិបត្តិការដំបូងកំពុងដំណើរការ។ សូមព្យាយាមម្តងទៀត។"))

        sent = False

        async def replay_receive() -> Message:
            nonlocal sent
            if sent:
                return await receive()
            sent = True
            return {"type": "http.request", "body": body, "more_body": False}

        status = 500
        chunks: list[bytes] = []
        held: list[Message] = []
        state = dict(scope.get("state") or {})

        async def capture(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
            elif message["type"] == "http.response.body":
                chunks.append(message.get("body", b""))
            held.append(message)

        try:
            for tries in range(1, DEADLOCK_TRIES + 1):
                sent, status = False, 500
                chunks.clear()
                held.clear()
                try:
                    await self.app({**scope, "state": dict(state)}, replay_receive, capture)
                    break
                except DBAPIError as exc:
                    if not is_deadlock(exc):
                        raise
                    logger.warning("Deadlock on %s, attempt %s of %s", scope["path"], tries, DEADLOCK_TRIES)
                    if tries == DEADLOCK_TRIES:
                        status, busy = _error(503, "TRY_AGAIN", "The market is busy. Nothing was changed. Try again in a moment.", "ប្រព័ន្ធកំពុងមមាញឹក។ មិនមានអ្វីផ្លាស់ប្តូរទេ។ សូមព្យាយាមម្តងទៀត។")
                        await _reply(capture, status, busy)
                        break
                    await asyncio.sleep(random.uniform(0.02, 0.08) * tries)
        finally:
            async with AsyncSessionLocal() as db:
                if 200 <= status < 300 and not SHOWN_ONCE.search(scope["path"]):
                    await db.execute(update(Rec).where(*mine).values(status_code=status, response_body=b"".join(chunks).decode("utf-8", "replace")))
                else:
                    await db.execute(delete(Rec).where(*mine))
                await db.commit()
        for message in held:
            await send(message)
