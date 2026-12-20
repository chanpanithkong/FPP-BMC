# M07 Offers and competitive bidding — build brief

- **Required Capabilities:** offers, counters, auctions, bids
- **Depends on:** IAM and organization scope
- **Phase:** 1
- **Type:** Core
- **FRs:** 9

## Functional requirements

| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-052 | M | Validate proposed price, minimum quantity and expiry | The system shall validate proposed price, minimum quantity and expiry. Acceptance: AC-052 (Section 22). Trace: Rules: BR-NEG-01; Tables: offers; API: API-NEG-005; UI: UI-NEG-01 |
| FR-053 | M | Recheck available capacity when a seller accepts | The system shall recheck available capacity when a seller accepts. Acceptance: AC-053 (Section 22). Trace: Rules: BR-NEG-01; Tables: offers; API: API-NEG-006; UI: UI-NEG-01 |
| FR-054 | M | Preserve each counteroffer as a new immutable revision | The system shall preserve each counteroffer as a new immutable revision. Acceptance: AC-054 (Section 22). Trace: Rules: BR-NEG-02; Tables: counters; API: API-NEG-013; UI: UI-NEG-02 |
| FR-055 | M | Accept only the latest unexpired revision | The system shall accept only the latest unexpired revision. Acceptance: AC-055 (Section 22). Trace: Rules: BR-NEG-02; Tables: counters; API: API-NEG-014; UI: UI-NEG-02 |
| FR-056 | M | Declare a fixed auction closing instant and ranking policy before opening | The system shall declare a fixed auction closing instant and ranking policy before opening. Acceptance: AC-056 (Section 22). Trace: Tables: auctions; API: API-NEG-019; UI: UI-NEG-03 |
| FR-057 | M | Rank eligible bids by price then recorded time and stable ID | The system shall rank eligible bids by price then recorded time and stable ID. Acceptance: AC-057 (Section 22). Trace: Tables: auctions; API: API-NEG-018; UI: UI-NEG-03 |
| FR-058 | M | Keep competing bidder identities and private offers confidential | The system shall keep competing bidder identities and private offers confidential. Acceptance: AC-058 (Section 22). Trace: Rules: BR-NEG-04; Tables: bids; API: API-NEG-025; UI: UI-NEG-04 |
| FR-059 | M | Require an atomic capacity hold before declaring the winning allocation | The system shall require an atomic capacity hold before declaring the winning allocation. Acceptance: AC-059 (Section 22). Trace: Rules: BR-NEG-04; Tables: bids; API: API-NEG-026; UI: UI-NEG-04 |
| FR-060 | M | Mark a closed auction unfilled when no bid meets its reserve | The system shall mark a closed auction unfilled when no bid meets its reserve. Acceptance: AC-060 (Section 22). Trace: Tables: bids; API: API-NEG-026; UI: UI-NEG-04 |

## Business rules

| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-NEG-01 | Offers | Validate proposed price, minimum quantity and expiry. A 400 kg offer fails a 500 kg minimum. | Recheck available capacity when a seller accepts. An otherwise valid offer cannot acquire already committed quantity. |
| BR-NEG-02 | Counters | Preserve each counteroffer as a new immutable revision. A USD 0.48 counter keeps the initial USD 0.45 offer visible to both parties. | Accept only the latest unexpired revision. Acceptance of a superseded price returns a conflict. |
| BR-NEG-04 | Bids | Keep competing bidder identities and private offers confidential. A bidder cannot view another company's confidential bid. | Require an atomic capacity hold before declaring the winning allocation. Replaying an award produces one hold and one winner. |

## Database tables

### `offers`
_Offers for offers and competitive bidding. Module: M07 Offers and competitive bidding. Kind: doc. Status transitions: Appendix H._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version, doc_no and status. |
| listing_id | UUID | FK→listings; IDX | N | - | Reference to listings in this network. |
| buyer_id | UUID | FK→organizations; IDX | N | - | Reference to organizations in this network. |
| request_id | UUID | FK→requests; IDX | Y | - | Reference to requests in this network. |
| quantity | NUMERIC(18,6) | - | N | - | Quantity. Record source precision and unit. |
| price | NUMERIC(18,4) | - | N | - | Price. In document currency. |
| currency | TEXT | - | N | - | Currency. |
| expires_at | TIMESTAMPTZ | IDX | N | - | Expires at. UTC instant. |

