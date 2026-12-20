# M13 Deposits and final settlement — build brief

- **Required Capabilities:** intents, payments, invoices, refunds
- **Depends on:** IAM and organization scope
- **Phase:** 1
- **Type:** Core
- **FRs:** 9

## Functional requirements

| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-104 | M | Generate a dynamic KHQR request for the exact approved deposit or balance | The system shall generate a dynamic KHQR request for the exact approved deposit or balance. Acceptance: AC-104 (Section 22). Trace: Rules: BR-PAY-01; Tables: intents; API: API-PAY-004; UI: UI-PAY-01, UI-PAY-05 |
| FR-105 | M | Reconcile an expired intent before creating a new payable attempt | The system shall reconcile an expired intent before creating a new payable attempt. Acceptance: AC-105 (Section 22). Trace: Rules: BR-PAY-01; Tables: intents; API: API-PAY-003; UI: UI-PAY-01, UI-PAY-05 |
| FR-106 | M | Apply only verified transfers or authorized cash receipts | The system shall apply only verified transfers or authorized cash receipts. Acceptance: AC-106 (Section 22). Trace: Rules: BR-PAY-02; Tables: payments; API: API-PAY-009; UI: UI-PAY-02, UI-PAY-05 |
| FR-107 | M | Deduplicate by provider, receiver and transfer reference | The system shall deduplicate by provider, receiver and transfer reference. Acceptance: AC-107 (Section 22). Trace: Rules: BR-PAY-02; Tables: payments; API: API-PAY-008; UI: UI-PAY-02, UI-PAY-05 |
| FR-108 | M | Invoice accepted quantities plus agreed fees less available deposit | The system shall invoice accepted quantities plus agreed fees less available deposit. Acceptance: AC-108 (Section 22). Trace: Rules: BR-PAY-03; Tables: invoices; API: API-PAY-014; UI: UI-PAY-03, UI-PAY-05 |
| FR-109 | M | Preserve issued documents through linked adjustments | The system shall preserve issued documents through linked adjustments. Acceptance: AC-109 (Section 22). Trace: Rules: BR-PAY-03; Tables: invoices; API: API-PAY-015; UI: UI-PAY-03, UI-PAY-05 |
| FR-110 | M | Limit refunds to independently approved remaining balances | The system shall limit refunds to independently approved remaining balances. Acceptance: AC-110 (Section 22). Trace: Rules: BR-PAY-04; Tables: refunds; API: API-PAY-021; UI: UI-PAY-04, UI-PAY-05 |
| FR-111 | M | Reconcile uncertain payouts before retrying | The system shall reconcile uncertain payouts before retrying. Acceptance: AC-111 (Section 22). Trace: Rules: BR-PAY-04; Tables: refunds; API: API-PAY-022; UI: UI-PAY-04, UI-PAY-05 |
| FR-112 | M | Apply advances only once to accepted quantities and agreed charges | The system shall apply advances only once to accepted quantities and agreed charges. Acceptance: AC-112 (Section 22). Trace: Tables: invoices; API: API-PAY-014; UI: UI-PAY-03, UI-PAY-05 |

## Business rules

| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-PAY-01 | Intents | Generate a dynamic KHQR request for the exact approved deposit or balance. The initial H17 deposit request is USD 200, separate from final settlement. | Reconcile an expired intent before creating a new payable attempt. A late verified transfer enters review without restoring sold capacity. |
| BR-PAY-02 | Payments | Apply only verified transfers or authorized cash receipts. A screenshot cannot confirm a deposit. | Deduplicate by provider, receiver and transfer reference. Two matching notifications post one USD 200 receipt. |
| BR-PAY-03 | Invoices | Invoice accepted quantities plus agreed fees less available deposit. 1,700 kg at USD 0.50 plus USD 30 freight less USD 200 yields USD 680 due. | Preserve issued documents through linked adjustments. A completed invoice cannot be overwritten. |
| BR-PAY-04 | Refunds | Limit refunds to independently approved remaining balances. A USD 201 refund on a USD 200 deposit fails. | Reconcile uncertain payouts before retrying. Duplicate payout confirmation leaves one refund. |

## Database tables

