# M06 Buyer demand and market prices — build brief

- **Required Capabilities:** requests, matches, price samples, price bulletins
- **Depends on:** IAM and organization scope
- **Phase:** 1
- **Type:** Core
- **FRs:** 8

## Functional requirements

| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-044 | M | Allow a buyer to publish demand by quantity, grade and required date | The system shall allow a buyer to publish demand by quantity, grade and required date. Acceptance: AC-044 (Section 22). Trace: Rules: BR-SRC-01; Tables: requests; API: API-SRC-005; UI: UI-SRC-01 |
| FR-045 | M | Close filled requests to new proposals | The system shall close filled requests to new proposals. Acceptance: AC-045 (Section 22). Trace: Rules: BR-SRC-01; Tables: requests; API: API-SRC-006; UI: UI-SRC-01 |
| FR-046 | M | Explain each listing match by product, coverage and timing | The system shall explain each listing match by product, coverage and timing. Acceptance: AC-046 (Section 22). Trace: Rules: BR-SRC-02; Tables: matches; API: API-SRC-011; UI: UI-SRC-02 |
| FR-047 | M | Suppress dismissed recommendations without blocking direct search | The system shall suppress dismissed recommendations without blocking direct search. Acceptance: AC-047 (Section 22). Trace: Rules: BR-SRC-02; Tables: matches; API: API-SRC-010; UI: UI-SRC-02 |
| FR-048 | M | Record dated market observations with source and comparable unit | The system shall record dated market observations with source and comparable unit. Acceptance: AC-048 (Section 22). Trace: Tables: price_samples; API: API-SRC-017; UI: UI-SRC-03 |
| FR-049 | M | Require moderator review before including contributed prices | The system shall require moderator review before including contributed prices. Acceptance: AC-049 (Section 22). Trace: Tables: price_samples; API: API-SRC-018; UI: UI-SRC-03 |
| FR-050 | M | Calculate the median only over approved comparable observations | The system shall calculate the median only over approved comparable observations. Acceptance: AC-050 (Section 22). Trace: Rules: BR-SRC-04; Tables: price_bulletins; API: API-SRC-023; UI: UI-SRC-04, UI-MKT-05 |
| FR-051 | M | Show insufficient evidence or stale status explicitly | The system shall show insufficient evidence or stale status explicitly. Acceptance: AC-051 (Section 22). Trace: Rules: BR-SRC-04; Tables: price_bulletins; API: API-SRC-022; UI: UI-SRC-04, UI-MKT-05 |

## Business rules

| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-SRC-01 | Requests | Allow a buyer to publish demand by quantity, grade and required date. A wholesaler can request 2,000 kg for 15 January. | Close filled requests to new proposals. A closed request rejects a further response. |
| BR-SRC-02 | Matches | Explain each listing match by product, coverage and timing. A listing covering only half the requested quantity is marked partial. | Suppress dismissed recommendations without blocking direct search. A dismissed farm remains accessible by explicit lookup. |
| BR-SRC-04 | Price bulletins | Calculate the median only over approved comparable observations. USD 0.45, 0.50 and 0.60 per kg produce USD 0.50 per kg. | Show insufficient evidence or stale status explicitly. Two observations below the proposed minimum of three show no benchmark. |

## Database tables

### `requests`
_Requests for buyer demand and market prices. Module: M06 Buyer demand and market prices. Kind: doc. Status transitions: Appendix H._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version, doc_no and status. |
| buyer_id | UUID | FK→organizations; IDX | N | - | Reference to organizations in this network. |
| crop_id | UUID | FK→crops; IDX | N | - | Reference to crops in this network. |
| grade | TEXT | - | N | - | Grade. |
| quantity | NUMERIC(18,6) | - | N | - | Quantity. Record source precision and unit. |
| required_on | DATE | - | N | - | Required on. |
| location | TEXT | - | N | - | Location. |
| budget | NUMERIC(18,4) | - | Y | - | Budget. In document currency. |
| currency | TEXT | - | N | - | Currency. |

### `matches`
_Matches for buyer demand and market prices. Module: M06 Buyer demand and market prices. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| request_id | UUID | FK→requests; IDX | N | - | Reference to requests in this network. |
| listing_id | UUID | FK→listings; IDX | N | - | Reference to listings in this network. |
| reasons | JSONB | - | N | - | Reasons. |
| score | NUMERIC(18,8) | - | N | - | Score. Store exact rate at event time. |
| matched_at | TIMESTAMPTZ | IDX | N | - | Matched at. UTC instant. |

### `price_samples`
_Price samples for buyer demand and market prices. Module: M06 Buyer demand and market prices. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| crop_id | UUID | FK→crops; IDX | N | - | Reference to crops in this network. |
| area | TEXT | - | N | - | Area. |
| market | TEXT | - | N | - | Market. |
| grade | TEXT | - | N | - | Grade. |
| unit | TEXT | - | N | - | Unit. |
| currency | TEXT | - | N | - | Currency. |
| amount | NUMERIC(18,4) | - | N | - | Amount. In document currency. |
| observed_on | DATE | - | N | - | Observed on. |
| source | TEXT | - | N | - | Source. |
| review_state | TEXT | - | N | - | Review state. |
| verified_by | UUID | FK→users; IDX | Y | - | Reference to users in this network. |

