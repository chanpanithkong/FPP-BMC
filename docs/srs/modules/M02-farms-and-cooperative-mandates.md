# M02 Farms and cooperative mandates — build brief

- **Required Capabilities:** farms, plots, locations, mandates
- **Depends on:** IAM and organization scope
- **Phase:** 1
- **Type:** Core
- **FRs:** 8

## Functional requirements

| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-009 | M | Register each producing farm under a verified seller | The system shall register each producing farm under a verified seller. Acceptance: AC-009 (Section 22). Trace: Rules: BR-FAR-01; Tables: farms; API: API-FAR-004; UI: UI-FAR-01 |
| FR-010 | M | Expose only the approved public location | The system shall expose only the approved public location. Acceptance: AC-010 (Section 22). Trace: Rules: BR-FAR-01; Tables: farms; API: API-FAR-003; UI: UI-FAR-01 |
| FR-011 | M | Maintain plot areas and unique local block codes | The system shall maintain plot areas and unique local block codes. Acceptance: AC-011 (Section 22). Trace: Rules: BR-FAR-02; Tables: plots; API: API-FAR-009; UI: UI-FAR-02 |
| FR-012 | M | Retain historical crop links after plot retirement | The system shall retain historical crop links after plot retirement. Acceptance: AC-012 (Section 22). Trace: Rules: BR-FAR-02; Tables: plots; API: API-FAR-008; UI: UI-FAR-02 |
| FR-013 | M | Validate farmer-supplied pickup coordinates and landmark | The system shall validate farmer-supplied pickup coordinates and landmark. Acceptance: AC-013 (Section 22). Trace: Tables: locations; API: API-FAR-015; UI: UI-FAR-03 |
| FR-014 | M | Reveal precise collection directions only to authorized parties | The system shall reveal precise collection directions only to authorized parties. Acceptance: AC-014 (Section 22). Trace: Tables: locations; API: API-FAR-016; UI: UI-FAR-03 |
| FR-015 | M | Constrain cooperative selling to signed scope and quantities | The system shall constrain cooperative selling to signed scope and quantities. Acceptance: AC-015 (Section 22). Trace: Rules: BR-FAR-04; Tables: mandates; API: API-FAR-022; UI: UI-FAR-04 |
| FR-016 | M | Stop new commitments immediately upon revocation | The system shall stop new commitments immediately upon revocation. Acceptance: AC-016 (Section 22). Trace: Rules: BR-FAR-04; Tables: mandates; API: API-FAR-023; UI: UI-FAR-04 |

## Business rules

| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-FAR-01 | Farms | Register each producing farm under a verified seller. An approved producer can publish two farms with separate identities. | Expose only the approved public location. Searching for mangoes returns a commune without the exact farm pin. |
| BR-FAR-02 | Plots | Maintain plot areas and unique local block codes. The same farm cannot register plot P01 twice. | Retain historical crop links after plot retirement. A retired plot cannot start a new season but prior deliveries remain traceable. |
| BR-FAR-04 | Mandates | Constrain cooperative selling to signed scope and quantities. A mango-only mandate cannot publish a rice offer. | Stop new commitments immediately upon revocation. Existing signed agreements remain assigned for resolution. |

## Database tables

### `farms`
_Farms for farms and cooperative mandates. Module: M02 Farms and cooperative mandates. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| organization_id | UUID | FK→organizations; IDX | N | - | Reference to organizations in this network. |
| display_name | TEXT | - | N | - | Display name. |
| province | TEXT | - | N | - | Province. |
| district | TEXT | - | N | - | District. |
| commune | TEXT | - | N | - | Commune. |
| public_area | TEXT | - | N | - | Public area. |
| verified | BOOLEAN | - | N | - | Verified. |

### `plots`
_Plots for farms and cooperative mandates. Module: M02 Farms and cooperative mandates. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| farm_id | UUID | FK→farms; IDX | N | - | Reference to farms in this network. |
| plot_code | TEXT | IDX | N | - | Plot code. |
| area_ha | NUMERIC(18,6) | - | N | - | Area ha. Record source precision and unit. |
| land_ref | TEXT | IDX | Y | - | Land ref. |
| active | BOOLEAN | - | N | - | Active. |

### `locations`
_Locations for farms and cooperative mandates. Module: M02 Farms and cooperative mandates. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| farm_id | UUID | FK→farms; IDX | N | - | Reference to farms in this network. |
| latitude | NUMERIC(18,8) | - | N | - | Latitude. Store exact rate at event time. |
| longitude | NUMERIC(18,8) | - | N | - | Longitude. Store exact rate at event time. |
| instructions | TEXT | - | Y | - | Instructions. |
| permitted_from | TIMESTAMPTZ | - | Y | - | Permitted from. UTC instant. |
| consent_ref | TEXT | IDX | Y | - | Consent ref. |

