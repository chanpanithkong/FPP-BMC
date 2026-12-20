# M11 Grading and quantity acceptance — build brief

- **Required Capabilities:** inspections, findings, decisions, disputes
- **Depends on:** IAM and organization scope
- **Phase:** 1
- **Type:** Core
- **FRs:** 8

## Functional requirements

| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-088 | M | Use the contract grade scheme and named inspector on each inspection | The system shall use the contract grade scheme and named inspector on each inspection. Acceptance: AC-088 (Section 22). Trace: Rules: BR-QLT-01; Tables: inspections; API: API-QLT-004; UI: UI-QLT-01 |
| FR-089 | M | Capture observation evidence before issuing a decision | The system shall capture observation evidence before issuing a decision. Acceptance: AC-089 (Section 22). Trace: Rules: BR-QLT-01; Tables: inspections; API: API-QLT-003; UI: UI-QLT-01 |
| FR-090 | M | Record measured or observed findings per agreed criterion | The system shall record measured or observed findings per agreed criterion. Acceptance: AC-090 (Section 22). Trace: Rules: BR-QLT-02; Tables: findings; API: API-QLT-009; UI: UI-QLT-02 |
| FR-091 | M | Retain both versions of a corrected observation | The system shall retain both versions of a corrected observation. Acceptance: AC-091 (Section 22). Trace: Rules: BR-QLT-02; Tables: findings; API: API-QLT-008; UI: UI-QLT-02 |
| FR-092 | M | Require accepted, rejected and pending quantities to reconcile to presented net | The system shall require accepted, rejected and pending quantities to reconcile to presented net. Acceptance: AC-092 (Section 22). Trace: Rules: BR-QLT-03; Tables: decisions; API: API-QLT-015; UI: UI-QLT-03 |
| FR-093 | M | Prevent final billing of unresolved quantities | The system shall prevent final billing of unresolved quantities. Acceptance: AC-093 (Section 22). Trace: Rules: BR-QLT-03; Tables: decisions; API: API-QLT-016; UI: UI-QLT-03 |
| FR-094 | M | Track objections and isolate disputed goods and money | The system shall track objections and isolate disputed goods and money. Acceptance: AC-094 (Section 22). Trace: Tables: disputes; API: API-QLT-021; UI: UI-QLT-04 |
| FR-095 | M | Require a documented independent resolution before releasing held amounts | The system shall require a documented independent resolution before releasing held amounts. Acceptance: AC-095 (Section 22). Trace: Tables: disputes; API: API-QLT-020; UI: UI-QLT-04 |

## Business rules

| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-QLT-01 | Inspections | Use the contract grade scheme and named inspector on each inspection. A later change to a grade template cannot alter the agreed standard. | Capture observation evidence before issuing a decision. A required but missing finding blocks sign-off. |
| BR-QLT-02 | Findings | Record measured or observed findings per agreed criterion. A size objection refers to its specific contract criterion. | Retain both versions of a corrected observation. Reviewers can distinguish the original finding and the correction. |
| BR-QLT-03 | Decisions | Require accepted, rejected and pending quantities to reconcile to presented net. 1,700 kg accepted plus 100 kg rejected reconciles to 1,800 kg. | Prevent final billing of unresolved quantities. 100 kg pending contributes zero final payable quantity. |

## Database tables

### `inspections`
_Inspections for grading and quantity acceptance. Module: M11 Grading and quantity acceptance. Kind: doc. Status transitions: Appendix H._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version, doc_no and status. |
| lot_id | UUID | FK→lots; IDX | N | - | Reference to lots in this network. |
| order_id | UUID | FK→orders; IDX | N | - | Reference to orders in this network. |
| inspector_id | UUID | FK→users; IDX | N | - | Reference to users in this network. |
| scheme_rev | TEXT | - | N | - | Scheme rev. |
| inspected_at | TIMESTAMPTZ | IDX | N | - | Inspected at. UTC instant. |
| evidence_ref | TEXT | IDX | Y | - | Evidence ref. |
| submitted_at | TIMESTAMPTZ | IDX | Y | - | Submitted at. UTC instant. |

### `findings`
_Findings for grading and quantity acceptance. Module: M11 Grading and quantity acceptance. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| inspection_id | UUID | FK→inspections; IDX | N | - | Reference to inspections in this network. |
| criterion | TEXT | - | N | - | Criterion. |
| observed | TEXT | - | N | - | Observed. |
| unit | TEXT | - | Y | - | Unit. |
| photo_ref | TEXT | IDX | Y | - | Photo ref. |
| outcome | TEXT | - | N | - | Outcome. |

