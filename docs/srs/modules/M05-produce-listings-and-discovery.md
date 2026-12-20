# M05 Produce listings and discovery — build brief

- **Required Capabilities:** listings, listing media, searches, watchlists
- **Depends on:** IAM and organization scope
- **Phase:** 1
- **Type:** Core
- **FRs:** 9

## Functional requirements

| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-035 | M | Publish quantity, minimum, grade, asking price and harvest window | The system shall publish quantity, minimum, grade, asking price and harvest window. Acceptance: AC-035 (Section 22). Trace: Rules: BR-MKT-01; Tables: listings; API: API-MKT-005; UI: UI-MKT-01, UI-MKT-05 |
| FR-036 | M | Pause new orders without deleting confirmed commitments | The system shall pause new orders without deleting confirmed commitments. Acceptance: AC-036 (Section 22). Trace: Rules: BR-MKT-01; Tables: listings; API: API-MKT-006; UI: UI-MKT-01, UI-MKT-05 |
| FR-037 | M | Label each approved image with its observation date | The system shall label each approved image with its observation date. Acceptance: AC-037 (Section 22). Trace: Rules: BR-MKT-02; Tables: listing_media; API: API-MKT-011; UI: UI-MKT-02 |
| FR-038 | M | Remove rejected media from public delivery | The system shall remove rejected media from public delivery. Acceptance: AC-038 (Section 22). Trace: Rules: BR-MKT-02; Tables: listing_media; API: API-MKT-010; UI: UI-MKT-02 |
| FR-039 | M | Filter by crop, province, quantity, harvest dates, price, grade and fulfillment mode | The system shall filter by crop, province, quantity, harvest dates, price, grade and fulfillment mode. Acceptance: AC-039 (Section 22). Trace: Tables: searches; API: API-MKT-016; UI: UI-MKT-03, UI-MKT-05 |
| FR-040 | M | Separate growing, harvest-ready and physically available supply | The system shall separate growing, harvest-ready and physically available supply. Acceptance: AC-040 (Section 22). Trace: Tables: searches; API: API-MKT-015; UI: UI-MKT-03, UI-MKT-05 |
| FR-041 | M | Save buyer criteria for harvest and price alerts | The system shall save buyer criteria for harvest and price alerts. Acceptance: AC-041 (Section 22). Trace: Tables: watchlists; API: API-MKT-022; UI: UI-MKT-04, UI-MKT-05 |
| FR-042 | M | Disable queued optional alerts when the buyer unsubscribes | The system shall disable queued optional alerts when the buyer unsubscribes. Acceptance: AC-042 (Section 22). Trace: Tables: watchlists; API: API-MKT-023; UI: UI-MKT-04, UI-MKT-05 |
| FR-043 | M | Hide exhausted supply from available results while preserving existing order access | The system shall hide exhausted supply from available results while preserving existing order access. Acceptance: AC-043 (Section 22). Trace: Tables: listings; API: API-MKT-005; UI: UI-MKT-01, UI-MKT-05 |

## Business rules

| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-MKT-01 | Listings | Publish quantity, minimum, grade, asking price and harvest window. A buyer sees USD 0.50 per kg, minimum 500 kg and expected 15 January for L17. | Pause new orders without deleting confirmed commitments. A paused listing cannot accept new holds. |
| BR-MKT-02 | Listing media | Label each approved image with its observation date. A December field photograph is not labeled as January harvested stock. | Remove rejected media from public delivery. A revoked asset cannot be fetched through an old public reference. |

## Database tables