### `intents`
_Intents for deposits and final settlement. Module: M13 Deposits and final settlement. Kind: doc. Status transitions: Appendix H._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version, doc_no and status. |
| order_id | UUID | FK→orders; IDX | N | - | Reference to orders in this network. |
| purpose | TEXT | - | N | - | Purpose. |
| provider | TEXT | - | N | - | Provider. |
| receiver_ref | TEXT | IDX | N | - | Receiver ref. |
| amount | NUMERIC(18,4) | - | N | - | Amount. In document currency. |
| currency | TEXT | - | N | - | Currency. |
| expires_at | TIMESTAMPTZ | IDX | N | - | Expires at. UTC instant. |
| external_ref | TEXT | IDX | N | - | External ref. |

### `payments`
_Payments for deposits and final settlement. Module: M13 Deposits and final settlement. Kind: ledger._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "ledger": UUID id, tenant_id, created_at, created_by, organization scope as applicable; immutable event. |
| intent_id | UUID | FK→intents; IDX | Y | - | Reference to intents in this network. |
| order_id | UUID | FK→orders; IDX | N | - | Reference to orders in this network. |
| method | TEXT | - | N | - | Method. |
| amount | NUMERIC(18,4) | - | N | - | Amount. In document currency. |
| currency | TEXT | - | N | - | Currency. |
| transfer_ref | TEXT | IDX | N | - | Transfer ref. |
| confirmed_at | TIMESTAMPTZ | IDX | N | - | Confirmed at. UTC instant. |
| actor_id | UUID | FK→users; IDX | Y | - | Reference to users in this network. |
| receiver_ref | TEXT | IDX | N | - | Receiver ref. |
| provider | TEXT | - | N | - | Provider. |

### `invoices`
_Invoices for deposits and final settlement. Module: M13 Deposits and final settlement. Kind: doc. Status transitions: Appendix H._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version, doc_no and status. |
| order_id | UUID | FK→orders; IDX | N | - | Reference to orders in this network. |
| accepted_qty | NUMERIC(18,6) | - | N | - | Accepted qty. Record source precision and unit. |
| merchandise | NUMERIC(18,4) | - | N | - | Merchandise. In document currency. |
| freight | NUMERIC(18,4) | - | N | - | Freight. In document currency. |
| tax | NUMERIC(18,4) | - | N | - | Tax. In document currency. |
| deposit | NUMERIC(18,4) | - | N | - | Deposit. In document currency. |
| due | NUMERIC(18,4) | - | N | - | Due. In document currency. |
| currency | TEXT | - | N | - | Currency. |
| adjusts_id | UUID | FK→invoices; IDX | Y | - | Reference to invoices in this network. |

### `refunds`
_Refunds for deposits and final settlement. Module: M13 Deposits and final settlement. Kind: doc. Status transitions: Appendix H._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version, doc_no and status. |
| payment_id | UUID | FK→payments; IDX | N | - | Reference to payments in this network. |
| reason | TEXT | - | N | - | Reason. |
| amount | NUMERIC(18,4) | - | N | - | Amount. In document currency. |
| approved_by | UUID | FK→users; IDX | Y | - | Reference to users in this network. |
| payout_ref | TEXT | IDX | Y | - | Payout ref. |
| requested_by | UUID | FK→users; IDX | N | - | Reference to users in this network. |

## Status transitions

| Document table | Module | Allowed transitions |
|---|---|---|
| intents | M13 Deposits and final settlement | pending → verified → applied; pending → expired; expired → review; pending → failed |
| invoices | M13 Deposits and final settlement | draft → issued → settled; issued → adjusted → settled |
| refunds | M13 Deposits and final settlement | requested → approved → submitted → paid; submitted → uncertain → paid; uncertain → failed |

## API endpoints

| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-PAY-001 | GET | /api/v1/intents | List intents (paged, filtered, sorted, scoped). | pay.intents:V | Query: page, page_size, sort, filter, q → 200 Page[IntentListItem]; 401/403/422. |
| API-PAY-002 | GET | /api/v1/intents/{id} | Get one intents with lines and links. | pay.intents:V | → 200 IntentRead; 404. |
| API-PAY-003 | POST | /api/v1/intents/{id}/reconcile | Compare source and committed events before applying a correction. | pay.intents:M | ReconcileRequest (source ID, version where applicable, parameters) → 200 IntentRead; 409 INVALID_STATE, 422. |
| API-PAY-004 | POST | /api/v1/intents/generate | Generate action on intents. | pay.intents:M | GenerateRequest (source ID, version where applicable, parameters) → 200 IntentRead / 202 job; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-PAY-005 | GET | /api/v1/intents/{id}/history | Read-only view "history" of intents. | pay.intents:V | Query parameters → 200 HistoryResponse. |
| API-PAY-006 | GET | /api/v1/payments | List payments (paged, filtered, sorted, scoped). | pay.payments:V | Query: page, page_size, sort, filter, q → 200 Page[PaymentListItem]; 401/403/422. |
| API-PAY-007 | GET | /api/v1/payments/{id} | Get one payments with lines and links. | pay.payments:V | → 200 PaymentRead; 404. |
| API-PAY-008 | POST | /api/v1/payments/{id}/verify | Verify action on payments. | pay.payments:M | VerifyRequest (source ID, version where applicable, parameters) → 200 PaymentRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-PAY-009 | POST | /api/v1/payments/record | Record action on payments. | pay.payments:M | RecordRequest (source ID, version where applicable, parameters) → 200 PaymentRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-PAY-010 | GET | /api/v1/invoices | List invoices (paged, filtered, sorted, scoped). | pay.invoices:V | Query: page, page_size, sort, filter, q → 200 Page[InvoiceListItem]; 401/403/422. |
| API-PAY-011 | POST | /api/v1/invoices | Create invoices (draft for documents). | pay.invoices:C | InvoiceCreate → 201 InvoiceRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-PAY-012 | GET | /api/v1/invoices/{id} | Get one invoices with lines and links. | pay.invoices:V | → 200 InvoiceRead; 404. |
| API-PAY-013 | PATCH | /api/v1/invoices/{id} | Update invoices (draft/editable fields only). | pay.invoices:U | InvoiceUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-PAY-014 | POST | /api/v1/invoices/{id}/issue | Issue action on invoices. | pay.invoices:M | IssueRequest (source ID, version where applicable, parameters) → 200 InvoiceRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-PAY-015 | POST | /api/v1/invoices/{id}/adjust | Adjust action on invoices. | pay.invoices:M | AdjustRequest (source ID, version where applicable, parameters) → 200 InvoiceRead; 409 INVALID_STATE, 422. |
| API-PAY-016 | GET | /api/v1/invoices/{id}/history | Read-only view "history" of invoices. | pay.invoices:V | Query parameters → 200 HistoryResponse. |
| API-PAY-017 | GET | /api/v1/refunds | List refunds (paged, filtered, sorted, scoped). | pay.refunds:V | Query: page, page_size, sort, filter, q → 200 Page[RefundListItem]; 401/403/422. |
| API-PAY-018 | POST | /api/v1/refunds | Create refunds (draft for documents). | pay.refunds:C | RefundCreate → 201 RefundRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-PAY-019 | GET | /api/v1/refunds/{id} | Get one refunds with lines and links. | pay.refunds:V | → 200 RefundRead; 404. |
| API-PAY-020 | PATCH | /api/v1/refunds/{id} | Update refunds (draft/editable fields only). | pay.refunds:U | RefundUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-PAY-021 | POST | /api/v1/refunds/{id}/approve | Check approval limit and separation of duties before recording the decision. | pay.refunds:M | ApproveRequest (source ID, version where applicable, parameters) → 200 RefundRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-PAY-022 | POST | /api/v1/refunds/{id}/reconcile | Compare source and committed events before applying a correction. | pay.refunds:M | ReconcileRequest (source ID, version where applicable, parameters) → 200 RefundRead; 409 INVALID_STATE, 422. |
| API-PAY-023 | GET | /api/v1/refunds/{id}/history | Read-only view "history" of refunds. | pay.refunds:V | Query parameters → 200 HistoryResponse. |

## UI screens

| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-PAY-01 | Deposits and final settlement > Intents | /pay/intents | Generate a dynamic KHQR request for the exact approved deposit or balance. | List and record detail. Show order id, purpose, provider, receiver ref, amount, currency. | Filter, Inspect, generate, reconcile | pay.intents: API-PAY-001–005 |
| UI-PAY-02 | Deposits and final settlement > Payments | /pay/payments | Apply only verified transfers or authorized cash receipts. | List and record detail. Show intent id, order id, method, amount, currency, transfer ref. | Filter, Inspect, record, verify | pay.payments: API-PAY-006–009 |
| UI-PAY-03 | Deposits and final settlement > Invoices | /pay/invoices | Invoice accepted quantities plus agreed fees less available deposit. | List and record detail. Show order id, accepted qty, merchandise, freight, tax, deposit. | Filter, Inspect, issue, adjust | pay.invoices: API-PAY-010–016 |
| UI-PAY-04 | Deposits and final settlement > Refunds | /pay/refunds | Limit refunds to independently approved remaining balances. | List and record detail. Show payment id, reason, amount, approved by, payout ref, requested by. | Filter, Inspect, approve, reconcile | pay.refunds: API-PAY-017–023 |
| UI-PAY-05 | Deposits and final settlement > Trade reconciliation | /pay/workspace | Trade reconciliation across linked records. | Branch, authorized staff, record reference, crop and trade context, current state and authorized actions. | Review source, confirm action and reconcile result | pay.intents: API-PAY-001–005; pay.payments: API-PAY-006–009; pay.invoices: API-PAY-010–016; pay.refunds: API-PAY-017–023 |