### `price_bulletins`
_Price bulletins for buyer demand and market prices. Module: M06 Buyer demand and market prices. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| crop_id | UUID | FK→crops; IDX | N | - | Reference to crops in this network. |
| area | TEXT | - | N | - | Area. |
| grade | TEXT | - | N | - | Grade. |
| currency | TEXT | - | N | - | Currency. |
| unit | TEXT | - | N | - | Unit. |
| period_on | DATE | - | N | - | Period on. |
| median | NUMERIC(18,4) | - | Y | - | Median. In document currency. |
| sample_count | INTEGER | - | N | - | Sample count. |
| published_at | TIMESTAMPTZ | IDX | N | - | Published at. UTC instant. |

## Status transitions

| Document table | Module | Allowed transitions |
|---|---|---|
| requests | M06 Buyer demand and market prices | draft → published → closed |

## API endpoints

| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-SRC-001 | GET | /api/v1/requests | List requests (paged, filtered, sorted, scoped). | src.requests:V | Query: page, page_size, sort, filter, q → 200 Page[RequestListItem]; 401/403/422. |
| API-SRC-002 | POST | /api/v1/requests | Create requests (draft for documents). | src.requests:C | RequestCreate → 201 RequestRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-SRC-003 | GET | /api/v1/requests/{id} | Get one requests with lines and links. | src.requests:V | → 200 RequestRead; 404. |
| API-SRC-004 | PATCH | /api/v1/requests/{id} | Update requests (draft/editable fields only). | src.requests:U | RequestUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-SRC-005 | POST | /api/v1/requests/{id}/publish | Publish action on requests. | src.requests:M | PublishRequest (source ID, version where applicable, parameters) → 200 RequestRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-SRC-006 | POST | /api/v1/requests/{id}/close | Close action on requests. | src.requests:M | CloseRequest (source ID, version where applicable, parameters) → 200 RequestRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-SRC-007 | GET | /api/v1/requests/{id}/history | Read-only view "history" of requests. | src.requests:V | Query parameters → 200 HistoryResponse. |
| API-SRC-008 | GET | /api/v1/matches | List matches (paged, filtered, sorted, scoped). | src.matches:V | Query: page, page_size, sort, filter, q → 200 Page[MatcheListItem]; 401/403/422. |
| API-SRC-009 | GET | /api/v1/matches/{id} | Get one matches with lines and links. | src.matches:V | → 200 MatcheRead; 404. |
| API-SRC-010 | POST | /api/v1/matches/{id}/dismiss | Dismiss action on matches. | src.matches:M | DismissRequest (source ID, version where applicable, parameters) → 200 MatcheRead; 409 INVALID_STATE, 422. |
| API-SRC-011 | POST | /api/v1/matches/generate | Generate action on matches. | src.matches:M | GenerateRequest (source ID, version where applicable, parameters) → 200 MatcheRead / 202 job; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-SRC-012 | GET | /api/v1/matches/{id}/history | Read-only view "history" of matches. | src.matches:V | Query parameters → 200 HistoryResponse. |
| API-SRC-013 | GET | /api/v1/price-samples | List price samples (paged, filtered, sorted, scoped). | src.price_samples:V | Query: page, page_size, sort, filter, q → 200 Page[PriceSampleListItem]; 401/403/422. |
| API-SRC-014 | POST | /api/v1/price-samples | Create price samples (draft for documents). | src.price_samples:C | PriceSampleCreate → 201 PriceSampleRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-SRC-015 | GET | /api/v1/price-samples/{id} | Get one price samples with lines and links. | src.price_samples:V | → 200 PriceSampleRead; 404. |
| API-SRC-016 | PATCH | /api/v1/price-samples/{id} | Update price samples (draft/editable fields only). | src.price_samples:U | PriceSampleUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-SRC-017 | POST | /api/v1/price-samples/{id}/submit | Submit action on price samples. | src.price_samples:M | SubmitRequest (source ID, version where applicable, parameters) → 200 PriceSampleRead; 409 INVALID_STATE / STALE_VERSION, 422. Idempotency-Key. |
| API-SRC-018 | POST | /api/v1/price-samples/{id}/approve | Check approval limit and separation of duties before recording the decision. | src.price_samples:M | ApproveRequest (source ID, version where applicable, parameters) → 200 PriceSampleRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-SRC-019 | GET | /api/v1/price-samples/{id}/history | Read-only view "history" of price samples. | src.price_samples:V | Query parameters → 200 HistoryResponse. |
| API-SRC-020 | GET | /api/v1/price-bulletins | List price bulletins (paged, filtered, sorted, scoped). | src.price_bulletins:V | Query: page, page_size, sort, filter, q → 200 Page[PriceBulletinListItem]; 401/403/422. |
| API-SRC-021 | GET | /api/v1/price-bulletins/{id} | Get one price bulletins with lines and links. | src.price_bulletins:V | → 200 PriceBulletinRead; 404. |
| API-SRC-022 | POST | /api/v1/price-bulletins/{id}/publish | Publish action on price bulletins. | src.price_bulletins:M | PublishRequest (source ID, version where applicable, parameters) → 200 PriceBulletinRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-SRC-023 | POST | /api/v1/price-bulletins/generate | Generate action on price bulletins. | src.price_bulletins:M | GenerateRequest (source ID, version where applicable, parameters) → 200 PriceBulletinRead / 202 job; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-SRC-024 | GET | /api/v1/price-bulletins/{id}/history | Read-only view "history" of price bulletins. | src.price_bulletins:V | Query parameters → 200 HistoryResponse. |