### `mandates`
_Mandates for farms and cooperative mandates. Module: M02 Farms and cooperative mandates. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| farm_id | UUID | FK→farms; IDX | N | - | Reference to farms in this network. |
| agent_id | UUID | FK→organizations; IDX | N | - | Reference to organizations in this network. |
| crop_scope | JSONB | - | N | - | Crop scope. |
| starts_on | DATE | - | N | - | Starts on. |
| ends_on | DATE | - | N | - | Ends on. |
| limits | JSONB | - | N | - | Limits. |

## API endpoints

| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-FAR-001 | GET | /api/v1/farms | List farms (paged, filtered, sorted, scoped). | far.farms:V | Query: page, page_size, sort, filter, q → 200 Page[FarmListItem]; 401/403/422. |
| API-FAR-002 | GET | /api/v1/farms/{id} | Get one farms with lines and links. | far.farms:V | → 200 FarmRead; 404. |
| API-FAR-003 | POST | /api/v1/farms/{id}/publish | Publish action on farms. | far.farms:M | PublishRequest (source ID, version where applicable, parameters) → 200 FarmRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-FAR-004 | POST | /api/v1/farms/register | Register action on farms. | far.farms:M | RegisterRequest (source ID, version where applicable, parameters) → 200 FarmRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-FAR-005 | GET | /api/v1/farms/{id}/history | Read-only view "history" of farms. | far.farms:V | Query parameters → 200 HistoryResponse. |
| API-FAR-006 | GET | /api/v1/plots | List plots (paged, filtered, sorted, scoped). | far.plots:V | Query: page, page_size, sort, filter, q → 200 Page[PlotListItem]; 401/403/422. |
| API-FAR-007 | GET | /api/v1/plots/{id} | Get one plots with lines and links. | far.plots:V | → 200 PlotRead; 404. |
| API-FAR-008 | POST | /api/v1/plots/{id}/retire | Retire action on plots. | far.plots:M | RetireRequest (source ID, version where applicable, parameters) → 200 PlotRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-FAR-009 | POST | /api/v1/plots/register | Register action on plots. | far.plots:M | RegisterRequest (source ID, version where applicable, parameters) → 200 PlotRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-FAR-010 | GET | /api/v1/plots/{id}/history | Read-only view "history" of plots. | far.plots:V | Query parameters → 200 HistoryResponse. |
| API-FAR-011 | GET | /api/v1/locations | List locations (paged, filtered, sorted, scoped). | far.locations:V | Query: page, page_size, sort, filter, q → 200 Page[LocationListItem]; 401/403/422. |
| API-FAR-012 | POST | /api/v1/locations | Create locations (draft for documents). | far.locations:C | LocationCreate → 201 LocationRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-FAR-013 | GET | /api/v1/locations/{id} | Get one locations with lines and links. | far.locations:V | → 200 LocationRead; 404. |
| API-FAR-014 | PATCH | /api/v1/locations/{id} | Update locations (draft/editable fields only). | far.locations:U | LocationUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-FAR-015 | POST | /api/v1/locations/{id}/verify | Verify action on locations. | far.locations:M | VerifyRequest (source ID, version where applicable, parameters) → 200 LocationRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-FAR-016 | POST | /api/v1/locations/{id}/share | Share action on locations. | far.locations:M | ShareRequest (source ID, version where applicable, parameters) → 200 LocationRead; 409 INVALID_STATE, 422. |
| API-FAR-017 | GET | /api/v1/locations/{id}/history | Read-only view "history" of locations. | far.locations:V | Query parameters → 200 HistoryResponse. |
| API-FAR-018 | GET | /api/v1/mandates | List mandates (paged, filtered, sorted, scoped). | far.mandates:V | Query: page, page_size, sort, filter, q → 200 Page[MandateListItem]; 401/403/422. |
| API-FAR-019 | POST | /api/v1/mandates | Create mandates (draft for documents). | far.mandates:C | MandateCreate → 201 MandateRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-FAR-020 | GET | /api/v1/mandates/{id} | Get one mandates with lines and links. | far.mandates:V | → 200 MandateRead; 404. |
| API-FAR-021 | PATCH | /api/v1/mandates/{id} | Update mandates (draft/editable fields only). | far.mandates:U | MandateUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-FAR-022 | POST | /api/v1/mandates/{id}/approve | Check approval limit and separation of duties before recording the decision. | far.mandates:M | ApproveRequest (source ID, version where applicable, parameters) → 200 MandateRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-FAR-023 | POST | /api/v1/mandates/{id}/revoke | Revoke action on mandates. | far.mandates:M | RevokeRequest (source ID, version where applicable, reason) → 200 MandateRead; 409 INVALID_STATE, 422. |
| API-FAR-024 | GET | /api/v1/mandates/{id}/history | Read-only view "history" of mandates. | far.mandates:V | Query parameters → 200 HistoryResponse. |

