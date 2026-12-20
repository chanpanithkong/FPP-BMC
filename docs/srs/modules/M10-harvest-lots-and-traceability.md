# M10 Harvest lots and traceability — build brief

- **Required Capabilities:** lots, weighings, movements, lot links
- **Depends on:** IAM and organization scope
- **Phase:** 1
- **Type:** Core
- **FRs:** 9

## Functional requirements

| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-079 | M | Assign unique lot codes to actual picked produce | The system shall assign unique lot codes to actual picked produce. Acceptance: AC-079 (Section 22). Trace: Rules: BR-LOT-01; Tables: lots; API: API-LOT-004; UI: UI-LOT-01, UI-LOT-05 |
| FR-080 | M | Release measured usable supply only after reconciliation | The system shall release measured usable supply only after reconciliation. Acceptance: AC-080 (Section 22). Trace: Rules: BR-LOT-01; Tables: lots; API: API-LOT-003; UI: UI-LOT-01, UI-LOT-05 |
| FR-081 | M | Subtract tare in a common base unit and reject nonpositive net | The system shall subtract tare in a common base unit and reject nonpositive net. Acceptance: AC-081 (Section 22). Trace: Rules: BR-LOT-02; Tables: weighings; API: API-LOT-009; UI: UI-LOT-02 |
| FR-082 | M | Correct readings through a linked revision | The system shall correct readings through a linked revision. Acceptance: AC-082 (Section 22). Trace: Rules: BR-LOT-02; Tables: weighings; API: API-LOT-008; UI: UI-LOT-02 |
| FR-083 | M | Maintain an immutable physical quantity ledger per lot | The system shall maintain an immutable physical quantity ledger per lot. Acceptance: AC-083 (Section 22). Trace: Tables: movements; API: API-LOT-013; UI: UI-LOT-03, UI-LOT-05 |
| FR-084 | M | Reject duplicate stock effects on retry | The system shall reject duplicate stock effects on retry. Acceptance: AC-084 (Section 22). Trace: Tables: movements; API: API-LOT-012; UI: UI-LOT-03, UI-LOT-05 |
| FR-085 | M | Conserve mass when splitting a lot into tagged consignments | The system shall conserve mass when splitting a lot into tagged consignments. Acceptance: AC-085 (Section 22). Trace: Tables: lot_links; API: API-LOT-018; UI: UI-LOT-04, UI-LOT-05 |
| FR-086 | M | Trace a consumer package to its farm and source season | The system shall trace a consumer package to its farm and source season. Acceptance: AC-086 (Section 22). Trace: Tables: lot_links; API: API-LOT-019; UI: UI-LOT-04, UI-LOT-05 |
| FR-087 | M | Prevent child lot quantities exceeding the unallocated parent weight | The system shall prevent child lot quantities exceeding the unallocated parent weight. Acceptance: AC-087 (Section 22). Trace: Tables: lot_links; API: API-LOT-018; UI: UI-LOT-04, UI-LOT-05 |

## Business rules

| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-LOT-01 | Lots | Assign unique lot codes to actual picked produce. Two lots picked on the same day retain separate QR references. | Release measured usable supply only after reconciliation. Unallocated kilograms from active forward obligations cannot reappear as spot supply. |
| BR-LOT-02 | Weighings | Subtract tare in a common base unit and reject nonpositive net. 1,850 kg gross less 50 kg tare yields 1,800 kg net. | Correct readings through a linked revision. Changing tare creates a new reading with the original retained. |

## Database tables

### `lots`
_Lots for harvest lots and traceability. Module: M10 Harvest lots and traceability. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| season_id | UUID | FK→seasons; IDX | N | - | Reference to seasons in this network. |
| harvest_on | DATE | - | N | - | Harvest on. |
| grade | TEXT | - | N | - | Grade. |
| lot_code | TEXT | IDX | N | - | Lot code. |
| measured | NUMERIC(18,6) | - | N | - | Measured. Record source precision and unit. |
| usable | NUMERIC(18,6) | - | N | - | Usable. Record source precision and unit. |
| location | TEXT | - | N | - | Location. |
| state | TEXT | - | N | - | State. |
| pool_id | UUID | FK→supply_pools; IDX | N | - | Reference to supply pools in this network. |

### `weighings`
_Weighings for harvest lots and traceability. Module: M10 Harvest lots and traceability. Kind: ledger._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "ledger": UUID id, tenant_id, created_at, created_by, organization scope as applicable; immutable event. |
| lot_id | UUID | FK→lots; IDX | N | - | Reference to lots in this network. |
| gross | NUMERIC(18,6) | - | N | - | Gross. Record source precision and unit. |
| tare | NUMERIC(18,6) | - | N | - | Tare. Record source precision and unit. |
| net | NUMERIC(18,6) | - | N | - | Net. Record source precision and unit. |
| unit | TEXT | - | N | - | Unit. |
| device_ref | TEXT | IDX | N | - | Device ref. |
| measured_at | TIMESTAMPTZ | IDX | N | - | Measured at. UTC instant. |
| supersedes_id | UUID | FK→weighings; IDX | Y | - | Reference to weighings in this network. |

