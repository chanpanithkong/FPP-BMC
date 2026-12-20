# M14 Reputation and case management — build brief

- **Required Capabilities:** reviews, scores, complaints, appeals
- **Depends on:** IAM and organization scope
- **Phase:** 1
- **Type:** Core
- **FRs:** 8

## Functional requirements

| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-113 | M | Allow reciprocal reviews only after a completed trade | The system shall allow reciprocal reviews only after a completed trade. Acceptance: AC-113 (Section 22). Trace: Rules: BR-RAT-01; Tables: reviews; API: API-RAT-005; UI: UI-RAT-01 |
| FR-114 | M | Keep removed review evidence outside the public profile | The system shall keep removed review evidence outside the public profile. Acceptance: AC-114 (Section 22). Trace: Rules: BR-RAT-01; Tables: reviews; API: API-RAT-006; UI: UI-RAT-01 |
| FR-115 | M | Compute ratings only from eligible reviews | The system shall compute ratings only from eligible reviews. Acceptance: AC-115 (Section 22). Trace: Rules: BR-RAT-02; Tables: scores; API: API-RAT-012; UI: UI-RAT-02 |
| FR-116 | M | Distinguish an unrated account from a zero score | The system shall distinguish an unrated account from a zero score. Acceptance: AC-116 (Section 22). Trace: Rules: BR-RAT-02; Tables: scores; API: API-RAT-013; UI: UI-RAT-02 |
| FR-117 | M | Accept reports of false availability, identity abuse or misleading prices | The system shall accept reports of false availability, identity abuse or misleading prices. Acceptance: AC-117 (Section 22). Trace: Tables: complaints; API: API-RAT-018; UI: UI-RAT-03 |
| FR-118 | M | Record action and outcome before closing a report | The system shall record action and outcome before closing a report. Acceptance: AC-118 (Section 22). Trace: Tables: complaints; API: API-RAT-017; UI: UI-RAT-03 |
| FR-119 | M | Accept an appeal against a marketplace restriction | The system shall accept an appeal against a marketplace restriction. Acceptance: AC-119 (Section 22). Trace: Tables: appeals; API: API-RAT-024; UI: UI-RAT-04 |
| FR-120 | M | Require a reviewer independent from the initial decision | The system shall require a reviewer independent from the initial decision. Acceptance: AC-120 (Section 22). Trace: Tables: appeals; API: API-RAT-025; UI: UI-RAT-04 |

## Business rules

| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-RAT-01 | Reviews | Allow reciprocal reviews only after a completed trade. One buyer can rate a completed order once from one to five stars. | Keep removed review evidence outside the public profile. A hidden review ceases to affect the displayed score. |
| BR-RAT-02 | Scores | Compute ratings only from eligible reviews. Scores 5, 4 and 3 produce 4.00 from three ratings. | Distinguish an unrated account from a zero score. A new seller shows no ratings yet. |

## Database tables

### `reviews`
_Reviews for reputation and case management. Module: M14 Reputation and case management. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| order_id | UUID | FK→orders; IDX | N | - | Reference to orders in this network. |
| author_id | UUID | FK→users; IDX | N | - | Reference to users in this network. |
| target_id | UUID | FK→organizations; IDX | N | - | Reference to organizations in this network. |
| stars | INTEGER | - | N | - | Stars. |
| text | TEXT | - | Y | - | Text. |
| submitted_at | TIMESTAMPTZ | IDX | N | - | Submitted at. UTC instant. |
| moderation_state | TEXT | - | N | - | Moderation state. |

### `scores`
_Scores for reputation and case management. Module: M14 Reputation and case management. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| organization_id | UUID | FK→organizations; IDX | N | - | Reference to organizations in this network. |
| eligible_count | INTEGER | - | N | - | Eligible count. |
| sum_points | INTEGER | - | N | - | Sum points. |
| average | NUMERIC(18,8) | - | Y | - | Average. Store exact rate at event time. |
| cutoff | TIMESTAMPTZ | - | N | - | Cutoff. UTC instant. |

### `complaints`
_Complaints for reputation and case management. Module: M14 Reputation and case management. Kind: doc. Status transitions: Appendix H._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version, doc_no and status. |
| reporter_id | UUID | FK→users; IDX | N | - | Reference to users in this network. |
| target_ref | TEXT | IDX | N | - | Target ref. |
| category | TEXT | - | N | - | Category. |
| evidence_ref | TEXT | IDX | Y | - | Evidence ref. |
| owner_id | UUID | FK→users; IDX | N | - | Reference to users in this network. |