## UI screens

| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-FAR-01 | Farms and cooperative mandates > Farms | /far/farms | Register each producing farm under a verified seller. | List and record detail. Show organization id, display name, province, district, commune, public area. | Filter, Inspect, register, publish | far.farms: API-FAR-001–005 |
| UI-FAR-02 | Farms and cooperative mandates > Plots | /far/plots | Maintain plot areas and unique local block codes. | List and record detail. Show farm id, plot code, area ha, land ref, active. | Filter, Inspect, register, retire | far.plots: API-FAR-006–010 |
| UI-FAR-03 | Farms and cooperative mandates > Locations | /far/locations | Validate farmer-supplied pickup coordinates and landmark. | List and record detail. Show farm id, latitude, longitude, instructions, permitted from, consent ref. | Filter, Inspect, verify, share | far.locations: API-FAR-011–017 |
| UI-FAR-04 | Farms and cooperative mandates > Mandates | /far/mandates | Constrain cooperative selling to signed scope and quantities. | List and record detail. Show farm id, agent id, crop scope, starts on, ends on, limits. | Filter, Inspect, approve, revoke | far.mandates: API-FAR-018–024 |

## Acceptance criteria

| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-009 | Register each producing farm under a verified seller | FR-009; BR-FAR-01 | An approved producer can publish two farms with separate identities. |
| AC-010 | Expose only the approved public location | FR-010; BR-FAR-01 | Searching for mangoes returns a commune without the exact farm pin. |
| AC-011 | Maintain plot areas and unique local block codes | FR-011; BR-FAR-02 | The same farm cannot register plot P01 twice. |
| AC-012 | Retain historical crop links after plot retirement | FR-012; BR-FAR-02 | A retired plot cannot start a new season but prior deliveries remain traceable. |
| AC-013 | Validate farmer-supplied pickup coordinates and landmark | FR-013 | An invalid latitude is rejected before dispatch. |
| AC-014 | Reveal precise collection directions only to authorized parties | FR-014 | An unselected bidder cannot retrieve the pickup pin. |
| AC-015 | Constrain cooperative selling to signed scope and quantities | FR-015; BR-FAR-04 | A mango-only mandate cannot publish a rice offer. |
| AC-016 | Stop new commitments immediately upon revocation | FR-016; BR-FAR-04 | Existing signed agreements remain assigned for resolution. |

## Traceability

| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-009 | Register each producing farm under a verified seller | 1 | BR-FAR-01 | farms | API-FAR-004 | UI-FAR-01 | AC-009 | AT-009 ; TS-005, TS-068 |
| FR-010 | Expose only the approved public location | 1 | BR-FAR-01 | farms | API-FAR-003 | UI-FAR-01 | AC-010 | AT-010 |
| FR-011 | Maintain plot areas and unique local block codes | 1 | BR-FAR-02 | plots | API-FAR-009 | UI-FAR-02 | AC-011 | AT-011 ; TS-006 |
| FR-012 | Retain historical crop links after plot retirement | 1 | BR-FAR-02 | plots | API-FAR-008 | UI-FAR-02 | AC-012 | AT-012 |
| FR-013 | Validate farmer-supplied pickup coordinates and landmark | 1 | — | locations | API-FAR-015 | UI-FAR-03 | AC-013 | AT-013 ; TS-007, TS-068, TS-087 |
| FR-014 | Reveal precise collection directions only to authorized parties | 1 | — | locations | API-FAR-016 | UI-FAR-03 | AC-014 | AT-014 |
| FR-015 | Constrain cooperative selling to signed scope and quantities | 1 | BR-FAR-04 | mandates | API-FAR-022 | UI-FAR-04 | AC-015 | AT-015 ; TS-008, TS-067 |
| FR-016 | Stop new commitments immediately upon revocation | 1 | BR-FAR-04 | mandates | API-FAR-023 | UI-FAR-04 | AC-016 | AT-016 |
