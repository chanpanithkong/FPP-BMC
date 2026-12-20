# M15 Harvest alerts and Telegram — build brief

- **Required Capabilities:** subscriptions, notifications, deliveries, chat links
- **Depends on:** IAM and organization scope
- **Phase:** 1
- **Type:** Core
- **FRs:** 9

## Functional requirements

| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-121 | M | Link an authorized Telegram chat or in-app inbox by explicit consent | The system shall link an authorized Telegram chat or in-app inbox by explicit consent. Acceptance: AC-121 (Section 22). Trace: Rules: BR-ALT-01; Tables: subscriptions; API: API-ALT-005; UI: UI-ALT-01 |
| FR-122 | M | Stop optional sends after withdrawal | The system shall stop optional sends after withdrawal. Acceptance: AC-122 (Section 22). Trace: Rules: BR-ALT-01; Tables: subscriptions; API: API-ALT-006; UI: UI-ALT-01 |
| FR-123 | M | Notify eligible buyers of a harvest window, date change or farmer readiness | The system shall notify eligible buyers of a harvest window, date change or farmer readiness. Acceptance: AC-123 (Section 22). Trace: Rules: BR-ALT-02; Tables: notifications; API: API-ALT-011; UI: UI-ALT-02 |
| FR-124 | M | Record acknowledgment separately from message delivery | The system shall record acknowledgment separately from message delivery. Acceptance: AC-124 (Section 22). Trace: Rules: BR-ALT-02; Tables: notifications; API: API-ALT-010; UI: UI-ALT-02 |
| FR-125 | M | Use durable retries for transient notification failures | The system shall use durable retries for transient notification failures. Acceptance: AC-125 (Section 22). Trace: Rules: BR-ALT-03; Tables: deliveries; API: API-ALT-017; UI: UI-ALT-03 |
| FR-126 | M | Suppress stale sends when a newer revision supersedes the message | The system shall suppress stale sends when a newer revision supersedes the message. Acceptance: AC-126 (Section 22). Trace: Rules: BR-ALT-03; Tables: deliveries; API: API-ALT-018; UI: UI-ALT-03 |
| FR-127 | M | Issue short-lived action links scoped to a trade participant | The system shall issue short-lived action links scoped to a trade participant. Acceptance: AC-127 (Section 22). Trace: Tables: chat_links; API: API-ALT-024; UI: UI-ALT-04 |
| FR-128 | M | Recheck duties on every chat-initiated command | The system shall recheck duties on every chat-initiated command. Acceptance: AC-128 (Section 22). Trace: Tables: chat_links; API: API-ALT-025; UI: UI-ALT-04 |
| FR-129 | M | Separate message receipt from signature and reservation | The system shall separate message receipt from signature and reservation. Acceptance: AC-129 (Section 22). Trace: Tables: notifications; API: API-ALT-010; UI: UI-ALT-02 |

## Business rules

| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-ALT-01 | Subscriptions | Link an authorized Telegram chat or in-app inbox by explicit consent. Linking a buyer account never binds a different person's chat. | Stop optional sends after withdrawal. Queued harvest promotions are suppressed on revocation. |
| BR-ALT-02 | Notifications | Notify eligible buyers of a harvest window, date change or farmer readiness. A seven-day reminder and a ready event have different identities. | Record acknowledgment separately from message delivery. Telegram acceptance alone never acknowledges a buyer's decision. |
| BR-ALT-03 | Deliveries | Use durable retries for transient notification failures. An outage preserves the buyer inbox and does not cancel the order. | Suppress stale sends when a newer revision supersedes the message. An old 15 January reminder is suppressed after a verified move to 22 January. |

## Database tables

### `subscriptions`
_Subscriptions for harvest alerts and telegram. Module: M15 Harvest alerts and Telegram. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| user_id | UUID | FK→users; IDX | N | - | Reference to users in this network. |
| channel | TEXT | - | N | - | Channel. |
| destination_ref | TEXT | IDX | N | - | Destination ref. |
| locale | TEXT | - | N | - | Locale. |
| consent_at | TIMESTAMPTZ | IDX | N | - | Consent at. UTC instant. |
| disabled_at | TIMESTAMPTZ | IDX | Y | - | Disabled at. UTC instant. |