### `counters`
_Counters for offers and competitive bidding. Module: M07 Offers and competitive bidding. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| offer_id | UUID | FK→offers; IDX | N | - | Reference to offers in this network. |
| revision | INTEGER | - | N | - | Revision. |
| proposer_id | UUID | FK→organizations; IDX | N | - | Reference to organizations in this network. |
| quantity | NUMERIC(18,6) | - | N | - | Quantity. Record source precision and unit. |
| price | NUMERIC(18,4) | - | N | - | Price. In document currency. |
| due_on | DATE | - | N | - | Due on. |
| expires_at | TIMESTAMPTZ | IDX | N | - | Expires at. UTC instant. |

### `auctions`
_Auctions for offers and competitive bidding. Module: M07 Offers and competitive bidding. Kind: doc. Status transitions: Appendix H._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version, doc_no and status. |
| listing_id | UUID | FK→listings; IDX | N | - | Reference to listings in this network. |
| opens_at | TIMESTAMPTZ | IDX | N | - | Opens at. UTC instant. |
| closes_at | TIMESTAMPTZ | IDX | N | - | Closes at. UTC instant. |
| minimum_rate | NUMERIC(18,4) | - | N | - | Minimum rate. In document currency. |
| increment | NUMERIC(18,4) | - | N | - | Increment. In document currency. |
| tie_rule | TEXT | - | N | - | Tie rule. |

### `bids`
_Bids for offers and competitive bidding. Module: M07 Offers and competitive bidding. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| auction_id | UUID | FK→auctions; IDX | N | - | Reference to auctions in this network. |
| buyer_id | UUID | FK→organizations; IDX | N | - | Reference to organizations in this network. |
| amount | NUMERIC(18,4) | - | N | - | Amount. In document currency. |
| quantity | NUMERIC(18,6) | - | N | - | Quantity. Record source precision and unit. |
| submitted_at | TIMESTAMPTZ | IDX | N | - | Submitted at. UTC instant. |
| sequence | INTEGER | - | N | - | Sequence. |

## Status transitions

| Document table | Module | Allowed transitions |
|---|---|---|
| offers | M07 Offers and competitive bidding | draft → submitted → accepted; submitted → declined; submitted → expired |
| auctions | M07 Offers and competitive bidding | open → closed → awarded; closed → unfilled |

## API endpoints

| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-NEG-001 | GET | /api/v1/offers | List offers (paged, filtered, sorted, scoped). | neg.offers:V | Query: page, page_size, sort, filter, q → 200 Page[OfferListItem]; 401/403/422. |
| API-NEG-002 | POST | /api/v1/offers | Create offers (draft for documents). | neg.offers:C | OfferCreate → 201 OfferRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-NEG-003 | GET | /api/v1/offers/{id} | Get one offers with lines and links. | neg.offers:V | → 200 OfferRead; 404. |
| API-NEG-004 | PATCH | /api/v1/offers/{id} | Update offers (draft/editable fields only). | neg.offers:U | OfferUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-NEG-005 | POST | /api/v1/offers/{id}/submit | Submit action on offers. | neg.offers:M | SubmitRequest (source ID, version where applicable, parameters) → 200 OfferRead; 409 INVALID_STATE / STALE_VERSION, 422. Idempotency-Key. |
| API-NEG-006 | POST | /api/v1/offers/{id}/accept | Accept action on offers. | neg.offers:M | AcceptRequest (source ID, version where applicable, parameters) → 200 OfferRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-NEG-007 | POST | /api/v1/offers/{id}/decline | Decline action on offers. | neg.offers:M | DeclineRequest (source ID, version where applicable, parameters) → 200 OfferRead; 409 INVALID_STATE, 422. |
| API-NEG-008 | GET | /api/v1/offers/{id}/history | Read-only view "history" of offers. | neg.offers:V | Query parameters → 200 HistoryResponse. |
| API-NEG-009 | GET | /api/v1/counters | List counters (paged, filtered, sorted, scoped). | neg.counters:V | Query: page, page_size, sort, filter, q → 200 Page[CounterListItem]; 401/403/422. |
| API-NEG-010 | POST | /api/v1/counters | Create counters (draft for documents). | neg.counters:C | CounterCreate → 201 CounterRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-NEG-011 | GET | /api/v1/counters/{id} | Get one counters with lines and links. | neg.counters:V | → 200 CounterRead; 404. |
| API-NEG-012 | PATCH | /api/v1/counters/{id} | Update counters (draft/editable fields only). | neg.counters:U | CounterUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-NEG-013 | POST | /api/v1/counters/{id}/submit | Submit action on counters. | neg.counters:M | SubmitRequest (source ID, version where applicable, parameters) → 200 CounterRead; 409 INVALID_STATE / STALE_VERSION, 422. Idempotency-Key. |
| API-NEG-014 | POST | /api/v1/counters/{id}/accept | Accept action on counters. | neg.counters:M | AcceptRequest (source ID, version where applicable, parameters) → 200 CounterRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-NEG-015 | GET | /api/v1/counters/{id}/history | Read-only view "history" of counters. | neg.counters:V | Query parameters → 200 HistoryResponse. |
| API-NEG-016 | GET | /api/v1/auctions | List auctions (paged, filtered, sorted, scoped). | neg.auctions:V | Query: page, page_size, sort, filter, q → 200 Page[AuctionListItem]; 401/403/422. |
| API-NEG-017 | GET | /api/v1/auctions/{id} | Get one auctions with lines and links. | neg.auctions:V | → 200 AuctionRead; 404. |
| API-NEG-018 | POST | /api/v1/auctions/{id}/close | Close action on auctions. | neg.auctions:M | CloseRequest (source ID, version where applicable, parameters) → 200 AuctionRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-NEG-019 | POST | /api/v1/auctions/open | Open action on auctions. | neg.auctions:M | OpenRequest (source ID, version where applicable, parameters) → 200 AuctionRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-NEG-020 | GET | /api/v1/auctions/{id}/history | Read-only view "history" of auctions. | neg.auctions:V | Query parameters → 200 HistoryResponse. |
| API-NEG-021 | GET | /api/v1/bids | List bids (paged, filtered, sorted, scoped). | neg.bids:V | Query: page, page_size, sort, filter, q → 200 Page[BidListItem]; 401/403/422. |
| API-NEG-022 | POST | /api/v1/bids | Create bids (draft for documents). | neg.bids:C | BidCreate → 201 BidRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-NEG-023 | GET | /api/v1/bids/{id} | Get one bids with lines and links. | neg.bids:V | → 200 BidRead; 404. |
| API-NEG-024 | PATCH | /api/v1/bids/{id} | Update bids (draft/editable fields only). | neg.bids:U | BidUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-NEG-025 | POST | /api/v1/bids/{id}/submit | Submit action on bids. | neg.bids:M | SubmitRequest (source ID, version where applicable, parameters) → 200 BidRead; 409 INVALID_STATE / STALE_VERSION, 422. Idempotency-Key. |
| API-NEG-026 | POST | /api/v1/bids/{id}/award | Award action on bids. | neg.bids:M | AwardRequest (source ID, version where applicable, parameters) → 200 BidRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-NEG-027 | GET | /api/v1/bids/{id}/history | Read-only view "history" of bids. | neg.bids:V | Query parameters → 200 HistoryResponse. |

## UI screens

| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-NEG-01 | Offers and competitive bidding > Offers | /neg/offers | Validate proposed price, minimum quantity and expiry. | List and record detail. Show listing id, buyer id, request id, quantity, price, currency. | Filter, Inspect, submit, accept, decline | neg.offers: API-NEG-001–008 |
| UI-NEG-02 | Offers and competitive bidding > Counters | /neg/counters | Preserve each counteroffer as a new immutable revision. | List and record detail. Show offer id, revision, proposer id, quantity, price, due on. | Filter, Inspect, submit, accept | neg.counters: API-NEG-009–015 |
| UI-NEG-03 | Offers and competitive bidding > Auctions | /neg/auctions | Declare a fixed auction closing instant and ranking policy before opening. | List and record detail. Show listing id, opens at, closes at, minimum rate, increment, tie rule. | Filter, Inspect, open, close | neg.auctions: API-NEG-016–020 |
| UI-NEG-04 | Offers and competitive bidding > Bids | /neg/bids | Keep competing bidder identities and private offers confidential. | List and record detail. Show auction id, buyer id, amount, quantity, submitted at, sequence. | Filter, Inspect, submit, award | neg.bids: API-NEG-021–027 |

## Acceptance criteria

| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-052 | Validate proposed price, minimum quantity and expiry | FR-052; BR-NEG-01 | A 400 kg offer fails a 500 kg minimum. |
| AC-053 | Recheck available capacity when a seller accepts | FR-053; BR-NEG-01 | An otherwise valid offer cannot acquire already committed quantity. |
| AC-054 | Preserve each counteroffer as a new immutable revision | FR-054; BR-NEG-02 | A USD 0.48 counter keeps the initial USD 0.45 offer visible to both parties. |
| AC-055 | Accept only the latest unexpired revision | FR-055; BR-NEG-02 | Acceptance of a superseded price returns a conflict. |
| AC-056 | Declare a fixed auction closing instant and ranking policy before opening | FR-056 | Bids submitted exactly at the closing instant are refused. |
| AC-057 | Rank eligible bids by price then recorded time and stable ID | FR-057 | Two equal bids select the earlier valid bid. |
| AC-058 | Keep competing bidder identities and private offers confidential | FR-058; BR-NEG-04 | A bidder cannot view another company's confidential bid. |
| AC-059 | Require an atomic capacity hold before declaring the winning allocation | FR-059; BR-NEG-04 | Replaying an award produces one hold and one winner. |
| AC-060 | Mark a closed auction unfilled when no bid meets its reserve | FR-060 | A highest bid of USD 0.45 against USD 0.50 creates no hold. |

## Traceability

| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-052 | Validate proposed price, minimum quantity and expiry | 1 | BR-NEG-01 | offers | API-NEG-005 | UI-NEG-01 | AC-052 | AT-052 ; TS-025, TS-067, TS-073 |
| FR-053 | Recheck available capacity when a seller accepts | 1 | BR-NEG-01 | offers | API-NEG-006 | UI-NEG-01 | AC-053 | AT-053 |
| FR-054 | Preserve each counteroffer as a new immutable revision | 1 | BR-NEG-02 | counters | API-NEG-013 | UI-NEG-02 | AC-054 | AT-054 ; TS-026, TS-073 |
| FR-055 | Accept only the latest unexpired revision | 1 | BR-NEG-02 | counters | API-NEG-014 | UI-NEG-02 | AC-055 | AT-055 |
| FR-056 | Declare a fixed auction closing instant and ranking policy before opening | 1 | — | auctions | API-NEG-019 | UI-NEG-03 | AC-056 | AT-056 ; TS-027, TS-072 |
| FR-057 | Rank eligible bids by price then recorded time and stable ID | 1 | — | auctions | API-NEG-018 | UI-NEG-03 | AC-057 | AT-057 |
| FR-058 | Keep competing bidder identities and private offers confidential | 1 | BR-NEG-04 | bids | API-NEG-025 | UI-NEG-04 | AC-058 | AT-058 ; TS-028, TS-072 |
| FR-059 | Require an atomic capacity hold before declaring the winning allocation | 1 | BR-NEG-04 | bids | API-NEG-026 | UI-NEG-04 | AC-059 | AT-059 |
| FR-060 | Mark a closed auction unfilled when no bid meets its reserve | 1 | — | bids | API-NEG-026 | UI-NEG-04 | AC-060 | AT-060 |