### `appeals`
_Appeals for reputation and case management. Module: M14 Reputation and case management. Kind: doc. Status transitions: Appendix H._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version, doc_no and status. |
| complaint_id | UUID | FK→complaints; IDX | N | - | Reference to complaints in this network. |
| requester_id | UUID | FK→users; IDX | N | - | Reference to users in this network. |
| reason | TEXT | - | N | - | Reason. |
| reviewer_id | UUID | FK→users; IDX | Y | - | Reference to users in this network. |
| outcome | TEXT | - | Y | - | Outcome. |

## Status transitions

| Document table | Module | Allowed transitions |
|---|---|---|
| complaints | M14 Reputation and case management | open → reviewing → closed |
| appeals | M14 Reputation and case management | draft → submitted → decided |

## API endpoints

| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-RAT-001 | GET | /api/v1/reviews | List reviews (paged, filtered, sorted, scoped). | rat.reviews:V | Query: page, page_size, sort, filter, q → 200 Page[ReviewListItem]; 401/403/422. |
| API-RAT-002 | POST | /api/v1/reviews | Create reviews (draft for documents). | rat.reviews:C | ReviewCreate → 201 ReviewRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-RAT-003 | GET | /api/v1/reviews/{id} | Get one reviews with lines and links. | rat.reviews:V | → 200 ReviewRead; 404. |
| API-RAT-004 | PATCH | /api/v1/reviews/{id} | Update reviews (draft/editable fields only). | rat.reviews:U | ReviewUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-RAT-005 | POST | /api/v1/reviews/{id}/submit | Submit action on reviews. | rat.reviews:M | SubmitRequest (source ID, version where applicable, parameters) → 200 ReviewRead; 409 INVALID_STATE / STALE_VERSION, 422. Idempotency-Key. |
| API-RAT-006 | POST | /api/v1/reviews/{id}/moderate | Moderate action on reviews. | rat.reviews:M | ModerateRequest (source ID, version where applicable, parameters) → 200 ReviewRead; 409 INVALID_STATE, 422. |
| API-RAT-007 | GET | /api/v1/reviews/{id}/history | Read-only view "history" of reviews. | rat.reviews:V | Query parameters → 200 HistoryResponse. |
| API-RAT-008 | GET | /api/v1/scores | List scores (paged, filtered, sorted, scoped). | rat.scores:V | Query: page, page_size, sort, filter, q → 200 Page[ScoreListItem]; 401/403/422. |
| API-RAT-009 | POST | /api/v1/scores | Create scores (draft for documents). | rat.scores:C | ScoreCreate → 201 ScoreRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-RAT-010 | GET | /api/v1/scores/{id} | Get one scores with lines and links. | rat.scores:V | → 200 ScoreRead; 404. |
| API-RAT-011 | PATCH | /api/v1/scores/{id} | Update scores (draft/editable fields only). | rat.scores:U | ScoreUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-RAT-012 | POST | /api/v1/scores/{id}/calculate | Compute all applicable amounts from versioned inputs on the server. | rat.scores:M | CalculateRequest (source ID, version where applicable, parameters) → 200 ScoreRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-RAT-013 | POST | /api/v1/scores/{id}/refresh | Refresh action on scores. | rat.scores:M | RefreshRequest (source ID, version where applicable, parameters) → 200 ScoreRead; 409 INVALID_STATE, 422. |
| API-RAT-014 | GET | /api/v1/scores/{id}/history | Read-only view "history" of scores. | rat.scores:V | Query parameters → 200 HistoryResponse. |
| API-RAT-015 | GET | /api/v1/complaints | List complaints (paged, filtered, sorted, scoped). | rat.complaints:V | Query: page, page_size, sort, filter, q → 200 Page[ComplaintListItem]; 401/403/422. |
| API-RAT-016 | GET | /api/v1/complaints/{id} | Get one complaints with lines and links. | rat.complaints:V | → 200 ComplaintRead; 404. |
| API-RAT-017 | POST | /api/v1/complaints/{id}/close | Close action on complaints. | rat.complaints:M | CloseRequest (source ID, version where applicable, parameters) → 200 ComplaintRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-RAT-018 | POST | /api/v1/complaints/open | Open action on complaints. | rat.complaints:M | OpenRequest (source ID, version where applicable, parameters) → 200 ComplaintRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-RAT-019 | GET | /api/v1/complaints/{id}/history | Read-only view "history" of complaints. | rat.complaints:V | Query parameters → 200 HistoryResponse. |
| API-RAT-020 | GET | /api/v1/appeals | List appeals (paged, filtered, sorted, scoped). | rat.appeals:V | Query: page, page_size, sort, filter, q → 200 Page[AppealListItem]; 401/403/422. |
| API-RAT-021 | POST | /api/v1/appeals | Create appeals (draft for documents). | rat.appeals:C | AppealCreate → 201 AppealRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-RAT-022 | GET | /api/v1/appeals/{id} | Get one appeals with lines and links. | rat.appeals:V | → 200 AppealRead; 404. |
| API-RAT-023 | PATCH | /api/v1/appeals/{id} | Update appeals (draft/editable fields only). | rat.appeals:U | AppealUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-RAT-024 | POST | /api/v1/appeals/{id}/submit | Submit action on appeals. | rat.appeals:M | SubmitRequest (source ID, version where applicable, parameters) → 200 AppealRead; 409 INVALID_STATE / STALE_VERSION, 422. Idempotency-Key. |
| API-RAT-025 | POST | /api/v1/appeals/{id}/decide | Decide action on appeals. | rat.appeals:M | DecideRequest (source ID, version where applicable, parameters) → 200 AppealRead; 409 INVALID_STATE, 422. |
| API-RAT-026 | GET | /api/v1/appeals/{id}/history | Read-only view "history" of appeals. | rat.appeals:V | Query parameters → 200 HistoryResponse. |

