# M08 Advance reservations and orders — build brief

- **Required Capabilities:** reservations, orders, order lines, allocations
- **Depends on:** IAM and organization scope
- **Phase:** 1
- **Type:** Core
- **FRs:** 9

## Functional requirements

| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-061 | M | Reserve inventory atomically under the shared crop pool | The system shall reserve inventory atomically under the shared crop pool. Acceptance: AC-061 (Section 22). Trace: Rules: BR-RES-01; Tables: reservations; API: API-RES-005; UI: UI-RES-01, UI-RES-05 |
| FR-062 | M | Release an unconfirmed hold exactly once at timeout | The system shall release an unconfirmed hold exactly once at timeout. Acceptance: AC-062 (Section 22). Trace: Rules: BR-RES-01; Tables: reservations; API: API-RES-006; UI: UI-RES-01, UI-RES-05 |
| FR-063 | M | Create one order from an active hold and frozen terms | The system shall create one order from an active hold and frozen terms. Acceptance: AC-063 (Section 22). Trace: Rules: BR-RES-02; Tables: orders; API: API-RES-013; UI: UI-RES-02, UI-RES-05 |
| FR-064 | M | Apply cancellation terms by order state and evidence | The system shall apply cancellation terms by order state and evidence. Acceptance: AC-064 (Section 22). Trace: Rules: BR-RES-02; Tables: orders; API: API-RES-014; UI: UI-RES-02, UI-RES-05 |
| FR-065 | M | Price lines using accepted base units and currency | The system shall price lines using accepted base units and currency. Acceptance: AC-065 (Section 22). Trace: Tables: order_lines; API: API-RES-021; UI: UI-RES-03 |
| FR-066 | M | Separate quantity amendments from the original purchase | The system shall separate quantity amendments from the original purchase. Acceptance: AC-066 (Section 22). Trace: Tables: order_lines; API: API-RES-022; UI: UI-RES-03 |
| FR-067 | M | Match forward commitments to measured lots before selling surplus | The system shall match forward commitments to measured lots before selling surplus. Acceptance: AC-067 (Section 22). Trace: Rules: BR-RES-04; Tables: allocations; API: API-RES-028; UI: UI-RES-04, UI-RES-05 |
| FR-068 | M | Prevent a physical lot being assigned beyond its usable balance | The system shall prevent a physical lot being assigned beyond its usable balance. Acceptance: AC-068 (Section 22). Trace: Rules: BR-RES-04; Tables: allocations; API: API-RES-029; UI: UI-RES-04, UI-RES-05 |
| FR-069 | M | Reject a simultaneous competing claim on the same remaining kilograms | The system shall reject a simultaneous competing claim on the same remaining kilograms. Acceptance: AC-069 (Section 22). Trace: Tables: reservations; API: API-RES-005; UI: UI-RES-01, UI-RES-05 |

## Business rules

| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-RES-01 | Reservations | Reserve inventory atomically under the shared crop pool. Two requests for the final 500 kg yield only one successful hold. | Release an unconfirmed hold exactly once at timeout. A second expiry worker changes available quantity by zero. |
| BR-RES-02 | Orders | Create one order from an active hold and frozen terms. Replaying O17 returns one order for 2,000 kg at USD 0.50. | Apply cancellation terms by order state and evidence. A paid order requires a reviewed deposit disposition before final cancellation. |
| BR-RES-04 | Allocations | Match forward commitments to measured lots before selling surplus. A protected 1,800 kg obligation takes precedence over new spot stock. | Prevent a physical lot being assigned beyond its usable balance. A second allocation exceeding available kilograms is rejected. |

## Database tables

### `reservations`
_Reservations for advance reservations and orders. Module: M08 Advance reservations and orders. Kind: doc. Status transitions: Appendix H._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version, doc_no and status. |
| listing_id | UUID | FK→listings; IDX | N | - | Reference to listings in this network. |
| pool_id | UUID | FK→supply_pools; IDX | N | - | Reference to supply pools in this network. |
| buyer_id | UUID | FK→organizations; IDX | N | - | Reference to organizations in this network. |
| quantity | NUMERIC(18,6) | - | N | - | Quantity. Record source precision and unit. |
| expires_at | TIMESTAMPTZ | IDX | N | - | Expires at. UTC instant. |
| operation_key | TEXT | - | N | - | Operation key. |
| source_ref | TEXT | IDX | N | - | Source ref. |
| source_revision | INTEGER | - | N | - | Source revision. |

