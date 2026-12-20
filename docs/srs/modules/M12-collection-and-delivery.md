# M12 Collection and delivery — build brief

- **Required Capabilities:** shipments, cargo, handoffs, proofs
- **Depends on:** IAM and organization scope
- **Phase:** 1
- **Type:** Core
- **FRs:** 8

## Functional requirements

| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-096 | M | Support buyer pickup, farmer delivery and third-party transport | The system shall support buyer pickup, farmer delivery and third-party transport. Acceptance: AC-096 (Section 22). Trace: Rules: BR-LOG-01; Tables: shipments; API: API-LOG-005; UI: UI-LOG-01 |
| FR-097 | M | Dispatch only allocated lots with a confirmed collection window | The system shall dispatch only allocated lots with a confirmed collection window. Acceptance: AC-097 (Section 22). Trace: Rules: BR-LOG-01; Tables: shipments; API: API-LOG-006; UI: UI-LOG-01 |
| FR-098 | M | Validate scanned lot and quantity against the shipment manifest | The system shall validate scanned lot and quantity against the shipment manifest. Acceptance: AC-098 (Section 22). Trace: Rules: BR-LOG-02; Tables: cargo; API: API-LOG-011; UI: UI-LOG-02 |
| FR-099 | M | Prevent one allocation from being loaded twice | The system shall prevent one allocation from being loaded twice. Acceptance: AC-099 (Section 22). Trace: Rules: BR-LOG-02; Tables: cargo; API: API-LOG-010; UI: UI-LOG-02 |
| FR-100 | M | Record named custody changes at pickup and arrival | The system shall record named custody changes at pickup and arrival. Acceptance: AC-100 (Section 22). Trace: Tables: handoffs; API: API-LOG-016; UI: UI-LOG-03 |
| FR-101 | M | Confirm receipt separately from quality acceptance | The system shall confirm receipt separately from quality acceptance. Acceptance: AC-101 (Section 22). Trace: Tables: handoffs; API: API-LOG-015; UI: UI-LOG-03 |
| FR-102 | M | Capture delivery proof or a documented failed attempt | The system shall capture delivery proof or a documented failed attempt. Acceptance: AC-102 (Section 22). Trace: Tables: proofs; API: API-LOG-020; UI: UI-LOG-04 |
| FR-103 | M | Verify recipient authority before final delivery status | The system shall verify recipient authority before final delivery status. Acceptance: AC-103 (Section 22). Trace: Tables: proofs; API: API-LOG-019; UI: UI-LOG-04 |

## Business rules

| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-LOG-01 | Shipments | Support buyer pickup, farmer delivery and third-party transport. Pickup has zero automatically added freight in the pilot. | Dispatch only allocated lots with a confirmed collection window. An unmapped shipment cannot leave the farm. |
| BR-LOG-02 | Cargo | Validate scanned lot and quantity against the shipment manifest. Scanning a lot from a different seller fails. | Prevent one allocation from being loaded twice. A repeated scan adds zero kilograms. |

## Database tables

### `shipments`
_Shipments for collection and delivery. Module: M12 Collection and delivery. Kind: doc. Status transitions: Appendix H._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version, doc_no and status. |
| order_id | UUID | FK→orders; IDX | N | - | Reference to orders in this network. |
| schedule_id | UUID | FK→schedules; IDX | Y | - | Reference to schedules in this network. |
| mode | TEXT | - | N | - | Mode. |
| origin_ref | TEXT | IDX | N | - | Origin ref. |
| destination_ref | TEXT | IDX | N | - | Destination ref. |
| carrier_id | UUID | FK→users; IDX | Y | - | Reference to users in this network. |
| fee | NUMERIC(18,4) | - | N | - | Fee. In document currency. |
| currency | TEXT | - | N | - | Currency. |
| operation_key | TEXT | - | N | - | Operation key. |

### `cargo`
_Cargo for collection and delivery. Module: M12 Collection and delivery. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| shipment_id | UUID | FK→shipments; IDX | N | - | Reference to shipments in this network. |
| lot_id | UUID | FK→lots; IDX | N | - | Reference to lots in this network. |
| quantity | NUMERIC(18,6) | - | N | - | Quantity. Record source precision and unit. |
| package_count | INTEGER | - | N | - | Package count. |
| seal_ref | TEXT | IDX | Y | - | Seal ref. |