### `movements`
_Movements for harvest lots and traceability. Module: M10 Harvest lots and traceability. Kind: ledger._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "ledger": UUID id, tenant_id, created_at, created_by, organization scope as applicable; immutable event. |
| lot_id | UUID | FK→lots; IDX | N | - | Reference to lots in this network. |
| delta | NUMERIC(18,6) | - | N | - | Delta. Record source precision and unit. |
| reason | TEXT | - | N | - | Reason. |
| location | TEXT | - | N | - | Location. |
| event_key | TEXT | - | N | - | Event key. |
| at_time | TIMESTAMPTZ | - | N | - | At time. UTC instant. |
| reversal_id | UUID | FK→movements; IDX | Y | - | Reference to movements in this network. |

### `lot_links`
_Lot links for harvest lots and traceability. Module: M10 Harvest lots and traceability. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| parent_id | UUID | FK→lots; IDX | N | - | Reference to lots in this network. |
| child_id | UUID | FK→lots; IDX | N | - | Reference to lots in this network. |
| quantity | NUMERIC(18,6) | - | N | - | Quantity. Record source precision and unit. |
| event_ref | TEXT | IDX | N | - | Event ref. |

## API endpoints

| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-LOT-001 | GET | /api/v1/lots | List lots (paged, filtered, sorted, scoped). | lot.lots:V | Query: page, page_size, sort, filter, q → 200 Page[LotListItem]; 401/403/422. |
| API-LOT-002 | GET | /api/v1/lots/{id} | Get one lots with lines and links. | lot.lots:V | → 200 LotRead; 404. |
| API-LOT-003 | POST | /api/v1/lots/{id}/release | Verify release gates and record the final disposition once. | lot.lots:M | ReleaseRequest (source ID, version where applicable, parameters) → 200 LotRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-LOT-004 | POST | /api/v1/lots/register | Register action on lots. | lot.lots:M | RegisterRequest (source ID, version where applicable, parameters) → 200 LotRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-LOT-005 | GET | /api/v1/lots/{id}/history | Read-only view "history" of lots. | lot.lots:V | Query parameters → 200 HistoryResponse. |
| API-LOT-006 | GET | /api/v1/weighings | List weighings (paged, filtered, sorted, scoped). | lot.weighings:V | Query: page, page_size, sort, filter, q → 200 Page[WeighingListItem]; 401/403/422. |
| API-LOT-007 | GET | /api/v1/weighings/{id} | Get one weighings with lines and links. | lot.weighings:V | → 200 WeighingRead; 404. |
| API-LOT-008 | POST | /api/v1/weighings/{id}/correct | Correct action on weighings. | lot.weighings:M | CorrectRequest (source ID, version where applicable, parameters) → 200 WeighingRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-LOT-009 | POST | /api/v1/weighings/record | Record action on weighings. | lot.weighings:M | RecordRequest (source ID, version where applicable, parameters) → 200 WeighingRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-LOT-010 | GET | /api/v1/movements | List movements (paged, filtered, sorted, scoped). | lot.movements:V | Query: page, page_size, sort, filter, q → 200 Page[MovementListItem]; 401/403/422. |
| API-LOT-011 | GET | /api/v1/movements/{id} | Get one movements with lines and links. | lot.movements:V | → 200 MovementRead; 404. |
| API-LOT-012 | POST | /api/v1/movements/{id}/reverse | Append a compensating event with the original reference and reason. | lot.movements:M | ReverseRequest (source ID, version where applicable, reason) → 200 MovementRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-LOT-013 | POST | /api/v1/movements/record | Record action on movements. | lot.movements:M | RecordRequest (source ID, version where applicable, parameters) → 200 MovementRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-LOT-014 | GET | /api/v1/lot-links | List lot links (paged, filtered, sorted, scoped). | lot.lot_links:V | Query: page, page_size, sort, filter, q → 200 Page[LotLinkListItem]; 401/403/422. |
| API-LOT-015 | POST | /api/v1/lot-links | Create lot links (draft for documents). | lot.lot_links:C | LotLinkCreate → 201 LotLinkRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-LOT-016 | GET | /api/v1/lot-links/{id} | Get one lot links with lines and links. | lot.lot_links:V | → 200 LotLinkRead; 404. |
| API-LOT-017 | PATCH | /api/v1/lot-links/{id} | Update lot links (draft/editable fields only). | lot.lot_links:U | LotLinkUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-LOT-018 | POST | /api/v1/lot-links/{id}/split | Split action on lot links. | lot.lot_links:M | SplitRequest (source ID, version where applicable, parameters) → 200 LotLinkRead; 409 INVALID_STATE, 422. |
| API-LOT-019 | POST | /api/v1/lot-links/{id}/trace | Trace action on lot links. | lot.lot_links:M | TraceRequest (source ID, version where applicable, parameters) → 200 LotLinkRead; 409 INVALID_STATE, 422. |
| API-LOT-020 | GET | /api/v1/lot-links/{id}/history | Read-only view "history" of lot links. | lot.lot_links:V | Query parameters → 200 HistoryResponse. |

