# M04 Harvest forecasting and capacity — build brief

- **Required Capabilities:** forecasts, supply pools, shortfalls, readiness
- **Depends on:** IAM and organization scope
- **Phase:** 1
- **Type:** Core
- **FRs:** 10

## Functional requirements

| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-025 | M | Publish a farmer-confirmed expected quantity and harvest window | The system shall publish a farmer-confirmed expected quantity and harvest window. Acceptance: AC-025 (Section 22). Trace: Rules: BR-HVT-01; Tables: forecasts; API: API-HVT-005; UI: UI-HVT-01, UI-HVT-05 |
| FR-026 | M | Retain prior forecasts and identify changed delivery windows | The system shall retain prior forecasts and identify changed delivery windows. Acceptance: AC-026 (Section 22). Trace: Rules: BR-HVT-01; Tables: forecasts; API: API-HVT-006; UI: UI-HVT-01, UI-HVT-05 |
| FR-027 | M | Calculate shared availability across direct and cooperative listings | The system shall calculate shared availability across direct and cooperative listings. Acceptance: AC-027 (Section 22). Trace: Rules: BR-HVT-02; Tables: supply_pools; API: API-HVT-012; UI: UI-HVT-02, UI-HVT-05 |
| FR-028 | M | Freeze new commitments when revised capacity is insufficient | The system shall freeze new commitments when revised capacity is insufficient. Acceptance: AC-028 (Section 22). Trace: Rules: BR-HVT-02; Tables: supply_pools; API: API-HVT-013; UI: UI-HVT-02, UI-HVT-05 |
| FR-029 | M | Flag affected agreements without reducing promised quantities unilaterally | The system shall flag affected agreements without reducing promised quantities unilaterally. Acceptance: AC-029 (Section 22). Trace: Tables: shortfalls; API: API-HVT-018; UI: UI-HVT-03 |
| FR-030 | M | Require buyer consent to reduced quantities or revised dates | The system shall require buyer consent to reduced quantities or revised dates. Acceptance: AC-030 (Section 22). Trace: Tables: shortfalls; API: API-HVT-017; UI: UI-HVT-03 |
| FR-031 | M | Require a farmer action before announcing harvest readiness | The system shall require a farmer action before announcing harvest readiness. Acceptance: AC-031 (Section 22). Trace: Rules: BR-HVT-04; Tables: readiness; API: API-HVT-024; UI: UI-HVT-04, UI-HVT-05 |
| FR-032 | M | Notify affected buyers when readiness is withdrawn | The system shall notify affected buyers when readiness is withdrawn. Acceptance: AC-032 (Section 22). Trace: Rules: BR-HVT-04; Tables: readiness; API: API-HVT-025; UI: UI-HVT-04, UI-HVT-05 |
| FR-033 | M | Replace forecast capacity with final measured supply when picking closes | The system shall replace forecast capacity with final measured supply when picking closes. Acceptance: AC-033 (Section 22). Trace: Tables: supply_pools; API: API-HVT-012; UI: UI-HVT-02, UI-HVT-05 |
| FR-034 | M | Cancel obsolete reminders and publish one revision notice to each affected subscriber | The system shall cancel obsolete reminders and publish one revision notice to each affected subscriber. Acceptance: AC-034 (Section 22). Trace: Tables: forecasts; API: API-HVT-006; UI: UI-HVT-01, UI-HVT-05 |

## Business rules

| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-HVT-01 | Forecasts | Publish a farmer-confirmed expected quantity and harvest window. 10,000 kg at a 10% reserve exposes at most 9,000 kg for advance commitments. | Retain prior forecasts and identify changed delivery windows. Moving 15 January to 22 January produces one dated revision notice. |
| BR-HVT-02 | Supply pools | Calculate shared availability across direct and cooperative listings. 9,000 kg capacity less 2,000 kg committed leaves 7,000 kg available. | Freeze new commitments when revised capacity is insufficient. A cap of 1,800 kg against 2,000 kg promised displays zero available and 200 kg at risk. |
| BR-HVT-04 | Readiness | Require a farmer action before announcing harvest readiness. Reaching the forecast date alone creates no ready alert. | Notify affected buyers when readiness is withdrawn. A withdrawal removes the ready badge and queues a correction. |

## Database tables