### `handoffs`
_Handoffs for collection and delivery. Module: M12 Collection and delivery. Kind: ledger._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "ledger": UUID id, tenant_id, created_at, created_by, organization scope as applicable; immutable event. |
| shipment_id | UUID | FK→shipments; IDX | N | - | Reference to shipments in this network. |
| actor_id | UUID | FK→users; IDX | N | - | Reference to users in this network. |
| previous_holder | TEXT | - | N | - | Previous holder. |
| next_holder | TEXT | - | N | - | Next holder. |
| at_time | TIMESTAMPTZ | - | N | - | At time. UTC instant. |
| event_key | TEXT | - | N | - | Event key. |

### `proofs`
_Proofs for collection and delivery. Module: M12 Collection and delivery. Kind: ledger._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "ledger": UUID id, tenant_id, created_at, created_by, organization scope as applicable; immutable event. |
| shipment_id | UUID | FK→shipments; IDX | N | - | Reference to shipments in this network. |
| recipient_ref | TEXT | IDX | N | - | Recipient ref. |
| proof_ref | TEXT | IDX | N | - | Proof ref. |
| result | TEXT | - | N | - | Result. |
| captured_at | TIMESTAMPTZ | IDX | N | - | Captured at. UTC instant. |
| reason | TEXT | - | Y | - | Reason. |

## Status transitions

| Document table | Module | Allowed transitions |
|---|---|---|
| shipments | M12 Collection and delivery | planned → dispatched → delivered; dispatched → failed → dispatched; failed → returned |

## API endpoints

| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-LOG-001 | GET | /api/v1/shipments | List shipments (paged, filtered, sorted, scoped). | log.shipments:V | Query: page, page_size, sort, filter, q → 200 Page[ShipmentListItem]; 401/403/422. |
| API-LOG-002 | POST | /api/v1/shipments | Create shipments (draft for documents). | log.shipments:C | ShipmentCreate → 201 ShipmentRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-LOG-003 | GET | /api/v1/shipments/{id} | Get one shipments with lines and links. | log.shipments:V | → 200 ShipmentRead; 404. |
| API-LOG-004 | PATCH | /api/v1/shipments/{id} | Update shipments (draft/editable fields only). | log.shipments:U | ShipmentUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-LOG-005 | POST | /api/v1/shipments/{id}/plan | Plan action on shipments. | log.shipments:M | PlanRequest (source ID, version where applicable, parameters) → 200 ShipmentRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-LOG-006 | POST | /api/v1/shipments/{id}/dispatch | Dispatch action on shipments. | log.shipments:M | DispatchRequest (source ID, version where applicable, parameters) → 200 ShipmentRead; 409 INVALID_STATE / APPROVAL_REQUIRED, 422. Idempotency-Key. |
| API-LOG-007 | GET | /api/v1/shipments/{id}/history | Read-only view "history" of shipments. | log.shipments:V | Query parameters → 200 HistoryResponse. |
| API-LOG-008 | GET | /api/v1/cargo | List cargo (paged, filtered, sorted, scoped). | log.cargo:V | Query: page, page_size, sort, filter, q → 200 Page[CargoListItem]; 401/403/422. |
| API-LOG-009 | GET | /api/v1/cargo/{id} | Get one cargo with lines and links. | log.cargo:V | → 200 CargoRead; 404. |
| API-LOG-010 | POST | /api/v1/cargo/{id}/remove | Remove action on cargo. | log.cargo:M | RemoveRequest (source ID, version where applicable, parameters) → 200 CargoRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-LOG-011 | POST | /api/v1/cargo/scan | Scan action on cargo. | log.cargo:M | ScanRequest (source ID, version where applicable, parameters) → 200 CargoRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-LOG-012 | GET | /api/v1/cargo/{id}/history | Read-only view "history" of cargo. | log.cargo:V | Query parameters → 200 HistoryResponse. |
| API-LOG-013 | GET | /api/v1/handoffs | List handoffs (paged, filtered, sorted, scoped). | log.handoffs:V | Query: page, page_size, sort, filter, q → 200 Page[HandoffListItem]; 401/403/422. |
| API-LOG-014 | GET | /api/v1/handoffs/{id} | Get one handoffs with lines and links. | log.handoffs:V | → 200 HandoffRead; 404. |
| API-LOG-015 | POST | /api/v1/handoffs/{id}/confirm | Confirm action on handoffs. | log.handoffs:M | ConfirmRequest (source ID, version where applicable, parameters) → 200 HandoffRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-LOG-016 | POST | /api/v1/handoffs/record | Record action on handoffs. | log.handoffs:M | RecordRequest (source ID, version where applicable, parameters) → 200 HandoffRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-LOG-017 | GET | /api/v1/proofs | List proofs (paged, filtered, sorted, scoped). | log.proofs:V | Query: page, page_size, sort, filter, q → 200 Page[ProofListItem]; 401/403/422. |
| API-LOG-018 | GET | /api/v1/proofs/{id} | Get one proofs with lines and links. | log.proofs:V | → 200 ProofRead; 404. |
| API-LOG-019 | POST | /api/v1/proofs/{id}/verify | Verify action on proofs. | log.proofs:M | VerifyRequest (source ID, version where applicable, parameters) → 200 ProofRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-LOG-020 | POST | /api/v1/proofs/record | Record action on proofs. | log.proofs:M | RecordRequest (source ID, version where applicable, parameters) → 200 ProofRead; 409 INVALID_STATE, 422. Idempotency-Key. |