## Acceptance criteria

| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-104 | Generate a dynamic KHQR request for the exact approved deposit or balance | FR-104; BR-PAY-01 | The initial H17 deposit request is USD 200, separate from final settlement. |
| AC-105 | Reconcile an expired intent before creating a new payable attempt | FR-105; BR-PAY-01 | A late verified transfer enters review without restoring sold capacity. |
| AC-106 | Apply only verified transfers or authorized cash receipts | FR-106; BR-PAY-02 | A screenshot cannot confirm a deposit. |
| AC-107 | Deduplicate by provider, receiver and transfer reference | FR-107; BR-PAY-02 | Two matching notifications post one USD 200 receipt. |
| AC-108 | Invoice accepted quantities plus agreed fees less available deposit | FR-108; BR-PAY-03 | 1,700 kg at USD 0.50 plus USD 30 freight less USD 200 yields USD 680 due. |
| AC-109 | Preserve issued documents through linked adjustments | FR-109; BR-PAY-03 | A completed invoice cannot be overwritten. |
| AC-110 | Limit refunds to independently approved remaining balances | FR-110; BR-PAY-04 | A USD 201 refund on a USD 200 deposit fails. |
| AC-111 | Reconcile uncertain payouts before retrying | FR-111; BR-PAY-04 | Duplicate payout confirmation leaves one refund. |
| AC-112 | Apply advances only once to accepted quantities and agreed charges | FR-112 | USD 850 plus USD 30 less USD 200 produces USD 680 receivable. |

## Traceability

| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-104 | Generate a dynamic KHQR request for the exact approved deposit or balance | 1 | BR-PAY-01 | intents | API-PAY-004 | UI-PAY-01, UI-PAY-05 | AC-104 | AT-104 ; TS-049, TS-076 |
| FR-105 | Reconcile an expired intent before creating a new payable attempt | 1 | BR-PAY-01 | intents | API-PAY-003 | UI-PAY-01, UI-PAY-05 | AC-105 | AT-105 |
| FR-106 | Apply only verified transfers or authorized cash receipts | 1 | BR-PAY-02 | payments | API-PAY-009 | UI-PAY-02, UI-PAY-05 | AC-106 | AT-106 ; TS-050, TS-076, TS-077, TS-085 |
| FR-107 | Deduplicate by provider, receiver and transfer reference | 1 | BR-PAY-02 | payments | API-PAY-008 | UI-PAY-02, UI-PAY-05 | AC-107 | AT-107 |
| FR-108 | Invoice accepted quantities plus agreed fees less available deposit | 1 | BR-PAY-03 | invoices | API-PAY-014 | UI-PAY-03, UI-PAY-05 | AC-108 | AT-108 ; TS-051, TS-083, TS-084, TS-085, TS-086 |
| FR-109 | Preserve issued documents through linked adjustments | 1 | BR-PAY-03 | invoices | API-PAY-015 | UI-PAY-03, UI-PAY-05 | AC-109 | AT-109 |
| FR-110 | Limit refunds to independently approved remaining balances | 1 | BR-PAY-04 | refunds | API-PAY-021 | UI-PAY-04, UI-PAY-05 | AC-110 | AT-110 ; TS-052, TS-086, TS-089 |
| FR-111 | Reconcile uncertain payouts before retrying | 1 | BR-PAY-04 | refunds | API-PAY-022 | UI-PAY-04, UI-PAY-05 | AC-111 | AT-111 |
| FR-112 | Apply advances only once to accepted quantities and agreed charges | 1 | — | invoices | API-PAY-014 | UI-PAY-03, UI-PAY-05 | AC-112 | AT-112 ; TS-051, TS-083, TS-084, TS-085, TS-086 |
