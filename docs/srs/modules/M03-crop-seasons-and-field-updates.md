# M03 Crop seasons and field updates — build brief

- **Required Capabilities:** crops, seasons, observations, milestones
- **Depends on:** IAM and organization scope
- **Phase:** 1
- **Type:** Core
- **FRs:** 8

## Functional requirements

| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-017 | M | Maintain bilingual product and variety definitions with base units | The system shall maintain bilingual product and variety definitions with base units. Acceptance: AC-017 (Section 22). Trace: Rules: BR-CRP-01; Tables: crops; API: API-CRP-005; UI: UI-CRP-01 |
| FR-018 | M | Preserve historical specifications when a variety is retired | The system shall preserve historical specifications when a variety is retired. Acceptance: AC-018 (Section 22). Trace: Rules: BR-CRP-01; Tables: crops; API: API-CRP-006; UI: UI-CRP-01 |
| FR-019 | M | Link each growing season to one source plot and variety | The system shall link each growing season to one source plot and variety. Acceptance: AC-019 (Section 22). Trace: Rules: BR-CRP-02; Tables: seasons; API: API-CRP-011; UI: UI-CRP-02 |
| FR-020 | M | Block closure until harvest quantities and open commitments reconcile | The system shall block closure until harvest quantities and open commitments reconcile. Acceptance: AC-020 (Section 22). Trace: Rules: BR-CRP-02; Tables: seasons; API: API-CRP-010; UI: UI-CRP-02 |
| FR-021 | M | Record dated field progress with optional photo evidence | The system shall record dated field progress with optional photo evidence. Acceptance: AC-021 (Section 22). Trace: Tables: observations; API: API-CRP-016; UI: UI-CRP-03 |
| FR-022 | M | Append corrections with the original observation reference | The system shall append corrections with the original observation reference. Acceptance: AC-022 (Section 22). Trace: Tables: observations; API: API-CRP-015; UI: UI-CRP-03 |
| FR-023 | M | Schedule grower reminders for forecast review and picking readiness | The system shall schedule grower reminders for forecast review and picking readiness. Acceptance: AC-023 (Section 22). Trace: Tables: milestones; API: API-CRP-021; UI: UI-CRP-04 |
| FR-024 | M | Stop repeated reminders when the task is complete | The system shall stop repeated reminders when the task is complete. Acceptance: AC-024 (Section 22). Trace: Tables: milestones; API: API-CRP-022; UI: UI-CRP-04 |

## Business rules

| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-CRP-01 | Crops | Maintain bilingual product and variety definitions with base units. Two mango varieties retain separate catalog IDs. | Preserve historical specifications when a variety is retired. A prior sale retains its original grade labels. |
| BR-CRP-02 | Seasons | Link each growing season to one source plot and variety. An area of 3 ha fails against a 2 ha plot. | Block closure until harvest quantities and open commitments reconcile. One unresolved promise prevents normal closure. |

## Database tables

### `crops`
_Crops for crop seasons and field updates. Module: M03 Crop seasons and field updates. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| name_km | TEXT | - | N | - | Name km. |
| name_en | TEXT | - | N | - | Name en. |
| variety | TEXT | - | N | - | Variety. |
| base_unit | TEXT | - | N | - | Base unit. |
| grade_scheme | JSONB | - | N | - | Grade scheme. |

### `seasons`
_Seasons for crop seasons and field updates. Module: M03 Crop seasons and field updates. Kind: doc. Status transitions: Appendix H._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version, doc_no and status. |
| plot_id | UUID | FK→plots; IDX | N | - | Reference to plots in this network. |
| crop_id | UUID | FK→crops; IDX | N | - | Reference to crops in this network. |
| planted_on | DATE | - | N | - | Planted on. |
| area_ha | NUMERIC(18,6) | - | N | - | Area ha. Record source precision and unit. |
| owner_id | UUID | FK→users; IDX | N | - | Reference to users in this network. |

### `observations`
_Observations for crop seasons and field updates. Module: M03 Crop seasons and field updates. Kind: ledger._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "ledger": UUID id, tenant_id, created_at, created_by, organization scope as applicable; immutable event. |
| season_id | UUID | FK→seasons; IDX | N | - | Reference to seasons in this network. |
| stage | TEXT | - | N | - | Stage. |
| observed_on | DATE | - | N | - | Observed on. |
| note | TEXT | - | Y | - | Note. |
| photo_ref | TEXT | IDX | Y | - | Photo ref. |
| actor_id | UUID | FK→users; IDX | N | - | Reference to users in this network. |
| prior_id | UUID | FK→observations; IDX | Y | - | Reference to observations in this network. |

