# M09 Farm purchase agreements — build brief

- **Required Capabilities:** agreements, acceptances, amendments, schedules
- **Depends on:** IAM and organization scope
- **Phase:** 1
- **Type:** Core
- **FRs:** 9

## Functional requirements

| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-070 | M | Freeze variety, grade, unit, tolerance, price, location and remedy terms for review | The system shall freeze variety, grade, unit, tolerance, price, location and remedy terms for review. Acceptance: AC-070 (Section 22). Trace: Rules: BR-AGR-01; Tables: agreements; API: API-AGR-005; UI: UI-AGR-01, UI-AGR-05 |
| FR-071 | M | Require both parties to accept the same digest before activation | The system shall require both parties to accept the same digest before activation. Acceptance: AC-071 (Section 22). Trace: Rules: BR-AGR-01; Tables: agreements; API: API-AGR-006; UI: UI-AGR-01, UI-AGR-05 |
| FR-072 | M | Preserve actor, party, revision, language and time of acceptance | The system shall preserve actor, party, revision, language and time of acceptance. Acceptance: AC-072 (Section 22). Trace: Rules: BR-AGR-02; Tables: acceptances; API: API-AGR-012; UI: UI-AGR-02, UI-AGR-05 |
| FR-073 | M | Route post-activation withdrawal to formal cancellation review | The system shall route post-activation withdrawal to formal cancellation review. Acceptance: AC-073 (Section 22). Trace: Rules: BR-AGR-02; Tables: acceptances; API: API-AGR-011; UI: UI-AGR-02, UI-AGR-05 |
| FR-074 | M | Identify changed fields and effects on delivery and money | The system shall identify changed fields and effects on delivery and money. Acceptance: AC-074 (Section 22). Trace: Rules: BR-AGR-03; Tables: amendments; API: API-AGR-017; UI: UI-AGR-03, UI-AGR-05 |
| FR-075 | M | Apply revisions only after both authorized parties agree | The system shall apply revisions only after both authorized parties agree. Acceptance: AC-075 (Section 22). Trace: Rules: BR-AGR-03; Tables: amendments; API: API-AGR-018; UI: UI-AGR-03, UI-AGR-05 |
| FR-076 | M | Allow a signed agreement to be fulfilled in installments | The system shall allow a signed agreement to be fulfilled in installments. Acceptance: AC-076 (Section 22). Trace: Tables: schedules; API: API-AGR-025; UI: UI-AGR-04 |
| FR-077 | M | Block installment totals exceeding the latest approved quantity | The system shall block installment totals exceeding the latest approved quantity. Acceptance: AC-077 (Section 22). Trace: Tables: schedules; API: API-AGR-026; UI: UI-AGR-04 |
| FR-078 | M | Retain the original obligation until both parties accept the identical revision | The system shall retain the original obligation until both parties accept the identical revision. Acceptance: AC-078 (Section 22). Trace: Tables: amendments; API: API-AGR-018; UI: UI-AGR-03, UI-AGR-05 |

## Business rules

| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-AGR-01 | Agreements | Freeze variety, grade, unit, tolerance, price, location and remedy terms for review. The contract records USD 1,000 expected value and USD 200 deposit at 20%. | Require both parties to accept the same digest before activation. Acceptance of different versions leaves the agreement pending. |
| BR-AGR-02 | Acceptances | Preserve actor, party, revision, language and time of acceptance. Two actions from one party cannot replace the other party's consent. | Route post-activation withdrawal to formal cancellation review. An attempted withdrawal leaves the active record intact. |
| BR-AGR-03 | Amendments | Identify changed fields and effects on delivery and money. A 200 kg reduction displays a USD 100 provisional decrease. | Apply revisions only after both authorized parties agree. One approval leaves the original quantity effective. |

## Database tables

### `agreements`
_Agreements for farm purchase agreements. Module: M09 Farm purchase agreements. Kind: doc. Status transitions: Appendix H._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version, doc_no and status. |
| order_id | UUID | FK→orders; IDX | N | - | Reference to orders in this network. |
| revision | INTEGER | - | N | - | Revision. |
| terms | JSONB | - | N | - | Terms. |
| digest | TEXT | - | N | - | Digest. |
| deposit_rate | NUMERIC(18,8) | - | N | - | Deposit rate. Store exact rate at event time. |
| currency | TEXT | - | N | - | Currency. |
| effective_at | TIMESTAMPTZ | IDX | Y | - | Effective at. UTC instant. |