## UI screens

| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-SRC-01 | Buyer demand and market prices > Requests | /src/requests | Allow a buyer to publish demand by quantity, grade and required date. | List and record detail. Show buyer id, crop id, grade, quantity, required on, location. | Filter, Inspect, publish, close | src.requests: API-SRC-001–007 |
| UI-SRC-02 | Buyer demand and market prices > Matches | /src/matches | Explain each listing match by product, coverage and timing. | List and record detail. Show request id, listing id, reasons, score, matched at. | Filter, Inspect, generate, dismiss | src.matches: API-SRC-008–012 |
| UI-SRC-03 | Buyer demand and market prices > Price samples | /src/price-samples | Record dated market observations with source and comparable unit. | List and record detail. Show crop id, area, market, grade, unit, currency. | Filter, Inspect, submit, approve | src.price_samples: API-SRC-013–019 |
| UI-SRC-04 | Buyer demand and market prices > Price bulletins | /src/price-bulletins | Calculate the median only over approved comparable observations. | List and record detail. Show crop id, area, grade, currency, unit, period on. | Filter, Inspect, generate, publish | src.price_bulletins: API-SRC-020–024 |

## Acceptance criteria

| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-044 | Allow a buyer to publish demand by quantity, grade and required date | FR-044; BR-SRC-01 | A wholesaler can request 2,000 kg for 15 January. |
| AC-045 | Close filled requests to new proposals | FR-045; BR-SRC-01 | A closed request rejects a further response. |
| AC-046 | Explain each listing match by product, coverage and timing | FR-046; BR-SRC-02 | A listing covering only half the requested quantity is marked partial. |
| AC-047 | Suppress dismissed recommendations without blocking direct search | FR-047; BR-SRC-02 | A dismissed farm remains accessible by explicit lookup. |
| AC-048 | Record dated market observations with source and comparable unit | FR-048 | A quote per crate without verified conversion is excluded from per-kg figures. |
| AC-049 | Require moderator review before including contributed prices | FR-049 | An unreviewed value cannot enter the published benchmark. |
| AC-050 | Calculate the median only over approved comparable observations | FR-050; BR-SRC-04 | USD 0.45, 0.50 and 0.60 per kg produce USD 0.50 per kg. |
| AC-051 | Show insufficient evidence or stale status explicitly | FR-051; BR-SRC-04 | Two observations below the proposed minimum of three show no benchmark. |

## Traceability

| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-044 | Allow a buyer to publish demand by quantity, grade and required date | 1 | BR-SRC-01 | requests | API-SRC-005 | UI-SRC-01 | AC-044 | AT-044 ; TS-021 |
| FR-045 | Close filled requests to new proposals | 1 | BR-SRC-01 | requests | API-SRC-006 | UI-SRC-01 | AC-045 | AT-045 |
| FR-046 | Explain each listing match by product, coverage and timing | 1 | BR-SRC-02 | matches | API-SRC-011 | UI-SRC-02 | AC-046 | AT-046 ; TS-022 |
| FR-047 | Suppress dismissed recommendations without blocking direct search | 1 | BR-SRC-02 | matches | API-SRC-010 | UI-SRC-02 | AC-047 | AT-047 |
| FR-048 | Record dated market observations with source and comparable unit | 1 | — | price_samples | API-SRC-017 | UI-SRC-03 | AC-048 | AT-048 ; TS-023, TS-071 |
| FR-049 | Require moderator review before including contributed prices | 1 | — | price_samples | API-SRC-018 | UI-SRC-03 | AC-049 | AT-049 |
| FR-050 | Calculate the median only over approved comparable observations | 1 | BR-SRC-04 | price_bulletins | API-SRC-023 | UI-SRC-04, UI-MKT-05 | AC-050 | AT-050 ; TS-024, TS-071 |
| FR-051 | Show insufficient evidence or stale status explicitly | 1 | BR-SRC-04 | price_bulletins | API-SRC-022 | UI-SRC-04, UI-MKT-05 | AC-051 | AT-051 |