### `milestones`
_Milestones for crop seasons and field updates. Module: M03 Crop seasons and field updates. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| season_id | UUID | FK→seasons; IDX | N | - | Reference to seasons in this network. |
| kind | TEXT | - | N | - | Kind. |
| target_on | DATE | - | N | - | Target on. |
| owner_id | UUID | FK→users; IDX | N | - | Reference to users in this network. |
| completed_at | TIMESTAMPTZ | IDX | Y | - | Completed at. UTC instant. |

## Status transitions

| Document table | Module | Allowed transitions |
|---|---|---|
| seasons | M03 Crop seasons and field updates | open → harvesting → closed |

## API endpoints

| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-CRP-001 | GET | /api/v1/crops | List crops (paged, filtered, sorted, scoped). | crp.crops:V | Query: page, page_size, sort, filter, q → 200 Page[CropListItem]; 401/403/422. |
| API-CRP-002 | POST | /api/v1/crops | Create crops (draft for documents). | crp.crops:C | CropCreate → 201 CropRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-CRP-003 | GET | /api/v1/crops/{id} | Get one crops with lines and links. | crp.crops:V | → 200 CropRead; 404. |
| API-CRP-004 | PATCH | /api/v1/crops/{id} | Update crops (draft/editable fields only). | crp.crops:U | CropUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-CRP-005 | POST | /api/v1/crops/{id}/publish | Publish action on crops. | crp.crops:M | PublishRequest (source ID, version where applicable, parameters) → 200 CropRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-CRP-006 | POST | /api/v1/crops/{id}/retire | Retire action on crops. | crp.crops:M | RetireRequest (source ID, version where applicable, parameters) → 200 CropRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-CRP-007 | GET | /api/v1/crops/{id}/history | Read-only view "history" of crops. | crp.crops:V | Query parameters → 200 HistoryResponse. |
| API-CRP-008 | GET | /api/v1/seasons | List seasons (paged, filtered, sorted, scoped). | crp.seasons:V | Query: page, page_size, sort, filter, q → 200 Page[SeasonListItem]; 401/403/422. |
| API-CRP-009 | GET | /api/v1/seasons/{id} | Get one seasons with lines and links. | crp.seasons:V | → 200 SeasonRead; 404. |
| API-CRP-010 | POST | /api/v1/seasons/{id}/close | Close action on seasons. | crp.seasons:M | CloseRequest (source ID, version where applicable, parameters) → 200 SeasonRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-CRP-011 | POST | /api/v1/seasons/open | Open action on seasons. | crp.seasons:M | OpenRequest (source ID, version where applicable, parameters) → 200 SeasonRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-CRP-012 | GET | /api/v1/seasons/{id}/history | Read-only view "history" of seasons. | crp.seasons:V | Query parameters → 200 HistoryResponse. |
| API-CRP-013 | GET | /api/v1/observations | List observations (paged, filtered, sorted, scoped). | crp.observations:V | Query: page, page_size, sort, filter, q → 200 Page[ObservationListItem]; 401/403/422. |
| API-CRP-014 | GET | /api/v1/observations/{id} | Get one observations with lines and links. | crp.observations:V | → 200 ObservationRead; 404. |
| API-CRP-015 | POST | /api/v1/observations/{id}/correct | Correct action on observations. | crp.observations:M | CorrectRequest (source ID, version where applicable, parameters) → 200 ObservationRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-CRP-016 | POST | /api/v1/observations/record | Record action on observations. | crp.observations:M | RecordRequest (source ID, version where applicable, parameters) → 200 ObservationRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-CRP-017 | GET | /api/v1/milestones | List milestones (paged, filtered, sorted, scoped). | crp.milestones:V | Query: page, page_size, sort, filter, q → 200 Page[MilestoneListItem]; 401/403/422. |
| API-CRP-018 | POST | /api/v1/milestones | Create milestones (draft for documents). | crp.milestones:C | MilestoneCreate → 201 MilestoneRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-CRP-019 | GET | /api/v1/milestones/{id} | Get one milestones with lines and links. | crp.milestones:V | → 200 MilestoneRead; 404. |
| API-CRP-020 | PATCH | /api/v1/milestones/{id} | Update milestones (draft/editable fields only). | crp.milestones:U | MilestoneUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-CRP-021 | POST | /api/v1/milestones/{id}/schedule | Schedule action on milestones. | crp.milestones:M | ScheduleRequest (source ID, version where applicable, parameters) → 200 MilestoneRead; 409 INVALID_STATE, 422. |
| API-CRP-022 | POST | /api/v1/milestones/{id}/complete | Complete action on milestones. | crp.milestones:M | CompleteRequest (source ID, version where applicable, parameters) → 200 MilestoneRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-CRP-023 | GET | /api/v1/milestones/{id}/history | Read-only view "history" of milestones. | crp.milestones:V | Query parameters → 200 HistoryResponse. |

