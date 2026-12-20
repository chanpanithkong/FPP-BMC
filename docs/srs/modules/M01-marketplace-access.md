# M01 Marketplace access — build brief

- **Required Capabilities:** users, organizations, memberships, verifications
- **Depends on:** Network setup
- **Phase:** 1
- **Type:** Core
- **FRs:** 8

## Functional requirements

| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-001 | M | Verify a phone or linked Telegram identity before permitting trade | The system shall verify a phone or linked Telegram identity before permitting trade. Acceptance: AC-001 (Section 22). Trace: Rules: BR-IAM-01; Tables: users; API: API-IAM-004; UI: UI-IAM-01 |
| FR-002 | M | Revoke active access after suspension | The system shall revoke active access after suspension. Acceptance: AC-002 (Section 22). Trace: Rules: BR-IAM-01; Tables: users; API: API-IAM-003; UI: UI-IAM-01 |
| FR-003 | M | Distinguish household farmers, cooperatives, individuals and business buyers | The system shall distinguish household farmers, cooperatives, individuals and business buyers. Acceptance: AC-003 (Section 22). Trace: Rules: BR-IAM-02; Tables: organizations; API: API-IAM-010; UI: UI-IAM-02 |
| FR-004 | M | Suspend new trading while preserving existing obligations | The system shall suspend new trading while preserving existing obligations. Acceptance: AC-004 (Section 22). Trace: Rules: BR-IAM-02; Tables: organizations; API: API-IAM-011; UI: UI-IAM-02 |
| FR-005 | M | Scope staff duties to the organization currently selected | The system shall scope staff duties to the organization currently selected. Acceptance: AC-005 (Section 22). Trace: Tables: memberships; API: API-IAM-017; UI: UI-IAM-03 |
| FR-006 | M | Expire delegated access at the recorded boundary | The system shall expire delegated access at the recorded boundary. Acceptance: AC-006 (Section 22). Trace: Tables: memberships; API: API-IAM-018; UI: UI-IAM-03 |
| FR-007 | M | Keep identity evidence private throughout review | The system shall keep identity evidence private throughout review. Acceptance: AC-007 (Section 22). Trace: Tables: verifications; API: API-IAM-024; UI: UI-IAM-04 |
| FR-008 | M | Require a separate authorized reviewer for verification decisions | The system shall require a separate authorized reviewer for verification decisions. Acceptance: AC-008 (Section 22). Trace: Tables: verifications; API: API-IAM-025; UI: UI-IAM-04 |

## Business rules

| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-IAM-01 | Users | Verify a phone or linked Telegram identity before permitting trade. Two retries for the same verified subject return one account. | Revoke active access after suspension. A suspended bidder cannot submit another offer. |
| BR-IAM-02 | Organizations | Distinguish household farmers, cooperatives, individuals and business buyers. An individual buyer can create a personal order without a company account. | Suspend new trading while preserving existing obligations. Suspension blocks a new listing but leaves settlement history available. |

## Database tables

### `users`
_Users for marketplace access. Module: M01 Marketplace access. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| phone_hash | TEXT | - | N | - | Phone hash. |
| telegram_ref | TEXT | IDX | Y | - | Telegram ref. |
| locale | TEXT | - | N | - | Locale. |
| active | BOOLEAN | - | N | - | Active. |
| verified_at | TIMESTAMPTZ | IDX | Y | - | Verified at. UTC instant. |
| otp_verifier | TEXT | - | Y | - | Otp verifier. |
| disabled_at | TIMESTAMPTZ | IDX | Y | - | Disabled at. UTC instant. |

### `organizations`
_Organizations for marketplace access. Module: M01 Marketplace access. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| kind | TEXT | - | N | - | Kind. |
| name_km | TEXT | - | N | - | Name km. |
| name_en | TEXT | - | N | - | Name en. |
| region | TEXT | - | N | - | Region. |
| active | BOOLEAN | - | N | - | Active. |
| base_currency | TEXT | - | N | - | Base currency. |

### `memberships`
_Memberships for marketplace access. Module: M01 Marketplace access. Kind: master._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| user_id | UUID | FK→users; IDX | N | - | Reference to users in this network. |
| organization_id | UUID | FK→organizations; IDX | N | - | Reference to organizations in this network. |
| role_code | TEXT | IDX | N | - | Role code. |
| starts_at | TIMESTAMPTZ | IDX | N | - | Starts at. UTC instant. |
| ends_at | TIMESTAMPTZ | IDX | Y | - | Ends at. UTC instant. |

### `verifications`
_Verifications for marketplace access. Module: M01 Marketplace access. Kind: doc. Status transitions: Appendix H._

| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version, doc_no and status. |
| organization_id | UUID | FK→organizations; IDX | N | - | Reference to organizations in this network. |
| evidence_ref | TEXT | IDX | N | - | Evidence ref. |
| review_by | UUID | FK→users; IDX | Y | - | Reference to users in this network. |
| reason | TEXT | - | Y | - | Reason. |
| expires_on | DATE | - | Y | - | Expires on. |