### `decisions`
_Decisions for grading and quantity acceptance. Module: M11 Grading and quantity acceptance. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| inspection_id | UUID | FK→inspections; IDX | N | - | Reference to inspections in this network. |
| accepted | NUMERIC(18,6) | - | N | - | Accepted. Record source precision and unit. |
| rejected | NUMERIC(18,6) | - | N | - | Rejected. Record source precision and unit. |
| pending | NUMERIC(18,6) | - | N | - | Pending. Record source precision and unit. |
| reason | TEXT | - | N | - | Reason. |
| decided_at | TIMESTAMPTZ | IDX | N | - | Decided at. UTC instant. |
| revision | INTEGER | - | N | - | Revision. |

### `disputes`
_Disputes for grading and quantity acceptance. Module: M11 Grading and quantity acceptance. Kind: doc. Status transitions: Appendix H._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version, doc_no and status. |
| decision_id | UUID | FK→decisions; IDX | N | - | Reference to decisions in this network. |
| opened_by | UUID | FK→users; IDX | N | - | Reference to users in this network. |
| evidence | JSONB | - | N | - | Evidence. |
| owner_id | UUID | FK→users; IDX | N | - | Reference to users in this network. |
| remedy | TEXT | - | Y | - | Remedy. |
| hold_amount | NUMERIC(18,4) | - | N | - | Hold amount. In document currency. |
| resolution_ref | TEXT | IDX | Y | - | Resolution ref. |

## Status transitions

| Document table | Module | Allowed transitions |
|---|---|---|
| inspections | M11 Grading and quantity acceptance | open → submitted → finalized |
| disputes | M11 Grading and quantity acceptance | open → reviewing → resolved |

## API endpoints

| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-QLT-001 | GET | /api/v1/inspections | List inspections (paged, filtered, sorted, scoped). | qlt.inspections:V | Query: page, page_size, sort, filter, q → 200 Page[InspectionListItem]; 401/403/422. |
| API-QLT-002 | GET | /api/v1/inspections/{id} | Get one inspections with lines and links. | qlt.inspections:V | → 200 InspectionRead; 404. |
| API-QLT-003 | POST | /api/v1/inspections/{id}/submit | Submit action on inspections. | qlt.inspections:M | SubmitRequest (source ID, version where applicable, parameters) → 200 InspectionRead; 409 INVALID_STATE / STALE_VERSION, 422. Idempotency-Key. |
| API-QLT-004 | POST | /api/v1/inspections/open | Open action on inspections. | qlt.inspections:M | OpenRequest (source ID, version where applicable, parameters) → 200 InspectionRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-QLT-005 | GET | /api/v1/inspections/{id}/history | Read-only view "history" of inspections. | qlt.inspections:V | Query parameters → 200 HistoryResponse. |
| API-QLT-006 | GET | /api/v1/findings | List findings (paged, filtered, sorted, scoped). | qlt.findings:V | Query: page, page_size, sort, filter, q → 200 Page[FindingListItem]; 401/403/422. |
| API-QLT-007 | GET | /api/v1/findings/{id} | Get one findings with lines and links. | qlt.findings:V | → 200 FindingRead; 404. |
| API-QLT-008 | POST | /api/v1/findings/{id}/correct | Correct action on findings. | qlt.findings:M | CorrectRequest (source ID, version where applicable, parameters) → 200 FindingRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-QLT-009 | POST | /api/v1/findings/record | Record action on findings. | qlt.findings:M | RecordRequest (source ID, version where applicable, parameters) → 200 FindingRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-QLT-010 | GET | /api/v1/findings/{id}/history | Read-only view "history" of findings. | qlt.findings:V | Query parameters → 200 HistoryResponse. |
| API-QLT-011 | GET | /api/v1/decisions | List decisions (paged, filtered, sorted, scoped). | qlt.decisions:V | Query: page, page_size, sort, filter, q → 200 Page[DecisionListItem]; 401/403/422. |
| API-QLT-012 | POST | /api/v1/decisions | Create decisions (draft for documents). | qlt.decisions:C | DecisionCreate → 201 DecisionRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-QLT-013 | GET | /api/v1/decisions/{id} | Get one decisions with lines and links. | qlt.decisions:V | → 200 DecisionRead; 404. |
| API-QLT-014 | PATCH | /api/v1/decisions/{id} | Update decisions (draft/editable fields only). | qlt.decisions:U | DecisionUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-QLT-015 | POST | /api/v1/decisions/{id}/submit | Submit action on decisions. | qlt.decisions:M | SubmitRequest (source ID, version where applicable, parameters) → 200 DecisionRead; 409 INVALID_STATE / STALE_VERSION, 422. Idempotency-Key. |
| API-QLT-016 | POST | /api/v1/decisions/{id}/finalize | Finalize action on decisions. | qlt.decisions:M | FinalizeRequest (source ID, version where applicable, parameters) → 200 DecisionRead; 409 INVALID_STATE, 422. |
| API-QLT-017 | GET | /api/v1/decisions/{id}/history | Read-only view "history" of decisions. | qlt.decisions:V | Query parameters → 200 HistoryResponse. |
| API-QLT-018 | GET | /api/v1/disputes | List disputes (paged, filtered, sorted, scoped). | qlt.disputes:V | Query: page, page_size, sort, filter, q → 200 Page[DisputeListItem]; 401/403/422. |
| API-QLT-019 | GET | /api/v1/disputes/{id} | Get one disputes with lines and links. | qlt.disputes:V | → 200 DisputeRead; 404. |
| API-QLT-020 | POST | /api/v1/disputes/{id}/resolve | Resolve action on disputes. | qlt.disputes:M | ResolveRequest (source ID, version where applicable, parameters) → 200 DisputeRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-QLT-021 | POST | /api/v1/disputes/open | Open action on disputes. | qlt.disputes:M | OpenRequest (source ID, version where applicable, parameters) → 200 DisputeRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-QLT-022 | GET | /api/v1/disputes/{id}/history | Read-only view "history" of disputes. | qlt.disputes:V | Query parameters → 200 HistoryResponse. |