### `acceptances`
_Acceptances for farm purchase agreements. Module: M09 Farm purchase agreements. Kind: ledger._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "ledger": UUID id, tenant_id, created_at, created_by, organization scope as applicable; immutable event. |
| agreement_id | UUID | FK→agreements; IDX | N | - | Reference to agreements in this network. |
| actor_id | UUID | FK→users; IDX | N | - | Reference to users in this network. |
| party_id | UUID | FK→organizations; IDX | N | - | Reference to organizations in this network. |
| digest | TEXT | - | N | - | Digest. |
| method | TEXT | - | N | - | Method. |
| accepted_at | TIMESTAMPTZ | IDX | N | - | Accepted at. UTC instant. |
| evidence_ref | TEXT | IDX | N | - | Evidence ref. |
| signature_ref | TEXT | IDX | Y | - | Signature ref. |

### `amendments`
_Amendments for farm purchase agreements. Module: M09 Farm purchase agreements. Kind: doc. Status transitions: Appendix H._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version, doc_no and status. |
| agreement_id | UUID | FK→agreements; IDX | N | - | Reference to agreements in this network. |
| prior_hash | TEXT | - | N | - | Prior hash. |
| new_terms | JSONB | - | N | - | New terms. |
| reason | TEXT | - | N | - | Reason. |
| proposed_at | TIMESTAMPTZ | IDX | N | - | Proposed at. UTC instant. |
| decision_at | TIMESTAMPTZ | IDX | Y | - | Decision at. UTC instant. |

### `schedules`
_Schedules for farm purchase agreements. Module: M09 Farm purchase agreements. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| agreement_id | UUID | FK→agreements; IDX | N | - | Reference to agreements in this network. |
| window_start | TIMESTAMPTZ | - | N | - | Window start. UTC instant. |
| window_end | TIMESTAMPTZ | - | N | - | Window end. UTC instant. |
| qty | NUMERIC(18,6) | - | N | - | Qty. Record source precision and unit. |
| destination | TEXT | - | N | - | Destination. |
| grade | TEXT | - | N | - | Grade. |

## Status transitions

| Document table | Module | Allowed transitions |
|---|---|---|
| agreements | M09 Farm purchase agreements | draft → submitted → signed → active → fulfilled; active → cancelled; signed → expired |
| amendments | M09 Farm purchase agreements | draft → submitted → approved; submitted → declined |

## API endpoints

| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-AGR-001 | GET | /api/v1/agreements | List agreements (paged, filtered, sorted, scoped). | agr.agreements:V | Query: page, page_size, sort, filter, q → 200 Page[AgreementListItem]; 401/403/422. |
| API-AGR-002 | POST | /api/v1/agreements | Create agreements (draft for documents). | agr.agreements:C | AgreementCreate → 201 AgreementRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-AGR-003 | GET | /api/v1/agreements/{id} | Get one agreements with lines and links. | agr.agreements:V | → 200 AgreementRead; 404. |
| API-AGR-004 | PATCH | /api/v1/agreements/{id} | Update agreements (draft/editable fields only). | agr.agreements:U | AgreementUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-AGR-005 | POST | /api/v1/agreements/{id}/submit | Submit action on agreements. | agr.agreements:M | SubmitRequest (source ID, version where applicable, parameters) → 200 AgreementRead; 409 INVALID_STATE / STALE_VERSION, 422. Idempotency-Key. |
| API-AGR-006 | POST | /api/v1/agreements/{id}/activate | Activate action on agreements. | agr.agreements:M | ActivateRequest (source ID, version where applicable, parameters) → 200 AgreementRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-AGR-007 | POST | /api/v1/agreements/{id}/cancel | Cancel action on agreements. | agr.agreements:M | CancelRequest (source ID, version where applicable, reason) → 200 AgreementRead; 409 INVALID_STATE, 422. |
| API-AGR-008 | GET | /api/v1/agreements/{id}/history | Read-only view "history" of agreements. | agr.agreements:V | Query parameters → 200 HistoryResponse. |
| API-AGR-009 | GET | /api/v1/acceptances | List acceptances (paged, filtered, sorted, scoped). | agr.acceptances:V | Query: page, page_size, sort, filter, q → 200 Page[AcceptanceListItem]; 401/403/422. |
| API-AGR-010 | GET | /api/v1/acceptances/{id} | Get one acceptances with lines and links. | agr.acceptances:V | → 200 AcceptanceRead; 404. |
| API-AGR-011 | POST | /api/v1/acceptances/{id}/withdraw | Withdraw action on acceptances. | agr.acceptances:M | WithdrawRequest (source ID, version where applicable, parameters) → 200 AcceptanceRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-AGR-012 | POST | /api/v1/acceptances/record | Record action on acceptances. | agr.acceptances:M | RecordRequest (source ID, version where applicable, parameters) → 200 AcceptanceRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-AGR-013 | GET | /api/v1/amendments | List amendments (paged, filtered, sorted, scoped). | agr.amendments:V | Query: page, page_size, sort, filter, q → 200 Page[AmendmentListItem]; 401/403/422. |
| API-AGR-014 | POST | /api/v1/amendments | Create amendments (draft for documents). | agr.amendments:C | AmendmentCreate → 201 AmendmentRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-AGR-015 | GET | /api/v1/amendments/{id} | Get one amendments with lines and links. | agr.amendments:V | → 200 AmendmentRead; 404. |
| API-AGR-016 | PATCH | /api/v1/amendments/{id} | Update amendments (draft/editable fields only). | agr.amendments:U | AmendmentUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-AGR-017 | POST | /api/v1/amendments/{id}/submit | Submit action on amendments. | agr.amendments:M | SubmitRequest (source ID, version where applicable, parameters) → 200 AmendmentRead; 409 INVALID_STATE / STALE_VERSION, 422. Idempotency-Key. |
| API-AGR-018 | POST | /api/v1/amendments/{id}/approve | Check approval limit and separation of duties before recording the decision. | agr.amendments:M | ApproveRequest (source ID, version where applicable, parameters) → 200 AmendmentRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-AGR-019 | POST | /api/v1/amendments/{id}/decline | Decline action on amendments. | agr.amendments:M | DeclineRequest (source ID, version where applicable, parameters) → 200 AmendmentRead; 409 INVALID_STATE, 422. |
| API-AGR-020 | GET | /api/v1/amendments/{id}/history | Read-only view "history" of amendments. | agr.amendments:V | Query parameters → 200 HistoryResponse. |
| API-AGR-021 | GET | /api/v1/schedules | List schedules (paged, filtered, sorted, scoped). | agr.schedules:V | Query: page, page_size, sort, filter, q → 200 Page[ScheduleListItem]; 401/403/422. |
| API-AGR-022 | POST | /api/v1/schedules | Create schedules (draft for documents). | agr.schedules:C | ScheduleCreate → 201 ScheduleRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-AGR-023 | GET | /api/v1/schedules/{id} | Get one schedules with lines and links. | agr.schedules:V | → 200 ScheduleRead; 404. |
| API-AGR-024 | PATCH | /api/v1/schedules/{id} | Update schedules (draft/editable fields only). | agr.schedules:U | ScheduleUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-AGR-025 | POST | /api/v1/schedules/{id}/schedule | Schedule action on schedules. | agr.schedules:M | ScheduleRequest (source ID, version where applicable, parameters) → 200 ScheduleRead; 409 INVALID_STATE, 422. |
| API-AGR-026 | POST | /api/v1/schedules/{id}/revise | Revise action on schedules. | agr.schedules:M | ReviseRequest (source ID, version where applicable, parameters) → 200 ScheduleRead; 409 INVALID_STATE, 422. |
| API-AGR-027 | GET | /api/v1/schedules/{id}/history | Read-only view "history" of schedules. | agr.schedules:V | Query parameters → 200 HistoryResponse. |

## UI screens

| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-AGR-01 | Farm purchase agreements > Agreements | /agr/agreements | Freeze variety, grade, unit, tolerance, price, location and remedy terms for review. | List and record detail. Show order id, revision, terms, digest, deposit rate, currency. | Filter, Inspect, submit, activate, cancel | agr.agreements: API-AGR-001–008 |
| UI-AGR-02 | Farm purchase agreements > Acceptances | /agr/acceptances | Preserve actor, party, revision, language and time of acceptance. | List and record detail. Show agreement id, actor id, party id, digest, method, accepted at. | Filter, Inspect, record, withdraw | agr.acceptances: API-AGR-009–012 |
| UI-AGR-03 | Farm purchase agreements > Amendments | /agr/amendments | Identify changed fields and effects on delivery and money. | List and record detail. Show agreement id, prior hash, new terms, reason, proposed at, decision at. | Filter, Inspect, submit, approve, decline | agr.amendments: API-AGR-013–020 |
| UI-AGR-04 | Farm purchase agreements > Schedules | /agr/schedules | Allow a signed agreement to be fulfilled in installments. | List and record detail. Show agreement id, window start, window end, qty, destination, grade. | Filter, Inspect, schedule, revise | agr.schedules: API-AGR-021–027 |
| UI-AGR-05 | Farm purchase agreements > Agreement history | /agr/workspace | Agreement history across linked records. | Branch, authorized staff, record reference, crop and trade context, current state and authorized actions. | Review source, confirm action and reconcile result | agr.agreements: API-AGR-001–008; agr.acceptances: API-AGR-009–012; agr.amendments: API-AGR-013–020 |

## Acceptance criteria

| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-070 | Freeze variety, grade, unit, tolerance, price, location and remedy terms for review | FR-070; BR-AGR-01 | The contract records USD 1,000 expected value and USD 200 deposit at 20%. |
| AC-071 | Require both parties to accept the same digest before activation | FR-071; BR-AGR-01 | Acceptance of different versions leaves the agreement pending. |
| AC-072 | Preserve actor, party, revision, language and time of acceptance | FR-072; BR-AGR-02 | Two actions from one party cannot replace the other party's consent. |
| AC-073 | Route post-activation withdrawal to formal cancellation review | FR-073; BR-AGR-02 | An attempted withdrawal leaves the active record intact. |
| AC-074 | Identify changed fields and effects on delivery and money | FR-074; BR-AGR-03 | A 200 kg reduction displays a USD 100 provisional decrease. |
| AC-075 | Apply revisions only after both authorized parties agree | FR-075; BR-AGR-03 | One approval leaves the original quantity effective. |
| AC-076 | Allow a signed agreement to be fulfilled in installments | FR-076 | Two deliveries of 1,000 kg cover 2,000 kg without duplicate commitments. |
| AC-077 | Block installment totals exceeding the latest approved quantity | FR-077 | A third 100 kg installment fails unless the contract is revised. |
| AC-078 | Retain the original obligation until both parties accept the identical revision | FR-078 | One signature leaves the original 2000 kg unchanged. |

## Traceability

| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-070 | Freeze variety, grade, unit, tolerance, price, location and remedy terms for review | 1 | BR-AGR-01 | agreements | API-AGR-005 | UI-AGR-01, UI-AGR-05 | AC-070 | AT-070 ; TS-033, TS-075 |
| FR-071 | Require both parties to accept the same digest before activation | 1 | BR-AGR-01 | agreements | API-AGR-006 | UI-AGR-01, UI-AGR-05 | AC-071 | AT-071 |
| FR-072 | Preserve actor, party, revision, language and time of acceptance | 1 | BR-AGR-02 | acceptances | API-AGR-012 | UI-AGR-02, UI-AGR-05 | AC-072 | AT-072 ; TS-034 |
| FR-073 | Route post-activation withdrawal to formal cancellation review | 1 | BR-AGR-02 | acceptances | API-AGR-011 | UI-AGR-02, UI-AGR-05 | AC-073 | AT-073 |
| FR-074 | Identify changed fields and effects on delivery and money | 1 | BR-AGR-03 | amendments | API-AGR-017 | UI-AGR-03, UI-AGR-05 | AC-074 | AT-074 ; TS-035, TS-075 |
| FR-075 | Apply revisions only after both authorized parties agree | 1 | BR-AGR-03 | amendments | API-AGR-018 | UI-AGR-03, UI-AGR-05 | AC-075 | AT-075 |
| FR-076 | Allow a signed agreement to be fulfilled in installments | 1 | — | schedules | API-AGR-025 | UI-AGR-04 | AC-076 | AT-076 ; TS-036 |
| FR-077 | Block installment totals exceeding the latest approved quantity | 1 | — | schedules | API-AGR-026 | UI-AGR-04 | AC-077 | AT-077 |
| FR-078 | Retain the original obligation until both parties accept the identical revision | 1 | — | amendments | API-AGR-018 | UI-AGR-03, UI-AGR-05 | AC-078 | AT-078 |
