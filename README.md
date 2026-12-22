# KampuFarm (KF)

Enterprise full-stack implementation of **ICT BMC KampuFarm SRS v1.0** (`M01`–`M16`), built to `srs-fullstack-builder` production architecture standards. See [docs/TRACEABILITY.md](docs/TRACEABILITY.md) for the complete requirement → code → test map.

## Architecture
- **Public Marketplace Portal (`frontend-web/`, `:3000` / Nginx `:8080`)**: Separated Next.js 15 App Router public portal powered live by `GET /api/v1/public/storefront` (zero hardcoded listings/crops/contacts, zero staff bundles, namespaced `kf_web_*` tokens), trilingual **EN / KM / ZH** with inline SVG country flag dropdown and `/en/*`, `/km/*`, `/zh/*` route prefixes.
- **Staff & Operator Admin Console (`frontend-admin/`, `:3001` / Nginx `:8081`)**: Separated Next.js 15 App Router console with GMS AppShell (sticky collapsible sidebar with scroll preservation, bottom identity card, `PanelLeft` + `Ctrl+K`, Quick Create, OrgSwitcher, FX pill, SVG flag dropdown, Display preferences), period-filtered Recharts executive dashboard (`TODAY | 7D | MTD | YTD`), 3-view **RBAC Matrix** (`Matrix Grid`, `Role Editor`, `Directory`), tabbed Settings & System Health, unified **Report Explorer & Double-Entry Journal**, HID `<50ms` barcode scanner hook, shimmer skeletons, and trilingual **EN / KM / ZH**.
- **Backend (`backend/`)**: FastAPI, async SQLAlchemy 2.0, PostgreSQL 16 + Alembic migrations (`0001_baseline` → `0006_controls`), PostgreSQL row-level security for trader requests, Argon2id + JWT rotation + TOTP 2FA, role × module RBAC, immutable `AuditLog`, MinIO SigV4 presigned URLs, magic-byte & EXIF-stripped uploads, and Khmer/CJK PDF (`WeasyPrint`/`fpdf2`) + Excel (`openpyxl`) exports.
- **Background Worker & Backups**: Standalone Redis 7–coordinated sweep worker (`python -m app.worker`), `pg_backup` encrypted backup of the database and the uploaded files, full once a day and every change within about a minute (14-day retention), and dual-port Nginx (`nginx/nginx.conf` + production TLS 1.3 `nginx/nginx.tls.conf`).

## Quick Start (Docker Compose)
```bash
docker compose up -d --build
```

For production deployment, copy [.env.production.example](.env.production.example) to `.env`, replace all `REPLACE_WITH_*` secrets, keep `SEED_DEMO_DATA=false` and `REQUIRE_STAFF_MFA=true`, and use [nginx/nginx.tls.conf](nginx/nginx.tls.conf) with TLS 1.3 + HSTS.

### Live URLs
- **Public Marketplace Portal**: `http://localhost:8080` (also `/en`, `/km`, `/zh`)
- **Admin & Operations Console**: `http://localhost:8081` (login at `http://localhost:8081/login`)
- **Public Storefront API**: `http://localhost:8080/api/v1/public/storefront`
- **Health Check**: `http://localhost:8080/health/ready`
- **API Docs**: `http://localhost:8080/docs`

## Backup and restore
The `pg_backup` service makes a full encrypted backup every 24 hours and saves every later change about once a minute (SRS NFR-35: lose at most five minutes). **Set up two things in `.env` first:**

- `BACKUP_PASSPHRASE`: your own, at least 16 characters. Keep a copy outside the server. **Without it no backup can be opened.**
- `BACKUP_SECOND_DIR`: a folder on another machine, for example a mounted network drive. Every file goes there too. Without it, all backups are lost together with the server.

| File | Content |
|---|---|
| `kampufarm_<time>.db.enc`, `.base.enc`, `.files.enc`, `.sig` | Full backup: portable copy, database files, uploaded files, proof that nothing was changed |
| `wal/<database>/*.enc`, `files_<time>.inc.enc` | Changes after it: database, uploaded files |
| `recovery_point` | Everything up to this moment can be restored. The settings page warns when it is older than five minutes |