### `forecasts`
_Forecasts for harvest forecasting and capacity. Module: M04 Harvest forecasting and capacity. Kind: doc. Status transitions: Appendix H._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version, doc_no and status. |
| season_id | UUID | FK→seasons; IDX | N | - | Reference to seasons in this network. |
| revision | INTEGER | - | N | - | Revision. |
| start_on | DATE | - | N | - | Start on. |
| end_on | DATE | - | N | - | End on. |
| estimate | NUMERIC(18,6) | - | N | - | Estimate. Record source precision and unit. |
| reserve_rate | NUMERIC(18,8) | - | N | - | Reserve rate. Store exact rate at event time. |
| source | TEXT | - | N | - | Source. |
| confirmed_at | TIMESTAMPTZ | IDX | Y | - | Confirmed at. UTC instant. |
| prior_id | UUID | FK→forecasts; IDX | Y | - | Reference to forecasts in this network. |
| method_notes | TEXT | - | Y | - | Method notes. |

### `supply_pools`
_Supply pools for harvest forecasting and capacity. Module: M04 Harvest forecasting and capacity. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| season_id | UUID | FK→seasons; IDX | N | - | Reference to seasons in this network. |
| forecast_id | UUID | FK→forecasts; IDX | N | - | Reference to forecasts in this network. |
| phase | TEXT | - | N | - | Phase. |
| cap | NUMERIC(18,6) | - | N | - | Cap. Record source precision and unit. |
| held | NUMERIC(18,6) | - | N | - | Held. Record source precision and unit. |
| committed | NUMERIC(18,6) | - | N | - | Committed. Record source precision and unit. |
| consumed | NUMERIC(18,6) | - | N | - | Consumed. Record source precision and unit. |
| blocked | NUMERIC(18,6) | - | N | - | Blocked. Record source precision and unit. |
| seq | INTEGER | - | N | - | Seq. |
| revision | INTEGER | - | N | - | Revision. |

### `shortfalls`
_Shortfalls for harvest forecasting and capacity. Module: M04 Harvest forecasting and capacity. Kind: doc. Status transitions: Appendix H._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version, doc_no and status. |
| pool_id | UUID | FK→supply_pools; IDX | N | - | Reference to supply pools in this network. |
| agreement_id | UUID | FK→agreements; IDX | N | - | Reference to agreements in this network. |
| deficit | NUMERIC(18,6) | - | N | - | Deficit. Record source precision and unit. |
| proposal | JSONB | - | N | - | Proposal. |
| decision | TEXT | - | Y | - | Decision. |
| due_at | TIMESTAMPTZ | IDX | N | - | Due at. UTC instant. |
| resolution_ref | TEXT | IDX | Y | - | Resolution ref. |

### `readiness`
_Readiness for harvest forecasting and capacity. Module: M04 Harvest forecasting and capacity. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| forecast_id | UUID | FK→forecasts; IDX | N | - | Reference to forecasts in this network. |
| evidence_ref | TEXT | IDX | Y | - | Evidence ref. |
| available_on | DATE | - | N | - | Available on. |
| confirmed_by | UUID | FK→users; IDX | N | - | Reference to users in this network. |
| confirmed_at | TIMESTAMPTZ | IDX | N | - | Confirmed at. UTC instant. |

## Status transitions

| Document table | Module | Allowed transitions |
|---|---|---|
| forecasts | M04 Harvest forecasting and capacity | draft → published → superseded; published → withdrawn |
| shortfalls | M04 Harvest forecasting and capacity | open → proposed → resolved; proposed → disputed → resolved |

## API endpoints

| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-HVT-001 | GET | /api/v1/forecasts | List forecasts (paged, filtered, sorted, scoped). | hvt.forecasts:V | Query: page, page_size, sort, filter, q → 200 Page[ForecastListItem]; 401/403/422. |
| API-HVT-002 | POST | /api/v1/forecasts | Create forecasts (draft for documents). | hvt.forecasts:C | ForecastCreate → 201 ForecastRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-HVT-003 | GET | /api/v1/forecasts/{id} | Get one forecasts with lines and links. | hvt.forecasts:V | → 200 ForecastRead; 404. |
| API-HVT-004 | PATCH | /api/v1/forecasts/{id} | Update forecasts (draft/editable fields only). | hvt.forecasts:U | ForecastUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-HVT-005 | POST | /api/v1/forecasts/{id}/publish | Publish action on forecasts. | hvt.forecasts:M | PublishRequest (source ID, version where applicable, parameters) → 200 ForecastRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-HVT-006 | POST | /api/v1/forecasts/{id}/revise | Revise action on forecasts. | hvt.forecasts:M | ReviseRequest (source ID, version where applicable, parameters) → 200 ForecastRead; 409 INVALID_STATE, 422. |
| API-HVT-007 | GET | /api/v1/forecasts/{id}/history | Read-only view "history" of forecasts. | hvt.forecasts:V | Query parameters → 200 HistoryResponse. |
| API-HVT-008 | GET | /api/v1/supply-pools | List supply pools (paged, filtered, sorted, scoped). | hvt.supply_pools:V | Query: page, page_size, sort, filter, q → 200 Page[SupplyPoolListItem]; 401/403/422. |
| API-HVT-009 | POST | /api/v1/supply-pools | Create supply pools (draft for documents). | hvt.supply_pools:C | SupplyPoolCreate → 201 SupplyPoolRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-HVT-010 | GET | /api/v1/supply-pools/{id} | Get one supply pools with lines and links. | hvt.supply_pools:V | → 200 SupplyPoolRead; 404. |
| API-HVT-011 | PATCH | /api/v1/supply-pools/{id} | Update supply pools (draft/editable fields only). | hvt.supply_pools:U | SupplyPoolUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-HVT-012 | POST | /api/v1/supply-pools/{id}/calculate | Compute all applicable amounts from versioned inputs on the server. | hvt.supply_pools:M | CalculateRequest (source ID, version where applicable, parameters) → 200 SupplyPoolRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-HVT-013 | POST | /api/v1/supply-pools/{id}/freeze | Freeze action on supply pools. | hvt.supply_pools:M | FreezeRequest (source ID, version where applicable, parameters) → 200 SupplyPoolRead; 409 INVALID_STATE, 422. |
| API-HVT-014 | GET | /api/v1/supply-pools/{id}/history | Read-only view "history" of supply pools. | hvt.supply_pools:V | Query parameters → 200 HistoryResponse. |
| API-HVT-015 | GET | /api/v1/shortfalls | List shortfalls (paged, filtered, sorted, scoped). | hvt.shortfalls:V | Query: page, page_size, sort, filter, q → 200 Page[ShortfallListItem]; 401/403/422. |
| API-HVT-016 | GET | /api/v1/shortfalls/{id} | Get one shortfalls with lines and links. | hvt.shortfalls:V | → 200 ShortfallRead; 404. |
| API-HVT-017 | POST | /api/v1/shortfalls/{id}/resolve | Resolve action on shortfalls. | hvt.shortfalls:M | ResolveRequest (source ID, version where applicable, parameters) → 200 ShortfallRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-HVT-018 | POST | /api/v1/shortfalls/open | Open action on shortfalls. | hvt.shortfalls:M | OpenRequest (source ID, version where applicable, parameters) → 200 ShortfallRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-HVT-019 | GET | /api/v1/shortfalls/{id}/history | Read-only view "history" of shortfalls. | hvt.shortfalls:V | Query parameters → 200 HistoryResponse. |
| API-HVT-020 | GET | /api/v1/readiness | List readiness (paged, filtered, sorted, scoped). | hvt.readiness:V | Query: page, page_size, sort, filter, q → 200 Page[ReadinesListItem]; 401/403/422. |
| API-HVT-021 | POST | /api/v1/readiness | Create readiness (draft for documents). | hvt.readiness:C | ReadinesCreate → 201 ReadinesRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-HVT-022 | GET | /api/v1/readiness/{id} | Get one readiness with lines and links. | hvt.readiness:V | → 200 ReadinesRead; 404. |
| API-HVT-023 | PATCH | /api/v1/readiness/{id} | Update readiness (draft/editable fields only). | hvt.readiness:U | ReadinesUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-HVT-024 | POST | /api/v1/readiness/{id}/confirm | Confirm action on readiness. | hvt.readiness:M | ConfirmRequest (source ID, version where applicable, parameters) → 200 ReadinesRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-HVT-025 | POST | /api/v1/readiness/{id}/withdraw | Withdraw action on readiness. | hvt.readiness:M | WithdrawRequest (source ID, version where applicable, parameters) → 200 ReadinesRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-HVT-026 | GET | /api/v1/readiness/{id}/history | Read-only view "history" of readiness. | hvt.readiness:V | Query parameters → 200 HistoryResponse. |

## UI screens

| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-HVT-01 | Harvest forecasting and capacity > Forecasts | /hvt/forecasts | Publish a farmer-confirmed expected quantity and harvest window. | List and record detail. Show season id, revision, start on, end on, estimate, reserve rate. | Filter, Inspect, publish, revise | hvt.forecasts: API-HVT-001–007 |
| UI-HVT-02 | Harvest forecasting and capacity > Supply pools | /hvt/supply-pools | Calculate shared availability across direct and cooperative listings. | List and record detail. Show season id, forecast id, phase, cap, held, committed. | Filter, Inspect, calculate, freeze | hvt.supply_pools: API-HVT-008–014 |
| UI-HVT-03 | Harvest forecasting and capacity > Shortfalls | /hvt/shortfalls | Flag affected agreements without reducing promised quantities unilaterally. | List and record detail. Show pool id, agreement id, deficit, proposal, decision, due at. | Filter, Inspect, open, resolve | hvt.shortfalls: API-HVT-015–019 |
| UI-HVT-04 | Harvest forecasting and capacity > Readiness | /hvt/readiness | Require a farmer action before announcing harvest readiness. | List and record detail. Show forecast id, evidence ref, available on, confirmed by, confirmed at. | Filter, Inspect, confirm, withdraw | hvt.readiness: API-HVT-020–026 |
| UI-HVT-05 | Harvest forecasting and capacity > Harvest calendar | /hvt/workspace | Harvest calendar across linked records. | Branch, authorized staff, record reference, crop and trade context, current state and authorized actions. | Review source, confirm action and reconcile result | hvt.forecasts: API-HVT-001–007; hvt.readiness: API-HVT-020–026; hvt.supply_pools: API-HVT-008–014 |