## Status transitions

| Document table | Module | Allowed transitions |
|---|---|---|
| verifications | M01 Marketplace access | draft → submitted → approved; submitted → rejected; approved → expired |

## API endpoints

| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-IAM-001 | GET | /api/v1/users | List users (paged, filtered, sorted, scoped). | iam.users:V | Query: page, page_size, sort, filter, q → 200 Page[UserListItem]; 401/403/422. |
| API-IAM-002 | GET | /api/v1/users/{id} | Get one users with lines and links. | iam.users:V | → 200 UserRead; 404. |
| API-IAM-003 | POST | /api/v1/users/{id}/disable | Disable action on users. | iam.users:M | DisableRequest (source ID, version where applicable, reason) → 200 UserRead; 409 INVALID_STATE, 422. |
| API-IAM-004 | POST | /api/v1/users/register | Register action on users. | iam.users:M | RegisterRequest (source ID, version where applicable, parameters) → 200 UserRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-IAM-005 | GET | /api/v1/users/{id}/history | Read-only view "history" of users. | iam.users:V | Query parameters → 200 HistoryResponse. |
| API-IAM-006 | GET | /api/v1/organizations | List organizations (paged, filtered, sorted, scoped). | iam.organizations:V | Query: page, page_size, sort, filter, q → 200 Page[OrganizationListItem]; 401/403/422. |
| API-IAM-007 | POST | /api/v1/organizations | Create organizations (draft for documents). | iam.organizations:C | OrganizationCreate → 201 OrganizationRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-IAM-008 | GET | /api/v1/organizations/{id} | Get one organizations with lines and links. | iam.organizations:V | → 200 OrganizationRead; 404. |
| API-IAM-009 | PATCH | /api/v1/organizations/{id} | Update organizations (draft/editable fields only). | iam.organizations:U | OrganizationUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-IAM-010 | POST | /api/v1/organizations/{id}/activate | Activate action on organizations. | iam.organizations:M | ActivateRequest (source ID, version where applicable, parameters) → 200 OrganizationRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-IAM-011 | POST | /api/v1/organizations/{id}/suspend | Suspend action on organizations. | iam.organizations:M | SuspendRequest (source ID, version where applicable, parameters) → 200 OrganizationRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-IAM-012 | GET | /api/v1/organizations/{id}/history | Read-only view "history" of organizations. | iam.organizations:V | Query parameters → 200 HistoryResponse. |
| API-IAM-013 | GET | /api/v1/memberships | List memberships (paged, filtered, sorted, scoped). | iam.memberships:V | Query: page, page_size, sort, filter, q → 200 Page[MembershipListItem]; 401/403/422. |
| API-IAM-014 | POST | /api/v1/memberships | Create memberships (draft for documents). | iam.memberships:C | MembershipCreate → 201 MembershipRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-IAM-015 | GET | /api/v1/memberships/{id} | Get one memberships with lines and links. | iam.memberships:V | → 200 MembershipRead; 404. |
| API-IAM-016 | PATCH | /api/v1/memberships/{id} | Update memberships (draft/editable fields only). | iam.memberships:U | MembershipUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-IAM-017 | POST | /api/v1/memberships/{id}/assign | Assign action on memberships. | iam.memberships:M | AssignRequest (source ID, version where applicable, parameters) → 200 MembershipRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-IAM-018 | POST | /api/v1/memberships/{id}/revoke | Revoke action on memberships. | iam.memberships:M | RevokeRequest (source ID, version where applicable, reason) → 200 MembershipRead; 409 INVALID_STATE, 422. |
| API-IAM-019 | GET | /api/v1/memberships/{id}/history | Read-only view "history" of memberships. | iam.memberships:V | Query parameters → 200 HistoryResponse. |
| API-IAM-020 | GET | /api/v1/verifications | List verifications (paged, filtered, sorted, scoped). | iam.verifications:V | Query: page, page_size, sort, filter, q → 200 Page[VerificationListItem]; 401/403/422. |
| API-IAM-021 | POST | /api/v1/verifications | Create verifications (draft for documents). | iam.verifications:C | VerificationCreate → 201 VerificationRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-IAM-022 | GET | /api/v1/verifications/{id} | Get one verifications with lines and links. | iam.verifications:V | → 200 VerificationRead; 404. |
| API-IAM-023 | PATCH | /api/v1/verifications/{id} | Update verifications (draft/editable fields only). | iam.verifications:U | VerificationUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-IAM-024 | POST | /api/v1/verifications/{id}/submit | Submit action on verifications. | iam.verifications:M | SubmitRequest (source ID, version where applicable, parameters) → 200 VerificationRead; 409 INVALID_STATE / STALE_VERSION, 422. Idempotency-Key. |
| API-IAM-025 | POST | /api/v1/verifications/{id}/decide | Decide action on verifications. | iam.verifications:M | DecideRequest (source ID, version where applicable, parameters) → 200 VerificationRead; 409 INVALID_STATE, 422. |
| API-IAM-026 | GET | /api/v1/verifications/{id}/history | Read-only view "history" of verifications. | iam.verifications:V | Query parameters → 200 HistoryResponse. |
| API-IAM-027 | POST | /api/v1/auth/login | Login action on staff session. | Public (credential challenge) | LoginRequest (source ID, version where applicable, parameters) → 200 AuthRead; 409 INVALID_STATE, 422. |
| API-IAM-028 | POST | /api/v1/auth/challenge | Challenge action on staff session. | Public (credential challenge) | ChallengeRequest (source ID, version where applicable, parameters) → 200 AuthRead; 409 INVALID_STATE, 422. |
| API-IAM-029 | POST | /api/v1/auth/refresh | Refresh action on staff session. | Public (credential challenge) | RefreshRequest (source ID, version where applicable, parameters) → 200 AuthRead; 409 INVALID_STATE, 422. |
| API-IAM-030 | POST | /api/v1/auth/logout | Logout action on staff session. | Authenticated user (own data) | LogoutRequest (source ID, version where applicable, parameters) → 200 AuthRead; 409 INVALID_STATE, 422. |

