from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "KampuFarm"
    APP_VERSION: str = "1.0.0"
    API_V1_PREFIX: str = "/api/v1"
    ENVIRONMENT: str = "development"
    # Demo accounts with published passwords. Switch off before real users join.
    SEED_DEMO_DATA: bool = True
    TZ: str = "Asia/Phnom_Penh"

    # Default to local SQLite async for instant zero-config local dev; overridden by DATABASE_URL in Docker/Prod
    DATABASE_URL: str = "sqlite+aiosqlite:///./kampufarm_dev.db"

    JWT_SECRET_KEY: str = "kampufarm_dev_only_secret_change_in_production_min_32_chars"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8080",
        "http://127.0.0.1:8080",
        "http://localhost:8081",
        "http://127.0.0.1:8081",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
        "http://localhost",
    ]

    DEFAULT_EXCHANGE_RATE_KHR: float = 4050.0
    DEFAULT_VAT_RATE_PCT: float = 10.0
    KHR_ROUNDING_STEP: int = 100
    CASH_CLOSING_TOLERANCE_USD: float = 2.00

    UPLOAD_DIR: str = "./uploads"
    BACKUP_DIR: str = "/backups"
    REDIS_URL: str = ""
    # Limits per minute (429 RATE_LIMITED), counted in Redis. nginx adds a limit per address in front. 0 switches one off.
    USER_REQUESTS_PER_MINUTE: int = 600
    LOGINS_PER_MINUTE: int = 30  # per address: one address may be a whole village behind one mobile gateway
    CODES_PER_MINUTE: int = 10
    MINIO_ENDPOINT: str = ""
    MINIO_ACCESS_KEY: str = ""
    MINIO_SECRET_KEY: str = ""

    ENABLE_BACKGROUND_WORKER: bool = True
    # How long one process may reuse the order of a market search and the market totals on the dashboard.
    # Quantity, price and status of every row shown are always read fresh. 0 switches reuse off.
    MARKET_CACHE_SECONDS: int = 15
    # The web processes share DB_CONNECTIONS between them. Keep it below PostgreSQL's max_connections (100).
    WEB_PROCESSES: int = 1
    DB_CONNECTIONS: int = 90
    # NFR-06 / NFR-13: alerts leave the queue within 30 s and expired holds are released within 60 s.
    HOUSEKEEPING_INTERVAL_SECONDS: int = 30

    # Second lock in PostgreSQL behind the organization checks (SRS 12.3). Needs a database user that may create the role kf_trader.
    ROW_SECURITY: bool = True

    # Trading policy (SRS Appendix J)
    MARKET_CODE: str = "BM01"
    HOLD_MINUTES: int = 15
    PLANNING_REMINDER_DAYS: int = 7
    SHORTFALL_RESPONSE_HOURS: int = 48
    DEPOSIT_RATE: float = 0.20  # proposed default; both parties sign the final rate
    DEPOSIT_DUE_HOURS: int = 72  # a signed agreement expires without its deposit
    INTENT_MINUTES: int = 30
    EXPORT_TTL_MINUTES: int = 10  # SEC-22
    CHAT_LINK_MINUTES: int = 15
    # Payment partner. Without a provider contract, receipts are confirmed by finance or by signed events.
    PAYMENT_RECEIVER_REF: str = "KAMPUFARM-PILOT"
    PAYMENT_WEBHOOK_SECRET: str = ""
    # Telegram bot from @BotFather. Empty: the channel stays off and every alert remains in the inbox.
    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_BOT_USERNAME: str = ""
    PUBLIC_APP_URL: str = ""  # used in chat messages, e.g. https://app.example.com
    PRICE_MIN_SAMPLES: int = 3
    PRICE_SAMPLE_WINDOW_DAYS: int = 7
    PRICE_STALE_DAYS: int = 7
    OTP_TTL_SECONDS: int = 180  # SEC-06
    # SEC-08: moderation, finance and administration accounts work only after they connect an authenticator app.
    # Off by default because the demo accounts have none. Switch it on in production.
    REQUIRE_STAFF_MFA: bool = False
    # Keyed hash for phone numbers. Keep it stable: changing it orphans registered phones.
    PHONE_HASH_KEY: str = "kampufarm_dev_only_phone_hash_key"


@lru_cache
def get_settings() -> Settings:
    return Settings()
