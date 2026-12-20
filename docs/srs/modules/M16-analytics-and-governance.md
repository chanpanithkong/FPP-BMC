# M16 Analytics and governance — build brief

- **Required Capabilities:** reports, audits, events, exports
- **Depends on:** IAM and organization scope
- **Phase:** 1
- **Type:** Core
- **FRs:** 8

## Functional requirements

| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-130 | M | Distinguish forecast, committed, measured, accepted and paid quantities in reports | The system shall distinguish forecast, committed, measured, accepted and paid quantities in reports. Acceptance: AC-130 (Section 22). Trace: Rules: BR-GOV-01; Tables: reports; API: API-GOV-004; UI: UI-GOV-01 |
| FR-131 | M | Limit exports to authorized organizations and fields | The system shall limit exports to authorized organizations and fields. Acceptance: AC-131 (Section 22). Trace: Rules: BR-GOV-01; Tables: reports; API: API-GOV-003; UI: UI-GOV-01 |
| FR-132 | M | Record each restricted approval and override without storing raw credentials | The system shall record each restricted approval and override without storing raw credentials. Acceptance: AC-132 (Section 22). Trace: Rules: BR-GOV-02; Tables: audits; API: API-GOV-009; UI: UI-GOV-02 |
| FR-133 | M | Prevent operational deletion of financial evidence | The system shall prevent operational deletion of financial evidence. Acceptance: AC-133 (Section 22). Trace: Rules: BR-GOV-02; Tables: audits; API: API-GOV-008; UI: UI-GOV-02 |
| FR-134 | M | Authenticate and deduplicate partner events before changing trade state | The system shall authenticate and deduplicate partner events before changing trade state. Acceptance: AC-134 (Section 22). Trace: Tables: events; API: API-GOV-013; UI: UI-GOV-03 |
| FR-135 | M | Detect payload conflicts under the same event key | The system shall detect payload conflicts under the same event key. Acceptance: AC-135 (Section 22). Trace: Tables: events; API: API-GOV-012; UI: UI-GOV-03 |
| FR-136 | M | Produce private Khmer-compatible CSV and PDF exports with reproducible cutoffs | The system shall produce private Khmer-compatible CSV and PDF exports with reproducible cutoffs. Acceptance: AC-136 (Section 22). Trace: Tables: exports; API: API-GOV-017; UI: UI-GOV-04 |
| FR-137 | M | Recheck authority and expiry on retrieval | The system shall recheck authority and expiry on retrieval. Acceptance: AC-137 (Section 22). Trace: Tables: exports; API: API-GOV-016; UI: UI-GOV-04 |

## Business rules

| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-GOV-01 | Reports | Distinguish forecast, committed, measured, accepted and paid quantities in reports. The reference trade shows 2,000 kg original, 1,800 kg measured and 1,700 kg accepted. | Limit exports to authorized organizations and fields. A public demand report excludes exact farm pins and private buyer contacts. |
| BR-GOV-02 | Audits | Record each restricted approval and override without storing raw credentials. A capacity correction records actor, justification and previous reference. | Prevent operational deletion of financial evidence. An administrator cannot erase posted transfer records. |

## Database tables

### `reports`
_Reports for analytics and governance. Module: M16 Analytics and governance. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| owner_id | UUID | FK→users; IDX | N | - | Reference to users in this network. |
| report_code | TEXT | IDX | N | - | Report code. |
| filters | JSONB | - | N | - | Filters. |
| cutoff | TIMESTAMPTZ | - | N | - | Cutoff. UTC instant. |
| output_ref | TEXT | IDX | Y | - | Output ref. |

### `audits`
_Audits for analytics and governance. Module: M16 Analytics and governance. Kind: ledger._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "ledger": UUID id, tenant_id, created_at, created_by, organization scope as applicable; immutable event. |
| actor_id | UUID | FK→users; IDX | N | - | Reference to users in this network. |
| action | TEXT | - | N | - | Action. |
| object_ref | TEXT | IDX | N | - | Object ref. |
| outcome | TEXT | - | N | - | Outcome. |
| at_time | TIMESTAMPTZ | - | N | - | At time. UTC instant. |
| correlation_ref | TEXT | IDX | N | - | Correlation ref. |
| reason | TEXT | - | Y | - | Reason. |