### `listings`
_Listings for produce listings and discovery. Module: M05 Produce listings and discovery. Kind: doc. Status transitions: Appendix H._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version, doc_no and status. |
| pool_id | UUID | FK→supply_pools; IDX | N | - | Reference to supply pools in this network. |
| seller_id | UUID | FK→organizations; IDX | N | - | Reference to organizations in this network. |
| mandate_id | UUID | FK→mandates; IDX | Y | - | Reference to mandates in this network. |
| headline | TEXT | - | N | - | Headline. |
| mode | TEXT | - | N | - | Mode. |
| minimum | NUMERIC(18,6) | - | N | - | Minimum. Record source precision and unit. |
| step | NUMERIC(18,6) | - | N | - | Step. Record source precision and unit. |
| rate | NUMERIC(18,4) | - | N | - | Rate. In document currency. |
| currency | TEXT | - | N | - | Currency. |
| expires_at | TIMESTAMPTZ | IDX | N | - | Expires at. UTC instant. |
| grade | TEXT | - | N | - | Grade. |
| terms | JSONB | - | N | - | Terms. |

### `listing_media`
_Listing media for produce listings and discovery. Module: M05 Produce listings and discovery. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| listing_id | UUID | FK→listings; IDX | N | - | Reference to listings in this network. |
| object_ref | TEXT | IDX | N | - | Object ref. |
| checksum | TEXT | - | N | - | Checksum. |
| caption | TEXT | - | N | - | Caption. |
| taken_on | DATE | - | N | - | Taken on. |
| visibility | TEXT | - | N | - | Visibility. |

### `searches`
_Searches for produce listings and discovery. Module: M05 Produce listings and discovery. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| buyer_id | UUID | FK→organizations; IDX | Y | - | Reference to organizations in this network. |
| filters | JSONB | - | N | - | Filters. |
| sort_order | TEXT | - | N | - | Sort order. |
| result_count | INTEGER | - | N | - | Result count. |
| searched_at | TIMESTAMPTZ | IDX | N | - | Searched at. UTC instant. |

### `watchlists`
_Watchlists for produce listings and discovery. Module: M05 Produce listings and discovery. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| user_id | UUID | FK→users; IDX | N | - | Reference to users in this network. |
| crop_id | UUID | FK→crops; IDX | N | - | Reference to crops in this network. |
| area | JSONB | - | N | - | Area. |
| earliest | DATE | - | N | - | Earliest. |
| latest | DATE | - | N | - | Latest. |
| min_qty | NUMERIC(18,6) | - | N | - | Min qty. Record source precision and unit. |
| max_price | NUMERIC(18,4) | - | Y | - | Max price. In document currency. |
| currency | TEXT | - | N | - | Currency. |

## Status transitions

| Document table | Module | Allowed transitions |
|---|---|---|
| listings | M05 Produce listings and discovery | draft → published → paused → published; published → closed; published → expired |

## API endpoints

| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-MKT-001 | GET | /api/v1/listings | List listings (paged, filtered, sorted, scoped). | mkt.listings:V | Query: page, page_size, sort, filter, q → 200 Page[ListingListItem]; 401/403/422. |
| API-MKT-002 | POST | /api/v1/listings | Create listings (draft for documents). | mkt.listings:C | ListingCreate → 201 ListingRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-MKT-003 | GET | /api/v1/listings/{id} | Get one listings with lines and links. | mkt.listings:V | → 200 ListingRead; 404. |
| API-MKT-004 | PATCH | /api/v1/listings/{id} | Update listings (draft/editable fields only). | mkt.listings:U | ListingUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-MKT-005 | POST | /api/v1/listings/{id}/publish | Publish action on listings. | mkt.listings:M | PublishRequest (source ID, version where applicable, parameters) → 200 ListingRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-MKT-006 | POST | /api/v1/listings/{id}/pause | Pause action on listings. | mkt.listings:M | PauseRequest (source ID, version where applicable, parameters) → 200 ListingRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-MKT-007 | GET | /api/v1/listings/{id}/history | Read-only view "history" of listings. | mkt.listings:V | Query parameters → 200 HistoryResponse. |
| API-MKT-008 | GET | /api/v1/listing-media | List listing media (paged, filtered, sorted, scoped). | mkt.listing_media:V | Query: page, page_size, sort, filter, q → 200 Page[ListingMediaListItem]; 401/403/422. |
| API-MKT-009 | GET | /api/v1/listing-media/{id} | Get one listing media with lines and links. | mkt.listing_media:V | → 200 ListingMediaRead; 404. |
| API-MKT-010 | POST | /api/v1/listing-media/{id}/remove | Remove action on listing media. | mkt.listing_media:M | RemoveRequest (source ID, version where applicable, parameters) → 200 ListingMediaRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-MKT-011 | POST | /api/v1/listing-media/upload | Upload action on listing media. | mkt.listing_media:M | UploadRequest (source ID, version where applicable, parameters) → 200 ListingMediaRead; 409 INVALID_STATE, 422. |
| API-MKT-012 | GET | /api/v1/listing-media/{id}/history | Read-only view "history" of listing media. | mkt.listing_media:V | Query parameters → 200 HistoryResponse. |
| API-MKT-013 | GET | /api/v1/searches | List searches (paged, filtered, sorted, scoped). | mkt.searches:V | Query: page, page_size, sort, filter, q → 200 Page[SearcheListItem]; 401/403/422. |
| API-MKT-014 | GET | /api/v1/searches/{id} | Get one searches with lines and links. | mkt.searches:V | → 200 SearcheRead; 404. |
| API-MKT-015 | POST | /api/v1/searches/{id}/refine | Refine action on searches. | mkt.searches:M | RefineRequest (source ID, version where applicable, parameters) → 200 SearcheRead; 409 INVALID_STATE, 422. |
| API-MKT-016 | POST | /api/v1/searches/run | Run action on searches. | mkt.searches:M | RunRequest (source ID, version where applicable, parameters) → 200 SearcheRead / 202 job; 409 INVALID_STATE, 422. |
| API-MKT-017 | GET | /api/v1/searches/{id}/history | Read-only view "history" of searches. | mkt.searches:V | Query parameters → 200 HistoryResponse. |
| API-MKT-018 | GET | /api/v1/watchlists | List watchlists (paged, filtered, sorted, scoped). | mkt.watchlists:V | Query: page, page_size, sort, filter, q → 200 Page[WatchlistListItem]; 401/403/422. |
| API-MKT-019 | POST | /api/v1/watchlists | Create watchlists (draft for documents). | mkt.watchlists:C | WatchlistCreate → 201 WatchlistRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-MKT-020 | GET | /api/v1/watchlists/{id} | Get one watchlists with lines and links. | mkt.watchlists:V | → 200 WatchlistRead; 404. |
| API-MKT-021 | PATCH | /api/v1/watchlists/{id} | Update watchlists (draft/editable fields only). | mkt.watchlists:U | WatchlistUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-MKT-022 | POST | /api/v1/watchlists/{id}/subscribe | Subscribe action on watchlists. | mkt.watchlists:M | SubscribeRequest (source ID, version where applicable, parameters) → 200 WatchlistRead; 409 INVALID_STATE, 422. |
| API-MKT-023 | POST | /api/v1/watchlists/{id}/unsubscribe | Unsubscribe action on watchlists. | mkt.watchlists:M | UnsubscribeRequest (source ID, version where applicable, parameters) → 200 WatchlistRead; 409 INVALID_STATE, 422. |
| API-MKT-024 | GET | /api/v1/watchlists/{id}/history | Read-only view "history" of watchlists. | mkt.watchlists:V | Query parameters → 200 HistoryResponse. |

## UI screens

| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-MKT-01 | Produce listings and discovery > Listings | /mkt/listings | Publish quantity, minimum, grade, asking price and harvest window. | List and record detail. Show pool id, seller id, mandate id, headline, mode, minimum. | Filter, Inspect, publish, pause | mkt.listings: API-MKT-001–007 |
| UI-MKT-02 | Produce listings and discovery > Listing media | /mkt/listing-media | Label each approved image with its observation date. | List and record detail. Show listing id, object ref, checksum, caption, taken on, visibility. | Filter, Inspect, upload, remove | mkt.listing_media: API-MKT-008–012 |
| UI-MKT-03 | Produce listings and discovery > Searches | /mkt/searches | Filter by crop, province, quantity, harvest dates, price, grade and fulfillment mode. | List and record detail. Show buyer id, filters, sort order, result count, searched at. | Filter, Inspect, run, refine | mkt.searches: API-MKT-013–017 |
| UI-MKT-04 | Produce listings and discovery > Watchlists | /mkt/watchlists | Save buyer criteria for harvest and price alerts. | List and record detail. Show user id, crop id, area, earliest, latest, min qty. | Filter, Inspect, subscribe, unsubscribe | mkt.watchlists: API-MKT-018–024 |
| UI-MKT-05 | Produce listings and discovery > Buyer discovery | /mkt/workspace | Buyer discovery across linked records. | Branch, authorized staff, record reference, crop and trade context, current state and authorized actions. | Review source, confirm action and reconcile result | mkt.listings: API-MKT-001–007; mkt.searches: API-MKT-013–017; mkt.watchlists: API-MKT-018–024; src.price_bulletins: API-SRC-020–024 |