## UI screens

| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-CRP-01 | Crop seasons and field updates > Crops | /crp/crops | Maintain bilingual product and variety definitions with base units. | List and record detail. Show name km, name en, variety, base unit, grade scheme. | Filter, Inspect, publish, retire | crp.crops: API-CRP-001–007 |
| UI-CRP-02 | Crop seasons and field updates > Seasons | /crp/seasons | Link each growing season to one source plot and variety. | List and record detail. Show plot id, crop id, planted on, area ha, owner id. | Filter, Inspect, open, close | crp.seasons: API-CRP-008–012 |
| UI-CRP-03 | Crop seasons and field updates > Observations | /crp/observations | Record dated field progress with optional photo evidence. | List and record detail. Show season id, stage, observed on, note, photo ref, actor id. | Filter, Inspect, record, correct | crp.observations: API-CRP-013–016 |
| UI-CRP-04 | Crop seasons and field updates > Milestones | /crp/milestones | Schedule grower reminders for forecast review and picking readiness. | List and record detail. Show season id, kind, target on, owner id, completed at. | Filter, Inspect, schedule, complete | crp.milestones: API-CRP-017–023 |

## Acceptance criteria

| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-017 | Maintain bilingual product and variety definitions with base units | FR-017; BR-CRP-01 | Two mango varieties retain separate catalog IDs. |
| AC-018 | Preserve historical specifications when a variety is retired | FR-018; BR-CRP-01 | A prior sale retains its original grade labels. |
| AC-019 | Link each growing season to one source plot and variety | FR-019; BR-CRP-02 | An area of 3 ha fails against a 2 ha plot. |
| AC-020 | Block closure until harvest quantities and open commitments reconcile | FR-020; BR-CRP-02 | One unresolved promise prevents normal closure. |
| AC-021 | Record dated field progress with optional photo evidence | FR-021 | A flowering update records observation and submission time separately. |
| AC-022 | Append corrections with the original observation reference | FR-022 | A revised growth stage keeps the earlier entry. |
| AC-023 | Schedule grower reminders for forecast review and picking readiness | FR-023 | A review due 8 January appears in the responsible grower's agenda. |
| AC-024 | Stop repeated reminders when the task is complete | FR-024 | Completing the review suppresses the next pending reminder. |

## Traceability

| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-017 | Maintain bilingual product and variety definitions with base units | 1 | BR-CRP-01 | crops | API-CRP-005 | UI-CRP-01 | AC-017 | AT-017 ; TS-009 |
| FR-018 | Preserve historical specifications when a variety is retired | 1 | BR-CRP-01 | crops | API-CRP-006 | UI-CRP-01 | AC-018 | AT-018 |
| FR-019 | Link each growing season to one source plot and variety | 1 | BR-CRP-02 | seasons | API-CRP-011 | UI-CRP-02 | AC-019 | AT-019 ; TS-010 |
| FR-020 | Block closure until harvest quantities and open commitments reconcile | 1 | BR-CRP-02 | seasons | API-CRP-010 | UI-CRP-02 | AC-020 | AT-020 |
| FR-021 | Record dated field progress with optional photo evidence | 1 | — | observations | API-CRP-016 | UI-CRP-03 | AC-021 | AT-021 ; TS-011 |
| FR-022 | Append corrections with the original observation reference | 1 | — | observations | API-CRP-015 | UI-CRP-03 | AC-022 | AT-022 |
| FR-023 | Schedule grower reminders for forecast review and picking readiness | 1 | — | milestones | API-CRP-021 | UI-CRP-04 | AC-023 | AT-023 ; TS-012 |
| FR-024 | Stop repeated reminders when the task is complete | 1 | — | milestones | API-CRP-022 | UI-CRP-04 | AC-024 | AT-024 |