### `events`
_Events for analytics and governance. Module: M16 Analytics and governance. Kind: ledger._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "ledger": UUID id, tenant_id, created_at, created_by, organization scope as applicable; immutable event. |
| source | TEXT | - | N | - | Source. |
| event_ref | TEXT | IDX | N | - | Event ref. |
| digest | TEXT | - | N | - | Digest. |
| received_at | TIMESTAMPTZ | IDX | N | - | Received at. UTC instant. |
| result | TEXT | - | N | - | Result. |
| transaction_ref | TEXT | IDX | Y | - | Transaction ref. |

### `exports`
_Exports for analytics and governance. Module: M16 Analytics and governance. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| report_id | UUID | FK→reports; IDX | N | - | Reference to reports in this network. |
| format | TEXT | - | N | - | Format. |
| checksum | TEXT | - | N | - | Checksum. |
| artifact_ref | TEXT | IDX | N | - | Artifact ref. |
| expires_at | TIMESTAMPTZ | IDX | N | - | Expires at. UTC instant. |

## API endpoints

| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-GOV-001 | GET | /api/v1/reports | List reports (paged, filtered, sorted, scoped). | gov.reports:V | Query: page, page_size, sort, filter, q → 200 Page[ReportListItem]; 401/403/422. |
| API-GOV-002 | GET | /api/v1/reports/{id} | Get one reports with lines and links. | gov.reports:V | → 200 ReportRead; 404. |
| API-GOV-003 | POST | /api/v1/reports/{id}/export | Export action on reports. | gov.reports:M | ExportRequest (source ID, version where applicable, parameters) → 200 ReportRead / 202 job; 409 INVALID_STATE, 422. |
| API-GOV-004 | POST | /api/v1/reports/run | Run action on reports. | gov.reports:M | RunRequest (source ID, version where applicable, parameters) → 200 ReportRead / 202 job; 409 INVALID_STATE, 422. |
| API-GOV-005 | GET | /api/v1/reports/{id}/history | Read-only view "history" of reports. | gov.reports:V | Query parameters → 200 HistoryResponse. |
| API-GOV-006 | GET | /api/v1/audits | List audits (paged, filtered, sorted, scoped). | gov.audits:V | Query: page, page_size, sort, filter, q → 200 Page[AuditListItem]; 401/403/422. |
| API-GOV-007 | GET | /api/v1/audits/{id} | Get one audits with lines and links. | gov.audits:V | → 200 AuditRead; 404. |
| API-GOV-008 | POST | /api/v1/audits/{id}/export | Export action on audits. | gov.audits:M | ExportRequest (source ID, version where applicable, parameters) → 200 AuditRead / 202 job; 409 INVALID_STATE, 422. |
| API-GOV-009 | POST | /api/v1/audits/record | Record action on audits. | gov.audits:M | RecordRequest (source ID, version where applicable, parameters) → 200 AuditRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-GOV-010 | GET | /api/v1/events | List events (paged, filtered, sorted, scoped). | gov.events:V | Query: page, page_size, sort, filter, q → 200 Page[EventListItem]; 401/403/422. |
| API-GOV-011 | GET | /api/v1/events/{id} | Get one events with lines and links. | gov.events:V | → 200 EventRead; 404. |
| API-GOV-012 | POST | /api/v1/events/{id}/replay | Replay action on events. | gov.events:M | ReplayRequest (source ID, version where applicable, parameters) → 200 EventRead; 409 INVALID_STATE, 422. |
| API-GOV-013 | POST | /api/v1/events/ingest | Authenticate and deduplicate the provider event before assigning a settlement. | gov.events:M | IngestRequest (source ID, version where applicable, parameters) → 200 EventRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-GOV-014 | GET | /api/v1/exports | List exports (paged, filtered, sorted, scoped). | gov.exports:V | Query: page, page_size, sort, filter, q → 200 Page[ExportListItem]; 401/403/422. |
| API-GOV-015 | GET | /api/v1/exports/{id} | Get one exports with lines and links. | gov.exports:V | → 200 ExportRead; 404. |
| API-GOV-016 | POST | /api/v1/exports/{id}/revoke | Revoke action on exports. | gov.exports:M | RevokeRequest (source ID, version where applicable, reason) → 200 ExportRead; 409 INVALID_STATE, 422. |
| API-GOV-017 | POST | /api/v1/exports/generate | Generate action on exports. | gov.exports:M | GenerateRequest (source ID, version where applicable, parameters) → 200 ExportRead / 202 job; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-GOV-018 | GET | /api/v1/exports/{id}/history | Read-only view "history" of exports. | gov.exports:V | Query parameters → 200 HistoryResponse. |