## Acceptance criteria

| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-035 | Publish quantity, minimum, grade, asking price and harvest window | FR-035; BR-MKT-01 | A buyer sees USD 0.50 per kg, minimum 500 kg and expected 15 January for L17. |
| AC-036 | Pause new orders without deleting confirmed commitments | FR-036; BR-MKT-01 | A paused listing cannot accept new holds. |
| AC-037 | Label each approved image with its observation date | FR-037; BR-MKT-02 | A December field photograph is not labeled as January harvested stock. |
| AC-038 | Remove rejected media from public delivery | FR-038; BR-MKT-02 | A revoked asset cannot be fetched through an old public reference. |
| AC-039 | Filter by crop, province, quantity, harvest dates, price, grade and fulfillment mode | FR-039 | A January mango search excludes February-only crops and rice. |
| AC-040 | Separate growing, harvest-ready and physically available supply | FR-040 | A ready-only search excludes unconfirmed estimates. |
| AC-041 | Save buyer criteria for harvest and price alerts | FR-041 | An eligible Banteay Meanchey offer matches a 500 kg mango watch. |
| AC-042 | Disable queued optional alerts when the buyer unsubscribes | FR-042 | The next optional dispatch is suppressed. |
| AC-043 | Hide exhausted supply from available results while preserving existing order access | FR-043 | A held final unit removes the listing from available results until release. |

## Traceability

| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-035 | Publish quantity, minimum, grade, asking price and harvest window | 1 | BR-MKT-01 | listings | API-MKT-005 | UI-MKT-01, UI-MKT-05 | AC-035 | AT-035 ; TS-017, TS-066 |
| FR-036 | Pause new orders without deleting confirmed commitments | 1 | BR-MKT-01 | listings | API-MKT-006 | UI-MKT-01, UI-MKT-05 | AC-036 | AT-036 |
| FR-037 | Label each approved image with its observation date | 1 | BR-MKT-02 | listing_media | API-MKT-011 | UI-MKT-02 | AC-037 | AT-037 ; TS-018 |
| FR-038 | Remove rejected media from public delivery | 1 | BR-MKT-02 | listing_media | API-MKT-010 | UI-MKT-02 | AC-038 | AT-038 |
| FR-039 | Filter by crop, province, quantity, harvest dates, price, grade and fulfillment mode | 1 | — | searches | API-MKT-016 | UI-MKT-03, UI-MKT-05 | AC-039 | AT-039 ; TS-019 |
| FR-040 | Separate growing, harvest-ready and physically available supply | 1 | — | searches | API-MKT-015 | UI-MKT-03, UI-MKT-05 | AC-040 | AT-040 |
| FR-041 | Save buyer criteria for harvest and price alerts | 1 | — | watchlists | API-MKT-022 | UI-MKT-04, UI-MKT-05 | AC-041 | AT-041 ; TS-020 |
| FR-042 | Disable queued optional alerts when the buyer unsubscribes | 1 | — | watchlists | API-MKT-023 | UI-MKT-04, UI-MKT-05 | AC-042 | AT-042 |
| FR-043 | Hide exhausted supply from available results while preserving existing order access | 1 | — | listings | API-MKT-005 | UI-MKT-01, UI-MKT-05 | AC-043 | AT-043 ; TS-017, TS-066 |