## UI screens

| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-LOT-01 | Harvest lots and traceability > Lots | /lot/lots | Assign unique lot codes to actual picked produce. | List and record detail. Show season id, harvest on, grade, lot code, measured, usable. | Filter, Inspect, register, release | lot.lots: API-LOT-001–005 |
| UI-LOT-02 | Harvest lots and traceability > Weighings | /lot/weighings | Subtract tare in a common base unit and reject nonpositive net. | List and record detail. Show lot id, gross, tare, net, unit, device ref. | Filter, Inspect, record, correct | lot.weighings: API-LOT-006–009 |
| UI-LOT-03 | Harvest lots and traceability > Movements | /lot/movements | Maintain an immutable physical quantity ledger per lot. | List and record detail. Show lot id, delta, reason, location, event key, at time. | Filter, Inspect, record, reverse | lot.movements: API-LOT-010–013 |
| UI-LOT-04 | Harvest lots and traceability > Lot links | /lot/lot-links | Conserve mass when splitting a lot into tagged consignments. | List and record detail. Show parent id, child id, quantity, event ref. | Filter, Inspect, split, trace | lot.lot_links: API-LOT-014–020 |
| UI-LOT-05 | Harvest lots and traceability > Trace a consignment | /lot/workspace | Trace a consignment across linked records. | Branch, authorized staff, record reference, crop and trade context, current state and authorized actions. | Review source, confirm action and reconcile result | lot.lots: API-LOT-001–005; lot.lot_links: API-LOT-014–020; lot.movements: API-LOT-010–013 |

## Acceptance criteria

| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-079 | Assign unique lot codes to actual picked produce | FR-079; BR-LOT-01 | Two lots picked on the same day retain separate QR references. |
| AC-080 | Release measured usable supply only after reconciliation | FR-080; BR-LOT-01 | Unallocated kilograms from active forward obligations cannot reappear as spot supply. |
| AC-081 | Subtract tare in a common base unit and reject nonpositive net | FR-081; BR-LOT-02 | 1,850 kg gross less 50 kg tare yields 1,800 kg net. |
| AC-082 | Correct readings through a linked revision | FR-082; BR-LOT-02 | Changing tare creates a new reading with the original retained. |
| AC-083 | Maintain an immutable physical quantity ledger per lot | FR-083 | 1,800 kg received and 1,700 kg accepted leave 100 kg in disputed custody until disposition. |
| AC-084 | Reject duplicate stock effects on retry | FR-084 | Replaying dispatch does not subtract the load twice. |
| AC-085 | Conserve mass when splitting a lot into tagged consignments | FR-085 | 1,200 kg and 600 kg consume exactly 1,800 kg from the source. |
| AC-086 | Trace a consumer package to its farm and source season | FR-086 | An authorized lookup follows child, parent, season and farm without revealing private contacts. |
| AC-087 | Prevent child lot quantities exceeding the unallocated parent weight | FR-087 | Splitting 1800 kg into 1000 and 850 kg fails atomically. |

## Traceability

| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-079 | Assign unique lot codes to actual picked produce | 1 | BR-LOT-01 | lots | API-LOT-004 | UI-LOT-01, UI-LOT-05 | AC-079 | AT-079 ; TS-037, TS-078, TS-079, TS-080, TS-081, TS-094 |
| FR-080 | Release measured usable supply only after reconciliation | 1 | BR-LOT-01 | lots | API-LOT-003 | UI-LOT-01, UI-LOT-05 | AC-080 | AT-080 |
| FR-081 | Subtract tare in a common base unit and reject nonpositive net | 1 | BR-LOT-02 | weighings | API-LOT-009 | UI-LOT-02 | AC-081 | AT-081 ; TS-038, TS-081 |
| FR-082 | Correct readings through a linked revision | 1 | BR-LOT-02 | weighings | API-LOT-008 | UI-LOT-02 | AC-082 | AT-082 |
| FR-083 | Maintain an immutable physical quantity ledger per lot | 1 | — | movements | API-LOT-013 | UI-LOT-03, UI-LOT-05 | AC-083 | AT-083 ; TS-039, TS-080 |
| FR-084 | Reject duplicate stock effects on retry | 1 | — | movements | API-LOT-012 | UI-LOT-03, UI-LOT-05 | AC-084 | AT-084 |
| FR-085 | Conserve mass when splitting a lot into tagged consignments | 1 | — | lot_links | API-LOT-018 | UI-LOT-04, UI-LOT-05 | AC-085 | AT-085 ; TS-040, TS-079 |
| FR-086 | Trace a consumer package to its farm and source season | 1 | — | lot_links | API-LOT-019 | UI-LOT-04, UI-LOT-05 | AC-086 | AT-086 |
| FR-087 | Prevent child lot quantities exceeding the unallocated parent weight | 1 | — | lot_links | API-LOT-018 | UI-LOT-04, UI-LOT-05 | AC-087 | AT-087 ; TS-040, TS-079 |