## UI screens

| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-GOV-01 | Analytics and governance > Reports | /gov/reports | Distinguish forecast, committed, measured, accepted and paid quantities in reports. | List and record detail. Show owner id, report code, filters, cutoff, output ref. | Filter, Inspect, run, export | gov.reports: API-GOV-001–005 |
| UI-GOV-02 | Analytics and governance > Audits | /gov/audits | Record each restricted approval and override without storing raw credentials. | List and record detail. Show actor id, action, object ref, outcome, at time, correlation ref. | Filter, Inspect, record, export | gov.audits: API-GOV-006–009 |
| UI-GOV-03 | Analytics and governance > Events | /gov/events | Authenticate and deduplicate partner events before changing trade state. | List and record detail. Show source, event ref, digest, received at, result, transaction ref. | Filter, Inspect, ingest, replay | gov.events: API-GOV-010–013 |
| UI-GOV-04 | Analytics and governance > Exports | /gov/exports | Produce private Khmer-compatible CSV and PDF exports with reproducible cutoffs. | List and record detail. Show report id, format, checksum, artifact ref, expires at. | Filter, Inspect, generate, revoke | gov.exports: API-GOV-014–018 |

## Acceptance criteria

| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-130 | Distinguish forecast, committed, measured, accepted and paid quantities in reports | FR-130; BR-GOV-01 | The reference trade shows 2,000 kg original, 1,800 kg measured and 1,700 kg accepted. |
| AC-131 | Limit exports to authorized organizations and fields | FR-131; BR-GOV-01 | A public demand report excludes exact farm pins and private buyer contacts. |
| AC-132 | Record each restricted approval and override without storing raw credentials | FR-132; BR-GOV-02 | A capacity correction records actor, justification and previous reference. |
| AC-133 | Prevent operational deletion of financial evidence | FR-133; BR-GOV-02 | An administrator cannot erase posted transfer records. |
| AC-134 | Authenticate and deduplicate partner events before changing trade state | FR-134 | An unverified bank event creates no receipt. |
| AC-135 | Detect payload conflicts under the same event key | FR-135 | A reused event with a different amount opens an exception. |
| AC-136 | Produce private Khmer-compatible CSV and PDF exports with reproducible cutoffs | FR-136 | Exported totals match the saved report for the selected business date. |
| AC-137 | Recheck authority and expiry on retrieval | FR-137 | A revoked export cannot be downloaded with its previous link. |

## Traceability

| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-130 | Distinguish forecast, committed, measured, accepted and paid quantities in reports | 1 | BR-GOV-01 | reports | API-GOV-004 | UI-GOV-01 | AC-130 | AT-130 ; TS-061, TS-093 |
| FR-131 | Limit exports to authorized organizations and fields | 1 | BR-GOV-01 | reports | API-GOV-003 | UI-GOV-01 | AC-131 | AT-131 |
| FR-132 | Record each restricted approval and override without storing raw credentials | 1 | BR-GOV-02 | audits | API-GOV-009 | UI-GOV-02 | AC-132 | AT-132 ; TS-062 |
| FR-133 | Prevent operational deletion of financial evidence | 1 | BR-GOV-02 | audits | API-GOV-008 | UI-GOV-02 | AC-133 | AT-133 |
| FR-134 | Authenticate and deduplicate partner events before changing trade state | 1 | — | events | API-GOV-013 | UI-GOV-03 | AC-134 | AT-134 ; TS-063, TS-077, TS-089 |
| FR-135 | Detect payload conflicts under the same event key | 1 | — | events | API-GOV-012 | UI-GOV-03 | AC-135 | AT-135 |
| FR-136 | Produce private Khmer-compatible CSV and PDF exports with reproducible cutoffs | 1 | — | exports | API-GOV-017 | UI-GOV-04 | AC-136 | AT-136 ; TS-064, TS-093 |
| FR-137 | Recheck authority and expiry on retrieval | 1 | — | exports | API-GOV-016 | UI-GOV-04 | AC-137 | AT-137 |