```bash
# make a full backup now, list them, check one
docker compose run --rm pg_backup once
docker compose run --rm --entrypoint ls pg_backup -l /backups
docker compose run --rm --entrypoint restore.sh pg_backup check 20261222_020000
```

**After the loss of the server**, on a new one with the same `.env`. Put the saved files into the volume `kfp_pg_backups` (or let `BACKUP_SECOND_DIR` point to them and add `-e BACKUP_DIR=/second`). The volumes `kfp_pg_data`, `kfp_minio_data` and `kfp_uploads` must be new and empty.
```bash
# 1. every change up to the end. For an earlier moment, add for example "2026-12-22 14:05:00+07" at the end
docker compose run --rm --no-deps -v kfp_recovered:/restore --entrypoint restore.sh pg_backup recover 20261222_020000
# 2. put the files in place
docker run --rm -v kfp_recovered:/from:ro -v kfp_pg_data:/db -v kfp_minio_data:/minio -v kfp_uploads:/uploads postgres:16-alpine sh -c "cp -a /from/pgdata/. /db/ && cp -a /from/files/minio/. /minio/ && cp -a /from/files/uploads/. /uploads/"
# 3. start. PostgreSQL replays the changes first
docker compose up -d
```
Then compare the payments with the bank, because a transfer from the last minute may be missing here. Delete the volume `kfp_recovered` when all is well: it holds readable data.

To look at a full backup next to the running system, restore it into a second database:
```bash
docker compose exec postgres createdb -U kampufarm_app kampufarm_restored
docker compose run --rm -v kf_restored:/restore -e PGDATABASE=kampufarm_restored --entrypoint restore.sh pg_backup restore 20261222_020000
```
Backups made before 22 December 2026 (`*.dump.gz`) are not encrypted. They stay where they are and are not deleted automatically any more.

## Limits and clean-up
- **Requests:** 600 a minute for each user, 30 sign-ins and 10 codes a minute for each address (`USER_REQUESTS_PER_MINUTE`, `LOGINS_PER_MINUTE`, `CODES_PER_MINUTE`; 0 switches one off). They are counted in Redis. Switch the first one off for a load test that shares accounts.
- **Old records:** Settings, System & Backup. Nothing is deleted until an administrator sets a period. Records of an open case always stay.

## Import from another system
```bash
cd backend
python -m app.tools.import_data ./import --templates                                # empty CSV files
python -m app.tools.import_data ./import --source OLD-SYSTEM --user admin           # trial run, saves nothing
python -m app.tools.import_data ./import --source OLD-SYSTEM --user admin --commit  # real import
```
Rows with an error are listed in `quarantine.csv`, the totals in `result.json`. The real import saves everything or nothing: it needs no quarantined row and totals equal to the signed `controls.csv`. Weights are in kg or t.

## Demo Accounts (`SEED_DEMO_DATA=true`)
| Username | Password | Role |
|---|---|---|
| `admin` | `Admin@2026!` | Super administrator |
| `platform` | `Platform@2026!` | Platform administrator |
| `farmer` | `Farmer@2026!` | Farmer, Sok Lina Family Farm |
| `coop` | `Coop@2026!` | Cooperative agent, Phnom Srok Fruit Cooperative |
| `buyer` | `Buyer@2026!` | Buyer, Dara Fresh Wholesale |
| `household` | `Household@2026!` | Household buyer |
| `moderator` | `Moderator@2026!` | Marketplace moderator |
| `moderator2` | `Moderator@2026!` | Second moderator (appeals) |
| `inspector` | `Inspector@2026!` | Quality inspector |
| `dispatcher` | `Dispatcher@2026!` | Dispatcher |
| `driver` | `Driver@2026!` | Delivery driver |
| `finance` | `Finance@2026!` | Finance officer |
| `auditor` | `Auditor@2026!` | Marketplace auditor |

## Local Development & Verification
```bash
# Backend migrations & full acceptance suite
cd backend
.venv\Scripts\python.exe -m alembic history
.venv\Scripts\python.exe -m pytest -v

# Frontend TypeScript checks
pnpm --dir frontend-web exec tsc --noEmit
pnpm --dir frontend-admin exec tsc --noEmit
```
