# KampuFarm Mobile App (Flutter)

Cross-platform Flutter mobile client for the **KampuFarm (KF)** agricultural marketplace, wired directly to the live FastAPI backend (`/api/v1`).

## Features
- **Live Public Storefront (`GET /api/v1/public/storefront`)**: Verified farm listings, active producing provinces, live KPIs, and operator contacts with zero hardcoded lists.
- **Produce Discovery & Filtering**: Filter by keyword, crop, province, and harvest readiness stage (`AVAILABLE`, `READY`, `GROWING`), with dual-currency USD/KHR pricing.
- **Verified Market Prices & Open Auctions**: Live moderator-verified median price bulletins and active harvest auctions.
- **Authenticated Trading & Field Operations**:
  - Sign-in with JWT access + refresh token rotation and TOTP 2FA support.
  - Organization Switcher (`X-Org-Id`) for multi-organization members.
  - Atomic produce reservation holds (`POST /api/v1/reservations/hold`) with automatic `Idempotency-Key`.
  - My Trades view (Active Reservations, Orders, Shipments) + Harvest Lot Traceability lookup (`POST /api/v1/lot-links/{id}/trace`).
- **Trilingual UI (EN / KM / ZH)** with custom-painted UK, Cambodia, and China flags and Light/Dark Material 3 theme.

## Running the App

1. Ensure the KampuFarm backend is running (`docker compose up -d` in the repo root, exposing port `8080`).
2. Ensure Flutter SDK is installed and on your `PATH` (`flutter doctor`).
3. Generate platform runner folders (if running on Android/iOS/Web for the first time) and install packages:

```bash
cd mobileapp
flutter create . --project-name kampufarm_mobile --org kh.ictbmc.kampufarm
flutter pub get
```

4. Run the app:

```bash
# Android Emulator (defaults to http://10.0.2.2:8080/api/v1)
flutter run

# Physical device or custom LAN IP
flutter run --dart-define=API_BASE_URL=http://192.168.1.10:8080/api/v1

# Static analysis & tests
flutter analyze
flutter test
```

You can also change the backend URL at runtime under **Account → Backend API URL**.