### `orders`
_Orders for advance reservations and orders. Module: M08 Advance reservations and orders. Kind: doc. Status transitions: Appendix H._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version, doc_no and status. |
| reservation_id | UUID | FK→reservations; IDX | N | - | Reference to reservations in this network. |
| buyer_id | UUID | FK→organizations; IDX | N | - | Reference to organizations in this network. |
| seller_id | UUID | FK→organizations; IDX | N | - | Reference to organizations in this network. |
| kind | TEXT | - | N | - | Kind. |
| total | NUMERIC(18,4) | - | N | - | Total. In document currency. |
| currency | TEXT | - | N | - | Currency. |
| placed_at | TIMESTAMPTZ | IDX | N | - | Placed at. UTC instant. |
| agreement_ref | TEXT | IDX | Y | - | Agreement ref. |
| currency_rate | NUMERIC(18,8) | - | Y | - | Currency rate. Store exact rate at event time. |

### `order_lines`
_Order lines for advance reservations and orders. Module: M08 Advance reservations and orders. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| order_id | UUID | FK→orders; IDX | N | - | Reference to orders in this network. |
| listing_id | UUID | FK→listings; IDX | N | - | Reference to listings in this network. |
| qty | NUMERIC(18,6) | - | N | - | Qty. Record source precision and unit. |
| unit | TEXT | - | N | - | Unit. |
| unit_price | NUMERIC(18,4) | - | N | - | Unit price. In document currency. |
| grade | TEXT | - | N | - | Grade. |
| snapshot | JSONB | - | N | - | Snapshot. |

### `allocations`
_Allocations for advance reservations and orders. Module: M08 Advance reservations and orders. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| reservation_id | UUID | FK→reservations; IDX | N | - | Reference to reservations in this network. |
| lot_id | UUID | FK→lots; IDX | N | - | Reference to lots in this network. |
| quantity | NUMERIC(18,6) | - | N | - | Quantity. Record source precision and unit. |
| committed_at | TIMESTAMPTZ | IDX | N | - | Committed at. UTC instant. |
| released_at | TIMESTAMPTZ | IDX | Y | - | Released at. UTC instant. |
| operation_key | TEXT | - | N | - | Operation key. |

## Status transitions

| Document table | Module | Allowed transitions |
|---|---|---|
| reservations | M08 Advance reservations and orders | held → confirmed → converted; held → expired; held → released; confirmed → released |
| orders | M08 Advance reservations and orders | placed → confirmed → allocated → delivered → settled → completed; placed → cancelled; confirmed → cancelled; delivered → disputed → settled |

## API endpoints

| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-RES-001 | GET | /api/v1/reservations | List reservations (paged, filtered, sorted, scoped). | res.reservations:V | Query: page, page_size, sort, filter, q → 200 Page[ReservationListItem]; 401/403/422. |
| API-RES-002 | POST | /api/v1/reservations | Create reservations (draft for documents). | res.reservations:C | ReservationCreate → 201 ReservationRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-RES-003 | GET | /api/v1/reservations/{id} | Get one reservations with lines and links. | res.reservations:V | → 200 ReservationRead; 404. |
| API-RES-004 | PATCH | /api/v1/reservations/{id} | Update reservations (draft/editable fields only). | res.reservations:U | ReservationUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-RES-005 | POST | /api/v1/reservations/{id}/reserve | Lock availability and return a dated claim or a conflict. | res.reservations:M | ReserveRequest (source ID, version where applicable, parameters) → 200 ReservationRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-RES-006 | POST | /api/v1/reservations/{id}/release | Verify release gates and record the final disposition once. | res.reservations:M | ReleaseRequest (source ID, version where applicable, parameters) → 200 ReservationRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-RES-007 | POST | /api/v1/reservations/{id}/confirm | Confirm action on reservations. | res.reservations:M | ConfirmRequest (source ID, version where applicable, parameters) → 200 ReservationRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-RES-008 | GET | /api/v1/reservations/{id}/history | Read-only view "history" of reservations. | res.reservations:V | Query parameters → 200 HistoryResponse. |
| API-RES-009 | GET | /api/v1/orders | List orders (paged, filtered, sorted, scoped). | res.orders:V | Query: page, page_size, sort, filter, q → 200 Page[OrderListItem]; 401/403/422. |
| API-RES-010 | POST | /api/v1/orders | Create orders (draft for documents). | res.orders:C | OrderCreate → 201 OrderRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-RES-011 | GET | /api/v1/orders/{id} | Get one orders with lines and links. | res.orders:V | → 200 OrderRead; 404. |
| API-RES-012 | PATCH | /api/v1/orders/{id} | Update orders (draft/editable fields only). | res.orders:U | OrderUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-RES-013 | POST | /api/v1/orders/{id}/place | Place action on orders. | res.orders:M | PlaceRequest (source ID, version where applicable, parameters) → 200 OrderRead; 409 INVALID_STATE, 422. |
| API-RES-014 | POST | /api/v1/orders/{id}/cancel | Cancel action on orders. | res.orders:M | CancelRequest (source ID, version where applicable, reason) → 200 OrderRead; 409 INVALID_STATE, 422. |
| API-RES-015 | POST | /api/v1/orders/{id}/complete | Complete action on orders. | res.orders:M | CompleteRequest (source ID, version where applicable, parameters) → 200 OrderRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-RES-016 | GET | /api/v1/orders/{id}/history | Read-only view "history" of orders. | res.orders:V | Query parameters → 200 HistoryResponse. |
| API-RES-017 | GET | /api/v1/order-lines | List order lines (paged, filtered, sorted, scoped). | res.order_lines:V | Query: page, page_size, sort, filter, q → 200 Page[OrderLineListItem]; 401/403/422. |
| API-RES-018 | POST | /api/v1/order-lines | Create order lines (draft for documents). | res.order_lines:C | OrderLineCreate → 201 OrderLineRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-RES-019 | GET | /api/v1/order-lines/{id} | Get one order lines with lines and links. | res.order_lines:V | → 200 OrderLineRead; 404. |
| API-RES-020 | PATCH | /api/v1/order-lines/{id} | Update order lines (draft/editable fields only). | res.order_lines:U | OrderLineUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-RES-021 | POST | /api/v1/order-lines/{id}/calculate | Compute all applicable amounts from versioned inputs on the server. | res.order_lines:M | CalculateRequest (source ID, version where applicable, parameters) → 200 OrderLineRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-RES-022 | POST | /api/v1/order-lines/{id}/adjust | Adjust action on order lines. | res.order_lines:M | AdjustRequest (source ID, version where applicable, parameters) → 200 OrderLineRead; 409 INVALID_STATE, 422. |
| API-RES-023 | GET | /api/v1/order-lines/{id}/history | Read-only view "history" of order lines. | res.order_lines:V | Query parameters → 200 HistoryResponse. |
| API-RES-024 | GET | /api/v1/allocations | List allocations (paged, filtered, sorted, scoped). | res.allocations:V | Query: page, page_size, sort, filter, q → 200 Page[AllocationListItem]; 401/403/422. |
| API-RES-025 | POST | /api/v1/allocations | Create allocations (draft for documents). | res.allocations:C | AllocationCreate → 201 AllocationRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-RES-026 | GET | /api/v1/allocations/{id} | Get one allocations with lines and links. | res.allocations:V | → 200 AllocationRead; 404. |
| API-RES-027 | PATCH | /api/v1/allocations/{id} | Update allocations (draft/editable fields only). | res.allocations:U | AllocationUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-RES-028 | POST | /api/v1/allocations/{id}/assign | Assign action on allocations. | res.allocations:M | AssignRequest (source ID, version where applicable, parameters) → 200 AllocationRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-RES-029 | POST | /api/v1/allocations/{id}/release | Verify release gates and record the final disposition once. | res.allocations:M | ReleaseRequest (source ID, version where applicable, parameters) → 200 AllocationRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-RES-030 | GET | /api/v1/allocations/{id}/history | Read-only view "history" of allocations. | res.allocations:V | Query parameters → 200 HistoryResponse. |

## UI screens

| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-RES-01 | Advance reservations and orders > Reservations | /res/reservations | Reserve inventory atomically under the shared crop pool. | List and record detail. Show listing id, pool id, buyer id, quantity, expires at, operation key. | Filter, Inspect, reserve, release, confirm | res.reservations: API-RES-001–008 |
| UI-RES-02 | Advance reservations and orders > Orders | /res/orders | Create one order from an active hold and frozen terms. | List and record detail. Show reservation id, buyer id, seller id, kind, total, currency. | Filter, Inspect, place, cancel, complete | res.orders: API-RES-009–016 |
| UI-RES-03 | Advance reservations and orders > Order lines | /res/order-lines | Price lines using accepted base units and currency. | List and record detail. Show order id, listing id, qty, unit, unit price, grade. | Filter, Inspect, calculate, adjust | res.order_lines: API-RES-017–023 |
| UI-RES-04 | Advance reservations and orders > Allocations | /res/allocations | Match forward commitments to measured lots before selling surplus. | List and record detail. Show reservation id, lot id, quantity, committed at, released at, operation key. | Filter, Inspect, assign, release | res.allocations: API-RES-024–030 |
| UI-RES-05 | Advance reservations and orders > Commitment review | /res/workspace | Commitment review across linked records. | Branch, authorized staff, record reference, crop and trade context, current state and authorized actions. | Review source, confirm action and reconcile result | res.reservations: API-RES-001–008; res.orders: API-RES-009–016; res.allocations: API-RES-024–030 |

## Acceptance criteria

| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-061 | Reserve inventory atomically under the shared crop pool | FR-061; BR-RES-01 | Two requests for the final 500 kg yield only one successful hold. |
| AC-062 | Release an unconfirmed hold exactly once at timeout | FR-062; BR-RES-01 | A second expiry worker changes available quantity by zero. |
| AC-063 | Create one order from an active hold and frozen terms | FR-063; BR-RES-02 | Replaying O17 returns one order for 2,000 kg at USD 0.50. |
| AC-064 | Apply cancellation terms by order state and evidence | FR-064; BR-RES-02 | A paid order requires a reviewed deposit disposition before final cancellation. |
| AC-065 | Price lines using accepted base units and currency | FR-065 | 2,000 kg at USD 0.50 gives USD 1,000 provisional value. |
| AC-066 | Separate quantity amendments from the original purchase | FR-066 | An approved 1,800 kg revision keeps the original 2,000 kg record. |
| AC-067 | Match forward commitments to measured lots before selling surplus | FR-067; BR-RES-04 | A protected 1,800 kg obligation takes precedence over new spot stock. |
| AC-068 | Prevent a physical lot being assigned beyond its usable balance | FR-068; BR-RES-04 | A second allocation exceeding available kilograms is rejected. |
| AC-069 | Reject a simultaneous competing claim on the same remaining kilograms | FR-069 | Two claims for the last 500 kg across two channels create one hold. |

## Traceability

| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-061 | Reserve inventory atomically under the shared crop pool | 1 | BR-RES-01 | reservations | API-RES-005 | UI-RES-01, UI-RES-05 | AC-061 | AT-061 ; TS-029, TS-065, TS-066, TS-076, TS-092 |
| FR-062 | Release an unconfirmed hold exactly once at timeout | 1 | BR-RES-01 | reservations | API-RES-006 | UI-RES-01, UI-RES-05 | AC-062 | AT-062 |
| FR-063 | Create one order from an active hold and frozen terms | 1 | BR-RES-02 | orders | API-RES-013 | UI-RES-02, UI-RES-05 | AC-063 | AT-063 ; TS-030, TS-090 |
| FR-064 | Apply cancellation terms by order state and evidence | 1 | BR-RES-02 | orders | API-RES-014 | UI-RES-02, UI-RES-05 | AC-064 | AT-064 |
| FR-065 | Price lines using accepted base units and currency | 1 | — | order_lines | API-RES-021 | UI-RES-03 | AC-065 | AT-065 ; TS-031 |
| FR-066 | Separate quantity amendments from the original purchase | 1 | — | order_lines | API-RES-022 | UI-RES-03 | AC-066 | AT-066 |
| FR-067 | Match forward commitments to measured lots before selling surplus | 1 | BR-RES-04 | allocations | API-RES-028 | UI-RES-04, UI-RES-05 | AC-067 | AT-067 ; TS-032, TS-078 |
| FR-068 | Prevent a physical lot being assigned beyond its usable balance | 1 | BR-RES-04 | allocations | API-RES-029 | UI-RES-04, UI-RES-05 | AC-068 | AT-068 |
| FR-069 | Reject a simultaneous competing claim on the same remaining kilograms | 1 | — | reservations | API-RES-005 | UI-RES-01, UI-RES-05 | AC-069 | AT-069 ; TS-029, TS-065, TS-066, TS-076, TS-092 |