## UI screens

| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-RAT-01 | Reputation and case management > Reviews | /rat/reviews | Allow reciprocal reviews only after a completed trade. | List and record detail. Show order id, author id, target id, stars, text, submitted at. | Filter, Inspect, submit, moderate | rat.reviews: API-RAT-001–007 |
| UI-RAT-02 | Reputation and case management > Scores | /rat/scores | Compute ratings only from eligible reviews. | List and record detail. Show organization id, eligible count, sum points, average, cutoff. | Filter, Inspect, calculate, refresh | rat.scores: API-RAT-008–014 |
| UI-RAT-03 | Reputation and case management > Complaints | /rat/complaints | Accept reports of false availability, identity abuse or misleading prices. | List and record detail. Show reporter id, target ref, category, evidence ref, owner id. | Filter, Inspect, open, close | rat.complaints: API-RAT-015–019 |
| UI-RAT-04 | Reputation and case management > Appeals | /rat/appeals | Accept an appeal against a marketplace restriction. | List and record detail. Show complaint id, requester id, reason, reviewer id, outcome. | Filter, Inspect, submit, decide | rat.appeals: API-RAT-020–026 |

## Acceptance criteria

| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-113 | Allow reciprocal reviews only after a completed trade | FR-113; BR-RAT-01 | One buyer can rate a completed order once from one to five stars. |
| AC-114 | Keep removed review evidence outside the public profile | FR-114; BR-RAT-01 | A hidden review ceases to affect the displayed score. |
| AC-115 | Compute ratings only from eligible reviews | FR-115; BR-RAT-02 | Scores 5, 4 and 3 produce 4.00 from three ratings. |
| AC-116 | Distinguish an unrated account from a zero score | FR-116; BR-RAT-02 | A new seller shows no ratings yet. |
| AC-117 | Accept reports of false availability, identity abuse or misleading prices | FR-117 | A report receives a private case number and named reviewer. |
| AC-118 | Record action and outcome before closing a report | FR-118 | An empty decision cannot close a case. |
| AC-119 | Accept an appeal against a marketplace restriction | FR-119 | The affected party can see the decision and permitted review channel. |
| AC-120 | Require a reviewer independent from the initial decision | FR-120 | The original case owner cannot decide the appeal. |

## Traceability

| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-113 | Allow reciprocal reviews only after a completed trade | 1 | BR-RAT-01 | reviews | API-RAT-005 | UI-RAT-01 | AC-113 | AT-113 ; TS-053, TS-090 |
| FR-114 | Keep removed review evidence outside the public profile | 1 | BR-RAT-01 | reviews | API-RAT-006 | UI-RAT-01 | AC-114 | AT-114 |
| FR-115 | Compute ratings only from eligible reviews | 1 | BR-RAT-02 | scores | API-RAT-012 | UI-RAT-02 | AC-115 | AT-115 ; TS-054 |
| FR-116 | Distinguish an unrated account from a zero score | 1 | BR-RAT-02 | scores | API-RAT-013 | UI-RAT-02 | AC-116 | AT-116 |
| FR-117 | Accept reports of false availability, identity abuse or misleading prices | 1 | — | complaints | API-RAT-018 | UI-RAT-03 | AC-117 | AT-117 ; TS-055 |
| FR-118 | Record action and outcome before closing a report | 1 | — | complaints | API-RAT-017 | UI-RAT-03 | AC-118 | AT-118 |
| FR-119 | Accept an appeal against a marketplace restriction | 1 | — | appeals | API-RAT-024 | UI-RAT-04 | AC-119 | AT-119 ; TS-056 |
| FR-120 | Require a reviewer independent from the initial decision | 1 | — | appeals | API-RAT-025 | UI-RAT-04 | AC-120 | AT-120 |