## Acceptance criteria

| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-025 | Publish a farmer-confirmed expected quantity and harvest window | FR-025; BR-HVT-01 | 10,000 kg at a 10% reserve exposes at most 9,000 kg for advance commitments. |
| AC-026 | Retain prior forecasts and identify changed delivery windows | FR-026; BR-HVT-01 | Moving 15 January to 22 January produces one dated revision notice. |
| AC-027 | Calculate shared availability across direct and cooperative listings | FR-027; BR-HVT-02 | 9,000 kg capacity less 2,000 kg committed leaves 7,000 kg available. |
| AC-028 | Freeze new commitments when revised capacity is insufficient | FR-028; BR-HVT-02 | A cap of 1,800 kg against 2,000 kg promised displays zero available and 200 kg at risk. |
| AC-029 | Flag affected agreements without reducing promised quantities unilaterally | FR-029 | A 200 kg deficit creates a review without changing the signed 2,000 kg. |
| AC-030 | Require buyer consent to reduced quantities or revised dates | FR-030 | An unsigned proposal cannot replace the accepted schedule. |
| AC-031 | Require a farmer action before announcing harvest readiness | FR-031; BR-HVT-04 | Reaching the forecast date alone creates no ready alert. |
| AC-032 | Notify affected buyers when readiness is withdrawn | FR-032; BR-HVT-04 | A withdrawal removes the ready badge and queues a correction. |
| AC-033 | Replace forecast capacity with final measured supply when picking closes | FR-033 | A 9000 kg forecast cap followed by 1800 kg final net yield gives 1800 kg total capacity. |
| AC-034 | Cancel obsolete reminders and publish one revision notice to each affected subscriber | FR-034 | A moved window cancels the prior pending reminder. |

## Traceability

| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-025 | Publish a farmer-confirmed expected quantity and harvest window | 1 | BR-HVT-01 | forecasts | API-HVT-005 | UI-HVT-01, UI-HVT-05 | AC-025 | AT-025 ; TS-013, TS-069, TS-070, TS-074, TS-092, TS-094 |
| FR-026 | Retain prior forecasts and identify changed delivery windows | 1 | BR-HVT-01 | forecasts | API-HVT-006 | UI-HVT-01, UI-HVT-05 | AC-026 | AT-026 |
| FR-027 | Calculate shared availability across direct and cooperative listings | 1 | BR-HVT-02 | supply_pools | API-HVT-012 | UI-HVT-02, UI-HVT-05 | AC-027 | AT-027 ; TS-014, TS-065, TS-078 |
| FR-028 | Freeze new commitments when revised capacity is insufficient | 1 | BR-HVT-02 | supply_pools | API-HVT-013 | UI-HVT-02, UI-HVT-05 | AC-028 | AT-028 |
| FR-029 | Flag affected agreements without reducing promised quantities unilaterally | 1 | — | shortfalls | API-HVT-018 | UI-HVT-03 | AC-029 | AT-029 ; TS-015, TS-074 |
| FR-030 | Require buyer consent to reduced quantities or revised dates | 1 | — | shortfalls | API-HVT-017 | UI-HVT-03 | AC-030 | AT-030 |
| FR-031 | Require a farmer action before announcing harvest readiness | 1 | BR-HVT-04 | readiness | API-HVT-024 | UI-HVT-04, UI-HVT-05 | AC-031 | AT-031 ; TS-016, TS-070 |
| FR-032 | Notify affected buyers when readiness is withdrawn | 1 | BR-HVT-04 | readiness | API-HVT-025 | UI-HVT-04, UI-HVT-05 | AC-032 | AT-032 |
| FR-033 | Replace forecast capacity with final measured supply when picking closes | 1 | — | supply_pools | API-HVT-012 | UI-HVT-02, UI-HVT-05 | AC-033 | AT-033 ; TS-014, TS-065, TS-078 |
| FR-034 | Cancel obsolete reminders and publish one revision notice to each affected subscriber | 1 | — | forecasts | API-HVT-006 | UI-HVT-01, UI-HVT-05 | AC-034 | AT-034 |
