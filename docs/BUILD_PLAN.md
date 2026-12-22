# Build plan — KampuFarm (KF)

Order: platform foundation (done by the template) → modules phase by phase, respecting `Depends on`.
Inside a phase build master-data modules before transactional ones.

## Phase 1
- [x] **M01 Marketplace access** — depends on: Network setup; type: Core; brief: `docs/srs/modules/M01-*.md`
- [x] **M02 Farms and cooperative mandates** — depends on: IAM and organization scope; type: Core; brief: `docs/srs/modules/M02-*.md`
- [x] **M03 Crop seasons and field updates** — depends on: IAM and organization scope; type: Core; brief: `docs/srs/modules/M03-*.md`
- [x] **M04 Harvest forecasting and capacity** — depends on: IAM and organization scope; type: Core; brief: `docs/srs/modules/M04-*.md`
- [x] **M05 Produce listings and discovery** — depends on: IAM and organization scope; type: Core; brief: `docs/srs/modules/M05-*.md`
- [x] **M06 Buyer demand and market prices** — depends on: IAM and organization scope; type: Core; brief: `docs/srs/modules/M06-*.md`
- [x] **M07 Offers and competitive bidding** — depends on: IAM and organization scope; type: Core; brief: `docs/srs/modules/M07-*.md`
- [x] **M08 Advance reservations and orders** — depends on: IAM and organization scope; type: Core; brief: `docs/srs/modules/M08-*.md`
- [x] **M09 Farm purchase agreements** — depends on: IAM and organization scope; type: Core; brief: `docs/srs/modules/M09-*.md`
- [x] **M10 Harvest lots and traceability** — depends on: IAM and organization scope; type: Core; brief: `docs/srs/modules/M10-*.md`
- [x] **M11 Grading and quantity acceptance** — depends on: IAM and organization scope; type: Core; brief: `docs/srs/modules/M11-*.md`
- [x] **M12 Collection and delivery** — depends on: IAM and organization scope; type: Core; brief: `docs/srs/modules/M12-*.md`
- [x] **M13 Deposits and final settlement** — depends on: IAM and organization scope; type: Core; brief: `docs/srs/modules/M13-*.md`
- [x] **M14 Reputation and case management** — depends on: IAM and organization scope; type: Core; brief: `docs/srs/modules/M14-*.md`
- [x] **M15 Harvest alerts and Telegram** — depends on: IAM and organization scope; type: Core; brief: `docs/srs/modules/M15-*.md`
- [x] **M16 Analytics and governance** — depends on: IAM and organization scope; type: Core; brief: `docs/srs/modules/M16-*.md`

## After phase 1
- [x] Docker start checked from an empty installation; backup and restore tried once
- [x] Entry in kilograms or tonnes (LOC-05) and harvest bulletin PDF
- [x] Load check at pilot size, results in `docs/TRACEABILITY.md`
- [x] Full `srs-fullstack-builder` architecture upgrade: separated `frontend-web` (:8080) & `frontend-admin` (:8081), zero-PII `/api/v1/public/storefront`, Redis 7 + standalone `worker`, `/api/v1/system/health` & `/system/backup/export`, `/api/v1/reports/journal`, 3-view RBAC Matrix, trilingual EN/KM/ZH with SVG flag switcher, and production `.env.production.example`
- [x] SRS gaps closed on 22 December 2026: row-level security, nightly checks, exchange rate history, import, encrypted backups, offline field updates, maps, Khmer first (list in `docs/TRACEABILITY.md`)
- [x] Last technical SRS items: backups that lose at most minutes (NFR-35), certificate badges on lots (SEC-13), clean-up that respects open cases (SEC-23), request limits in Redis (12.3)
- [ ] External / go-live only: multi-server double-load test (`NFR-09`), SMS gateway, bank KHQR contract, and Telegram bot token (tracked in `docs/TRACEABILITY.md`)