## UI screens

| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-QLT-01 | Grading and quantity acceptance > Inspections | /qlt/inspections | Use the contract grade scheme and named inspector on each inspection. | List and record detail. Show lot id, order id, inspector id, scheme rev, inspected at, evidence ref. | Filter, Inspect, open, submit | qlt.inspections: API-QLT-001–005 |
| UI-QLT-02 | Grading and quantity acceptance > Findings | /qlt/findings | Record measured or observed findings per agreed criterion. | List and record detail. Show inspection id, criterion, observed, unit, photo ref, outcome. | Filter, Inspect, record, correct | qlt.findings: API-QLT-006–010 |
| UI-QLT-03 | Grading and quantity acceptance > Decisions | /qlt/decisions | Require accepted, rejected and pending quantities to reconcile to presented net. | List and record detail. Show inspection id, accepted, rejected, pending, reason, decided at. | Filter, Inspect, submit, finalize | qlt.decisions: API-QLT-011–017 |
| UI-QLT-04 | Grading and quantity acceptance > Disputes | /qlt/disputes | Track objections and isolate disputed goods and money. | List and record detail. Show decision id, opened by, evidence, owner id, remedy, hold amount. | Filter, Inspect, open, resolve | qlt.disputes: API-QLT-018–022 |

## Acceptance criteria

| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-088 | Use the contract grade scheme and named inspector on each inspection | FR-088; BR-QLT-01 | A later change to a grade template cannot alter the agreed standard. |
| AC-089 | Capture observation evidence before issuing a decision | FR-089; BR-QLT-01 | A required but missing finding blocks sign-off. |
| AC-090 | Record measured or observed findings per agreed criterion | FR-090; BR-QLT-02 | A size objection refers to its specific contract criterion. |
| AC-091 | Retain both versions of a corrected observation | FR-091; BR-QLT-02 | Reviewers can distinguish the original finding and the correction. |
| AC-092 | Require accepted, rejected and pending quantities to reconcile to presented net | FR-092; BR-QLT-03 | 1,700 kg accepted plus 100 kg rejected reconciles to 1,800 kg. |
| AC-093 | Prevent final billing of unresolved quantities | FR-093; BR-QLT-03 | 100 kg pending contributes zero final payable quantity. |
| AC-094 | Track objections and isolate disputed goods and money | FR-094 | A 100 kg grade dispute at USD 0.50 places USD 50 under review. |
| AC-095 | Require a documented independent resolution before releasing held amounts | FR-095 | A declined 100 kg portion retains a return or disposal record. |

## Traceability

| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-088 | Use the contract grade scheme and named inspector on each inspection | 1 | BR-QLT-01 | inspections | API-QLT-004 | UI-QLT-01 | AC-088 | AT-088 ; TS-041, TS-082 |
| FR-089 | Capture observation evidence before issuing a decision | 1 | BR-QLT-01 | inspections | API-QLT-003 | UI-QLT-01 | AC-089 | AT-089 |
| FR-090 | Record measured or observed findings per agreed criterion | 1 | BR-QLT-02 | findings | API-QLT-009 | UI-QLT-02 | AC-090 | AT-090 ; TS-042 |
| FR-091 | Retain both versions of a corrected observation | 1 | BR-QLT-02 | findings | API-QLT-008 | UI-QLT-02 | AC-091 | AT-091 |
| FR-092 | Require accepted, rejected and pending quantities to reconcile to presented net | 1 | BR-QLT-03 | decisions | API-QLT-015 | UI-QLT-03 | AC-092 | AT-092 ; TS-043, TS-082, TS-084, TS-088 |
| FR-093 | Prevent final billing of unresolved quantities | 1 | BR-QLT-03 | decisions | API-QLT-016 | UI-QLT-03 | AC-093 | AT-093 |
| FR-094 | Track objections and isolate disputed goods and money | 1 | — | disputes | API-QLT-021 | UI-QLT-04 | AC-094 | AT-094 ; TS-044 |
| FR-095 | Require a documented independent resolution before releasing held amounts | 1 | — | disputes | API-QLT-020 | UI-QLT-04 | AC-095 | AT-095 |
