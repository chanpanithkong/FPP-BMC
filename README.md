# KampuFarm (KF)

Enterprise full-stack implementation of **ICT BMC KampuFarm SRS v1.0** (`M01`–`M16`), built to `srs-fullstack-builder` production architecture standards. See [docs/TRACEABILITY.md](docs/TRACEABILITY.md) for the complete requirement → code → test map.

## Architecture
- **Public Marketplace Portal (`frontend-web/`, `:3000` / Nginx `:8080`)**: Separated Next.js 15 App Router public portal powered live by `GET /api/v1/public/storefront` (zero hardcoded listings/crops/contacts, zero staff bundles, namespaced `kf_web_*` tokens), trilingual **EN / KM / ZH** with inline SVG country flag dropdown and `/en/*`, `/km/*`, `/zh/*` route prefixes.
- **Staff & Operator Admin Console (`frontend-admin/`, `:3001` / Nginx `:8081`)**: Separated Next.js 15 App Router console with GMS AppShell (sticky collapsible sidebar with scroll preservation, bottom identity card, `PanelLeft` + `Ctrl+K`, Quick Create, OrgSwitcher, FX pill, SVG flag dropdown, Display preferences), period-filtered Recharts executive dashboard (`TODAY | 7D | MTD | YTD`), 3-view **RBAC Matrix** (`Matrix Grid`, `Role Editor`, `Directory`), tabbed Settings & System Health, unified **Report Explorer & Double-Entry Journal**, HID `<50ms` barcode scanner hook, shimmer skeletons, and trilingual **EN / KM / ZH**.
- **Backend (`backend/`)**: FastAPI, async SQLAlchemy 2.0, PostgreSQL 16 + Alembic migrations (`0001_baseline` → `0006_controls`), PostgreSQL row-level security for trader requests, Argon2id + JWT rotation + TOTP 2FA, role × module RBAC, immutable `AuditLog`, MinIO SigV4 presigned URLs, magic-byte & EXIF-stripped uploads, and Khmer/CJK PDF (`WeasyPrint`/`fpdf2`) + Excel (`openpyxl`) exports.
- **Background Worker & Backups**: Standalone Redis 7–coordinated sweep worker (`python -m app.worker`), `pg_backup` daily encrypted backup of the database and the uploaded files (14-day retention), and dual-port Nginx (`nginx/nginx.conf` + production TLS 1.3 `nginx/nginx.tls.conf`).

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
The `pg_backup` service writes three files a day to the volume `pg_backups`: `kampufarm_<time>.db.enc`, `.files.enc` and `.sig`. Set your own `BACKUP_PASSPHRASE` in `.env` first and keep a copy outside the server. **Without it no backup can be opened.** Copy the files to another place regularly: a backup on the same server is lost with the server.

```bash
# make one now, list them, check one
docker compose run --rm pg_backup once
docker compose run --rm --entrypoint ls pg_backup -l /backups
docker compose run --rm --entrypoint restore.sh pg_backup check 20261222_020000

# restore into a new, empty database and a new, empty folder
docker compose exec postgres createdb -U kampufarm_app kampufarm_restored
docker compose run --rm -v kf_restored:/restore -e PGDATABASE=kampufarm_restored --entrypoint restore.sh pg_backup restore 20261222_020000
```
Backups made before 22 December 2026 (`*.dump.gz`) are not encrypted. They stay where they are and are not deleted automatically any more.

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