## UI screens

| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-LOG-01 | Collection and delivery > Shipments | /log/shipments | Support buyer pickup, farmer delivery and third-party transport. | List and record detail. Show order id, schedule id, mode, origin ref, destination ref, carrier id. | Filter, Inspect, plan, dispatch | log.shipments: API-LOG-001–007 |
| UI-LOG-02 | Collection and delivery > Cargo | /log/cargo | Validate scanned lot and quantity against the shipment manifest. | List and record detail. Show shipment id, lot id, quantity, package count, seal ref. | Filter, Inspect, scan, remove | log.cargo: API-LOG-008–012 |
| UI-LOG-03 | Collection and delivery > Handoffs | /log/handoffs | Record named custody changes at pickup and arrival. | List and record detail. Show shipment id, actor id, previous holder, next holder, at time, event key. | Filter, Inspect, record, confirm | log.handoffs: API-LOG-013–016 |
| UI-LOG-04 | Collection and delivery > Proofs | /log/proofs | Capture delivery proof or a documented failed attempt. | List and record detail. Show shipment id, recipient ref, proof ref, result, captured at, reason. | Filter, Inspect, record, verify | log.proofs: API-LOG-017–020 |

## Acceptance criteria

| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-096 | Support buyer pickup, farmer delivery and third-party transport | FR-096; BR-LOG-01 | Pickup has zero automatically added freight in the pilot. |
| AC-097 | Dispatch only allocated lots with a confirmed collection window | FR-097; BR-LOG-01 | An unmapped shipment cannot leave the farm. |
| AC-098 | Validate scanned lot and quantity against the shipment manifest | FR-098; BR-LOG-02 | Scanning a lot from a different seller fails. |
| AC-099 | Prevent one allocation from being loaded twice | FR-099; BR-LOG-02 | A repeated scan adds zero kilograms. |
| AC-100 | Record named custody changes at pickup and arrival | FR-100 | An unconfirmed arrival leaves the carrier responsible. |
| AC-101 | Confirm receipt separately from quality acceptance | FR-101 | A signed arrival does not automatically accept all produce. |
| AC-102 | Capture delivery proof or a documented failed attempt | FR-102 | An unavailable receiver leaves the shipment pending redelivery. |
| AC-103 | Verify recipient authority before final delivery status | FR-103 | A forwarded pickup reference alone cannot release cargo. |

## Traceability

| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-096 | Support buyer pickup, farmer delivery and third-party transport | 1 | BR-LOG-01 | shipments | API-LOG-005 | UI-LOG-01 | AC-096 | AT-096 ; TS-045, TS-083, TS-087 |
| FR-097 | Dispatch only allocated lots with a confirmed collection window | 1 | BR-LOG-01 | shipments | API-LOG-006 | UI-LOG-01 | AC-097 | AT-097 |
| FR-098 | Validate scanned lot and quantity against the shipment manifest | 1 | BR-LOG-02 | cargo | API-LOG-011 | UI-LOG-02 | AC-098 | AT-098 ; TS-046 |
| FR-099 | Prevent one allocation from being loaded twice | 1 | BR-LOG-02 | cargo | API-LOG-010 | UI-LOG-02 | AC-099 | AT-099 |
| FR-100 | Record named custody changes at pickup and arrival | 1 | — | handoffs | API-LOG-016 | UI-LOG-03 | AC-100 | AT-100 ; TS-047 |
| FR-101 | Confirm receipt separately from quality acceptance | 1 | — | handoffs | API-LOG-015 | UI-LOG-03 | AC-101 | AT-101 |
| FR-102 | Capture delivery proof or a documented failed attempt | 1 | — | proofs | API-LOG-020 | UI-LOG-04 | AC-102 | AT-102 ; TS-048, TS-088 |
| FR-103 | Verify recipient authority before final delivery status | 1 | — | proofs | API-LOG-019 | UI-LOG-04 | AC-103 | AT-103 |