### `notifications`
_Notifications for harvest alerts and telegram. Module: M15 Harvest alerts and Telegram. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| user_id | UUID | FK→users; IDX | N | - | Reference to users in this network. |
| subscription_id | UUID | FK→subscriptions; IDX | Y | - | Reference to subscriptions in this network. |
| event_type | TEXT | - | N | - | Event type. |
| source_ref | TEXT | IDX | N | - | Source ref. |
| revision | INTEGER | - | N | - | Revision. |
| payload_ref | TEXT | IDX | N | - | Payload ref. |
| state | TEXT | - | N | - | State. |
| ack_at | TIMESTAMPTZ | IDX | Y | - | Ack at. UTC instant. |

### `deliveries`
_Deliveries for harvest alerts and telegram. Module: M15 Harvest alerts and Telegram. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| notification_id | UUID | FK→notifications; IDX | N | - | Reference to notifications in this network. |
| channel | TEXT | - | N | - | Channel. |
| attempts | INTEGER | - | N | - | Attempts. |
| next_at | TIMESTAMPTZ | IDX | Y | - | Next at. UTC instant. |
| provider_ref | TEXT | IDX | Y | - | Provider ref. |
| outcome | TEXT | - | N | - | Outcome. |

### `chat_links`
_Chat links for harvest alerts and telegram. Module: M15 Harvest alerts and Telegram. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| order_id | UUID | FK→orders; IDX | N | - | Reference to orders in this network. |
| user_id | UUID | FK→users; IDX | N | - | Reference to users in this network. |
| purpose | TEXT | - | N | - | Purpose. |
| token_hash | TEXT | - | N | - | Token hash. |
| expires_at | TIMESTAMPTZ | IDX | N | - | Expires at. UTC instant. |

## API endpoints

| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-ALT-001 | GET | /api/v1/subscriptions | List subscriptions (paged, filtered, sorted, scoped). | alt.subscriptions:V | Query: page, page_size, sort, filter, q → 200 Page[SubscriptionListItem]; 401/403/422. |
| API-ALT-002 | POST | /api/v1/subscriptions | Create subscriptions (draft for documents). | alt.subscriptions:C | SubscriptionCreate → 201 SubscriptionRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-ALT-003 | GET | /api/v1/subscriptions/{id} | Get one subscriptions with lines and links. | alt.subscriptions:V | → 200 SubscriptionRead; 404. |
| API-ALT-004 | PATCH | /api/v1/subscriptions/{id} | Update subscriptions (draft/editable fields only). | alt.subscriptions:U | SubscriptionUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-ALT-005 | POST | /api/v1/subscriptions/{id}/subscribe | Subscribe action on subscriptions. | alt.subscriptions:M | SubscribeRequest (source ID, version where applicable, parameters) → 200 SubscriptionRead; 409 INVALID_STATE, 422. |
| API-ALT-006 | POST | /api/v1/subscriptions/{id}/revoke | Revoke action on subscriptions. | alt.subscriptions:M | RevokeRequest (source ID, version where applicable, reason) → 200 SubscriptionRead; 409 INVALID_STATE, 422. |
| API-ALT-007 | GET | /api/v1/subscriptions/{id}/history | Read-only view "history" of subscriptions. | alt.subscriptions:V | Query parameters → 200 HistoryResponse. |
| API-ALT-008 | GET | /api/v1/notifications | List notifications (paged, filtered, sorted, scoped). | alt.notifications:V | Query: page, page_size, sort, filter, q → 200 Page[NotificationListItem]; 401/403/422. |
| API-ALT-009 | GET | /api/v1/notifications/{id} | Get one notifications with lines and links. | alt.notifications:V | → 200 NotificationRead; 404. |
| API-ALT-010 | POST | /api/v1/notifications/{id}/acknowledge | Capture dated acceptance and the exact record revision. | alt.notifications:M | AcknowledgeRequest (source ID, version where applicable, parameters) → 200 NotificationRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-ALT-011 | POST | /api/v1/notifications/generate | Generate action on notifications. | alt.notifications:M | GenerateRequest (source ID, version where applicable, parameters) → 200 NotificationRead / 202 job; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-ALT-012 | GET | /api/v1/notifications/{id}/history | Read-only view "history" of notifications. | alt.notifications:V | Query parameters → 200 HistoryResponse. |
| API-ALT-013 | GET | /api/v1/deliveries | List deliveries (paged, filtered, sorted, scoped). | alt.deliveries:V | Query: page, page_size, sort, filter, q → 200 Page[DeliverieListItem]; 401/403/422. |
| API-ALT-014 | POST | /api/v1/deliveries | Create deliveries (draft for documents). | alt.deliveries:C | DeliverieCreate → 201 DeliverieRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-ALT-015 | GET | /api/v1/deliveries/{id} | Get one deliveries with lines and links. | alt.deliveries:V | → 200 DeliverieRead; 404. |
| API-ALT-016 | PATCH | /api/v1/deliveries/{id} | Update deliveries (draft/editable fields only). | alt.deliveries:U | DeliverieUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-ALT-017 | POST | /api/v1/deliveries/{id}/dispatch | Dispatch action on deliveries. | alt.deliveries:M | DispatchRequest (source ID, version where applicable, parameters) → 200 DeliverieRead; 409 INVALID_STATE / APPROVAL_REQUIRED, 422. Idempotency-Key. |
| API-ALT-018 | POST | /api/v1/deliveries/{id}/retry | Retry action on deliveries. | alt.deliveries:M | RetryRequest (source ID, version where applicable, parameters) → 200 DeliverieRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-ALT-019 | GET | /api/v1/deliveries/{id}/history | Read-only view "history" of deliveries. | alt.deliveries:V | Query parameters → 200 HistoryResponse. |
| API-ALT-020 | GET | /api/v1/chat-links | List chat links (paged, filtered, sorted, scoped). | alt.chat_links:V | Query: page, page_size, sort, filter, q → 200 Page[ChatLinkListItem]; 401/403/422. |
| API-ALT-021 | POST | /api/v1/chat-links | Create chat links (draft for documents). | alt.chat_links:C | ChatLinkCreate → 201 ChatLinkRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-ALT-022 | GET | /api/v1/chat-links/{id} | Get one chat links with lines and links. | alt.chat_links:V | → 200 ChatLinkRead; 404. |
| API-ALT-023 | PATCH | /api/v1/chat-links/{id} | Update chat links (draft/editable fields only). | alt.chat_links:U | ChatLinkUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-ALT-024 | POST | /api/v1/chat-links/{id}/issue | Issue action on chat links. | alt.chat_links:M | IssueRequest (source ID, version where applicable, parameters) → 200 ChatLinkRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-ALT-025 | POST | /api/v1/chat-links/{id}/revoke | Revoke action on chat links. | alt.chat_links:M | RevokeRequest (source ID, version where applicable, reason) → 200 ChatLinkRead; 409 INVALID_STATE, 422. |
| API-ALT-026 | GET | /api/v1/chat-links/{id}/history | Read-only view "history" of chat links. | alt.chat_links:V | Query parameters → 200 HistoryResponse. |

## UI screens

| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-ALT-01 | Harvest alerts and Telegram > Subscriptions | /alt/subscriptions | Link an authorized Telegram chat or in-app inbox by explicit consent. | List and record detail. Show user id, channel, destination ref, locale, consent at, disabled at. | Filter, Inspect, subscribe, revoke | alt.subscriptions: API-ALT-001–007 |
| UI-ALT-02 | Harvest alerts and Telegram > Notifications | /alt/notifications | Notify eligible buyers of a harvest window, date change or farmer readiness. | List and record detail. Show user id, subscription id, event type, source ref, revision, payload ref. | Filter, Inspect, generate, acknowledge | alt.notifications: API-ALT-008–012 |
| UI-ALT-03 | Harvest alerts and Telegram > Deliveries | /alt/deliveries | Use durable retries for transient notification failures. | List and record detail. Show notification id, channel, attempts, next at, provider ref, outcome. | Filter, Inspect, dispatch, retry | alt.deliveries: API-ALT-013–019 |
| UI-ALT-04 | Harvest alerts and Telegram > Chat links | /alt/chat-links | Issue short-lived action links scoped to a trade participant. | List and record detail. Show order id, user id, purpose, token hash, expires at. | Filter, Inspect, issue, revoke | alt.chat_links: API-ALT-020–026 |

## Acceptance criteria

| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-121 | Link an authorized Telegram chat or in-app inbox by explicit consent | FR-121; BR-ALT-01 | Linking a buyer account never binds a different person's chat. |
| AC-122 | Stop optional sends after withdrawal | FR-122; BR-ALT-01 | Queued harvest promotions are suppressed on revocation. |
| AC-123 | Notify eligible buyers of a harvest window, date change or farmer readiness | FR-123; BR-ALT-02 | A seven-day reminder and a ready event have different identities. |
| AC-124 | Record acknowledgment separately from message delivery | FR-124; BR-ALT-02 | Telegram acceptance alone never acknowledges a buyer's decision. |
| AC-125 | Use durable retries for transient notification failures | FR-125; BR-ALT-03 | An outage preserves the buyer inbox and does not cancel the order. |
| AC-126 | Suppress stale sends when a newer revision supersedes the message | FR-126; BR-ALT-03 | An old 15 January reminder is suppressed after a verified move to 22 January. |
| AC-127 | Issue short-lived action links scoped to a trade participant | FR-127 | An unrelated account cannot open private contract terms. |
| AC-128 | Recheck duties on every chat-initiated command | FR-128 | A revoked cooperative agent cannot accept an old offer from Telegram. |
| AC-129 | Separate message receipt from signature and reservation | FR-129 | An acknowledged notice creates neither a hold nor a signature. |

## Traceability

| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-121 | Link an authorized Telegram chat or in-app inbox by explicit consent | 1 | BR-ALT-01 | subscriptions | API-ALT-005 | UI-ALT-01 | AC-121 | AT-121 ; TS-057 |
| FR-122 | Stop optional sends after withdrawal | 1 | BR-ALT-01 | subscriptions | API-ALT-006 | UI-ALT-01 | AC-122 | AT-122 |
| FR-123 | Notify eligible buyers of a harvest window, date change or farmer readiness | 1 | BR-ALT-02 | notifications | API-ALT-011 | UI-ALT-02 | AC-123 | AT-123 ; TS-058, TS-069, TS-091 |
| FR-124 | Record acknowledgment separately from message delivery | 1 | BR-ALT-02 | notifications | API-ALT-010 | UI-ALT-02 | AC-124 | AT-124 |
| FR-125 | Use durable retries for transient notification failures | 1 | BR-ALT-03 | deliveries | API-ALT-017 | UI-ALT-03 | AC-125 | AT-125 ; TS-059, TS-091 |
| FR-126 | Suppress stale sends when a newer revision supersedes the message | 1 | BR-ALT-03 | deliveries | API-ALT-018 | UI-ALT-03 | AC-126 | AT-126 |
| FR-127 | Issue short-lived action links scoped to a trade participant | 1 | — | chat_links | API-ALT-024 | UI-ALT-04 | AC-127 | AT-127 ; TS-060 |
| FR-128 | Recheck duties on every chat-initiated command | 1 | — | chat_links | API-ALT-025 | UI-ALT-04 | AC-128 | AT-128 |
| FR-129 | Separate message receipt from signature and reservation | 1 | — | notifications | API-ALT-010 | UI-ALT-02 | AC-129 | AT-129 |