## UI screens

| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-IAM-01 | Marketplace access > Users | /iam/users | Verify a phone or linked Telegram identity before permitting trade. | List and record detail. Show phone hash, telegram ref, locale, active, verified at, otp verifier. | Filter, Inspect, register, disable | iam.users: API-IAM-001–005 |
| UI-IAM-02 | Marketplace access > Organizations | /iam/organizations | Distinguish household farmers, cooperatives, individuals and business buyers. | List and record detail. Show kind, name km, name en, region, active, base currency. | Filter, Inspect, activate, suspend | iam.organizations: API-IAM-006–012 |
| UI-IAM-03 | Marketplace access > Memberships | /iam/memberships | Scope staff duties to the organization currently selected. | List and record detail. Show user id, organization id, role code, starts at, ends at. | Filter, Inspect, assign, revoke | iam.memberships: API-IAM-013–019 |
| UI-IAM-04 | Marketplace access > Verifications | /iam/verifications | Keep identity evidence private throughout review. | List and record detail. Show organization id, evidence ref, review by, reason, expires on. | Filter, Inspect, submit, decide | iam.verifications: API-IAM-020–026 |

## Acceptance criteria

| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-001 | Verify a phone or linked Telegram identity before permitting trade | FR-001; BR-IAM-01 | Two retries for the same verified subject return one account. |
| AC-002 | Revoke active access after suspension | FR-002; BR-IAM-01 | A suspended bidder cannot submit another offer. |
| AC-003 | Distinguish household farmers, cooperatives, individuals and business buyers | FR-003; BR-IAM-02 | An individual buyer can create a personal order without a company account. |
| AC-004 | Suspend new trading while preserving existing obligations | FR-004; BR-IAM-02 | Suspension blocks a new listing but leaves settlement history available. |
| AC-005 | Scope staff duties to the organization currently selected | FR-005 | A company employee cannot approve another buyer's orders. |
| AC-006 | Expire delegated access at the recorded boundary | FR-006 | A mandate ending at 17:00 fails at 17:00. |
| AC-007 | Keep identity evidence private throughout review | FR-007 | A public farm profile never contains the uploaded document. |
| AC-008 | Require a separate authorized reviewer for verification decisions | FR-008 | The applicant cannot confer a verified badge on their own farm. |

## Traceability

| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-001 | Verify a phone or linked Telegram identity before permitting trade | 1 | BR-IAM-01 | users | API-IAM-004 | UI-IAM-01 | AC-001 | AT-001 ; TS-001 |
| FR-002 | Revoke active access after suspension | 1 | BR-IAM-01 | users | API-IAM-003 | UI-IAM-01 | AC-002 | AT-002 |
| FR-003 | Distinguish household farmers, cooperatives, individuals and business buyers | 1 | BR-IAM-02 | organizations | API-IAM-010 | UI-IAM-02 | AC-003 | AT-003 ; TS-002 |
| FR-004 | Suspend new trading while preserving existing obligations | 1 | BR-IAM-02 | organizations | API-IAM-011 | UI-IAM-02 | AC-004 | AT-004 |
| FR-005 | Scope staff duties to the organization currently selected | 1 | — | memberships | API-IAM-017 | UI-IAM-03 | AC-005 | AT-005 ; TS-003 |
| FR-006 | Expire delegated access at the recorded boundary | 1 | — | memberships | API-IAM-018 | UI-IAM-03 | AC-006 | AT-006 |
| FR-007 | Keep identity evidence private throughout review | 1 | — | verifications | API-IAM-024 | UI-IAM-04 | AC-007 | AT-007 ; TS-004 |
| FR-008 | Require a separate authorized reviewer for verification decisions | 1 | — | verifications | API-IAM-025 | UI-IAM-04 | AC-008 | AT-008 |
