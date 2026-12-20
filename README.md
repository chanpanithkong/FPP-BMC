# KampuFarm (KF)

Implementation of **KF SRS**. Built from the SRS with the `srs-app-builder` skill; see
`docs/TRACEABILITY.md` for the requirement → code → test map and `docs/BUILD_PLAN.md` for delivery phases.

## Architecture
- **Frontend (`frontend/`)**: Next.js App Router, TypeScript, Tailwind CSS, Lucide icons, Recharts, EN/KM bilingual dictionary.
- **Backend (`backend/`)**: FastAPI, async SQLAlchemy 2.0, Pydantic v2, Alembic, Argon2id, JWT access + refresh tokens, role × module RBAC, PDF (fpdf2) & Excel (openpyxl) exports.
- **Database**: PostgreSQL 16 in Docker/production; SQLite for zero-config local development and tests.
- **Storage & edge**: MinIO (S3-compatible) object storage with local-disk fallback, Nginx reverse proxy with rate limits.

## Quick start (Docker Compose)
```bash
cp .env.example .env
docker compose up --build
# open http://localhost:8080
```
Only the website port is opened on your computer. If 8080 is in use, set another `APP_PORT` in `.env`.
Tables are created and upgraded each time the backend starts.

`WEB_PROCESSES` in `.env` sets how many backend processes run (default 3, about one per free processor core).

### Before real users join
Set these in `.env`:

| Setting | Why |
|---|---|
| `SEED_DEMO_DATA=false` | The demo accounts have published passwords. It is `true` by default. With `false` the login page no longer lists them. Set it before the first start: accounts already created stay. |
| `JWT_SECRET_KEY`, `PHONE_HASH_KEY`, database and MinIO passwords | Replace every `change_me` value. Never change `PHONE_HASH_KEY` later. |
| `REQUIRE_STAFF_MFA=true` | Moderation, finance and administration accounts must connect an authenticator app (My Account page). |
| `PUBLIC_APP_URL` | Address used in chat messages. Serve it over HTTPS. |
| `TELEGRAM_BOT_TOKEN`, `TELEGRAM_BOT_USERNAME` | Turn on Telegram alerts. Without them alerts stay in the inbox. |
| `PAYMENT_WEBHOOK_SECRET`, `PAYMENT_RECEIVER_REF` | Accept signed messages from a payment partner. Without the secret, finance confirms each transfer. |

### Upgrading
Docker: back up, then run `docker compose up --build -d`. The backend upgrades the database itself.
Without Docker: back up, then run `alembic upgrade head` in `backend/`.

### Backups
The `pg_backup` service writes a checked database backup every 24 hours and keeps 14 days, in the `pg_backups` volume.
- **Uploaded files are not included.** Photos and evidence are in the `minio_data` volume (and `uploads` when MinIO is not reachable). Copy those volumes as well.
- The backups are on the same computer and are not encrypted. Copy them to another place.

List the backups, then restore one into a new, empty database and check it before you switch over:
```bash
docker compose exec pg_backup ls -lh /backups
docker compose exec pg_backup createdb kampufarm_restore
docker compose exec pg_backup sh -c "gunzip -c /backups/FILE.dump.gz | pg_restore -d kampufarm_restore --no-owner"
```

## Local development
### Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate     macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
pytest -n 4       # foundation + SRS acceptance tests
```

### Frontend
```bash
cd frontend
pnpm install      # or: npm install
pnpm dev          # http://localhost:3000 (proxies /api/v1 to the backend on :8000)
```

## Demo accounts
Created while `SEED_DEMO_DATA` is `true`.

| User | Password | Role |
|---|---|---|
| `farmer` | `Farmer@2026!` | Farmer, Sok Lina Family Farm |
| `coop` | `Coop@2026!` | Cooperative agent, Phnom Srok Fruit Cooperative |
| `buyer` | `Buyer@2026!` | Buyer, Dara Fresh Wholesale |
| `household` | `Household@2026!` | Household buyer |
| `moderator` | `Moderator@2026!` | Marketplace moderator |
| `moderator2` | `Moderator@2026!` | Second moderator (decides appeals) |
| `platform` | `Platform@2026!` | Platform administrator |
| `inspector` | `Inspector@2026!` | Quality inspector |
| `dispatcher` | `Dispatcher@2026!` | Dispatcher |
| `driver` | `Driver@2026!` | Delivery driver |
| `finance` | `Finance@2026!` | Finance officer |
| `auditor` | `Auditor@2026!` | Marketplace auditor |
| `admin` | `Admin@2026!` | Super administrator |
<!-- __SEED_ACCOUNTS__ -->
