# Traceability — KF SRS

Status: `todo` → `api` (backend + tests) → `ui` (page) → `done` (acceptance test passes). `partial`: the software is done, an outside provider is still missing (see Deferred).
Update this file as each requirement is implemented. `O` (optional) requirements may be `deferred`.

| Req ID | Prio | Module | Title | API | UI | AC / Tests | Status | Notes |
|---|---|---|---|---|---|---|---|---|
| FR-001 | M | M01 | Verify a phone or linked Telegram identity before permitting trade | API-IAM-004 | UI-IAM-01 | AC-001 AT-001 ; TS-001 | partial | Codes live 180 s and lock after five tries. No SMS gateway is connected: codes are not delivered by SMS yet. |
| FR-002 | M | M01 | Revoke active access after suspension | API-IAM-003 | UI-IAM-01 | AC-002 AT-002 | done |  |
| FR-003 | M | M01 | Distinguish household farmers, cooperatives, individuals and business buyers | API-IAM-010 | UI-IAM-02 | AC-003 AT-003 ; TS-002 | done |  |
| FR-004 | M | M01 | Suspend new trading while preserving existing obligations | API-IAM-011 | UI-IAM-02 | AC-004 AT-004 | done |  |
| FR-005 | M | M01 | Scope staff duties to the organization currently selected | API-IAM-017 | UI-IAM-03 | AC-005 AT-005 ; TS-003 | done | X-Org-Id selects the organization. |
| FR-006 | M | M01 | Expire delegated access at the recorded boundary | API-IAM-018 | UI-IAM-03 | AC-006 AT-006 | done |  |
| FR-007 | M | M01 | Keep identity evidence private throughout review | API-IAM-024 | UI-IAM-04 | AC-007 AT-007 ; TS-004 | done | Trade evidence (receipts, delivery photos, inspection sheets) is also open to that trade's parties and staff on duty. |
| FR-008 | M | M01 | Require a separate authorized reviewer for verification decisions | API-IAM-025 | UI-IAM-04 | AC-008 AT-008 | done |  |
| FR-009 | M | M02 | Register each producing farm under a verified seller | API-FAR-004 | UI-FAR-01 | AC-009 AT-009 ; TS-005, TS-068 | done |  |
| FR-010 | M | M02 | Expose only the approved public location | API-FAR-003 | UI-FAR-01 | AC-010 AT-010 | done |  |
| FR-011 | M | M02 | Maintain plot areas and unique local block codes | API-FAR-009 | UI-FAR-02 | AC-011 AT-011 ; TS-006 | done |  |
| FR-012 | M | M02 | Retain historical crop links after plot retirement | API-FAR-008 | UI-FAR-02 | AC-012 AT-012 | done |  |
| FR-013 | M | M02 | Validate farmer-supplied pickup coordinates and landmark | API-FAR-015 | UI-FAR-03 | AC-013 AT-013 ; TS-007, TS-068, TS-087 | done |  |
| FR-014 | M | M02 | Reveal precise collection directions only to authorized parties | API-FAR-016 | UI-FAR-03 | AC-014 AT-014 | done | Needs the seller's share and a live trade; the driver sees the point only until the load leaves. |
| FR-015 | M | M02 | Constrain cooperative selling to signed scope and quantities | API-FAR-022 | UI-FAR-04 | AC-015 AT-015 ; TS-008, TS-067 | done | The mandate is approved by the other party and by a different person. |
| FR-016 | M | M02 | Stop new commitments immediately upon revocation | API-FAR-023 | UI-FAR-04 | AC-016 AT-016 | done |  |
| FR-017 | M | M03 | Maintain bilingual product and variety definitions with base units | API-CRP-005 | UI-CRP-01 | AC-017 AT-017 ; TS-009 | done | A crop is edited only by its creator or a super administrator, before publishing. |
| FR-018 | M | M03 | Preserve historical specifications when a variety is retired | API-CRP-006 | UI-CRP-01 | AC-018 AT-018 | done |  |
| FR-019 | M | M03 | Link each growing season to one source plot and variety | API-CRP-011 | UI-CRP-02 | AC-019 AT-019 ; TS-010 | done |  |
| FR-020 | M | M03 | Block closure until harvest quantities and open commitments reconcile | API-CRP-010 | UI-CRP-02 | AC-020 AT-020 | done | Season close needs a FINAL pool. |
| FR-021 | M | M03 | Record dated field progress with optional photo evidence | API-CRP-016 | UI-CRP-03 | AC-021 AT-021 ; TS-011 | done |  |
| FR-022 | M | M03 | Append corrections with the original observation reference | API-CRP-015 | UI-CRP-03 | AC-022 AT-022 | done |  |
| FR-023 | M | M03 | Schedule grower reminders for forecast review and picking readiness | API-CRP-021 | UI-CRP-04 | AC-023 AT-023 ; TS-012 | done |  |
| FR-024 | M | M03 | Stop repeated reminders when the task is complete | API-CRP-022 | UI-CRP-04 | AC-024 AT-024 | done |  |
| FR-025 | M | M04 | Publish a farmer-confirmed expected quantity and harvest window | API-HVT-005 | UI-HVT-01, UI-HVT-05 | AC-025 AT-025 ; TS-013, TS-069, TS-070, TS-074, TS-092, TS-094 | done | Forecasts are revised, never edited after publishing. |
| FR-026 | M | M04 | Retain prior forecasts and identify changed delivery windows | API-HVT-006 | UI-HVT-01, UI-HVT-05 | AC-026 AT-026 | done |  |
| FR-027 | M | M04 | Calculate shared availability across direct and cooperative listings | API-HVT-012 | UI-HVT-02, UI-HVT-05 | AC-027 AT-027 ; TS-014, TS-065, TS-078 | done |  |
| FR-028 | M | M04 | Freeze new commitments when revised capacity is insufficient | API-HVT-013 | UI-HVT-02, UI-HVT-05 | AC-028 AT-028 | done |  |
| FR-029 | M | M04 | Flag affected agreements without reducing promised quantities unilaterally | API-HVT-018 | UI-HVT-03 | AC-029 AT-029 ; TS-015, TS-074 | done | Seller proposes, buyer accepts or disputes, seller may withdraw. |
| FR-030 | M | M04 | Require buyer consent to reduced quantities or revised dates | API-HVT-017 | UI-HVT-03 | AC-030 AT-030 | done |  |
| FR-031 | M | M04 | Require a farmer action before announcing harvest readiness | API-HVT-024 | UI-HVT-04, UI-HVT-05 | AC-031 AT-031 ; TS-016, TS-070 | done | Readiness belongs to one forecast revision. |
| FR-032 | M | M04 | Notify affected buyers when readiness is withdrawn | API-HVT-025 | UI-HVT-04, UI-HVT-05 | AC-032 AT-032 | done |  |
| FR-033 | M | M04 | Replace forecast capacity with final measured supply when picking closes | API-HVT-012 | UI-HVT-02, UI-HVT-05 | AC-033 AT-033 ; TS-014, TS-065, TS-078 | done |  |
| FR-034 | M | M04 | Cancel obsolete reminders and publish one revision notice to each affected subscriber | API-HVT-006 | UI-HVT-01, UI-HVT-05 | AC-034 AT-034 | done |  |
| FR-035 | M | M05 | Publish quantity, minimum, grade, asking price and harvest window | API-MKT-005 | UI-MKT-01, UI-MKT-05 | AC-035 AT-035 ; TS-017, TS-066 | done |  |
| FR-036 | M | M05 | Pause new orders without deleting confirmed commitments | API-MKT-006 | UI-MKT-01, UI-MKT-05 | AC-036 AT-036 | done |  |
| FR-037 | M | M05 | Label each approved image with its observation date | API-MKT-011 | UI-MKT-02 | AC-037 AT-037 ; TS-018 | done | The caption includes the photo date. Metadata is removed from public photos (SEC-20). |
| FR-038 | M | M05 | Remove rejected media from public delivery | API-MKT-010 | UI-MKT-02 | AC-038 AT-038 | done |  |
| FR-039 | M | M05 | Filter by crop, province, quantity, harvest dates, price, grade and fulfillment mode | API-MKT-016 | UI-MKT-03, UI-MKT-05 | AC-039 AT-039 ; TS-019 | done |  |
| FR-040 | M | M05 | Separate growing, harvest-ready and physically available supply | API-MKT-015 | UI-MKT-03, UI-MKT-05 | AC-040 AT-040 | done |  |
| FR-041 | M | M05 | Save buyer criteria for harvest and price alerts | API-MKT-022 | UI-MKT-04, UI-MKT-05 | AC-041 AT-041 ; TS-020 | done |  |
| FR-042 | M | M05 | Disable queued optional alerts when the buyer unsubscribes | API-MKT-023 | UI-MKT-04, UI-MKT-05 | AC-042 AT-042 | done |  |
| FR-043 | M | M05 | Hide exhausted supply from available results while preserving existing order access | API-MKT-005 | UI-MKT-01, UI-MKT-05 | AC-043 AT-043 ; TS-017, TS-066 | done |  |
| FR-044 | M | M06 | Allow a buyer to publish demand by quantity, grade and required date | API-SRC-005 | UI-SRC-01 | AC-044 AT-044 ; TS-021 | done |  |
| FR-045 | M | M06 | Close filled requests to new proposals | API-SRC-006 | UI-SRC-01 | AC-045 AT-045 | done |  |
| FR-046 | M | M06 | Explain each listing match by product, coverage and timing | API-SRC-011 | UI-SRC-02 | AC-046 AT-046 ; TS-022 | done |  |
| FR-047 | M | M06 | Suppress dismissed recommendations without blocking direct search | API-SRC-010 | UI-SRC-02 | AC-047 AT-047 | done |  |
| FR-048 | M | M06 | Record dated market observations with source and comparable unit | API-SRC-017 | UI-SRC-03 | AC-048 AT-048 ; TS-023, TS-071 | done |  |
| FR-049 | M | M06 | Require moderator review before including contributed prices | API-SRC-018 | UI-SRC-03 | AC-049 AT-049 | done |  |
| FR-050 | M | M06 | Calculate the median only over approved comparable observations | API-SRC-023 | UI-SRC-04, UI-MKT-05 | AC-050 AT-050 ; TS-024, TS-071 | done |  |
| FR-051 | M | M06 | Show insufficient evidence or stale status explicitly | API-SRC-022 | UI-SRC-04, UI-MKT-05 | AC-051 AT-051 | done |  |
| FR-052 | M | M07 | Validate proposed price, minimum quantity and expiry | API-NEG-005 | UI-NEG-01 | AC-052 AT-052 ; TS-025, TS-067, TS-073 | done | Counter revision 1 is the submitted offer. PATCH on a counter always answers 409. |
| FR-053 | M | M07 | Recheck available capacity when a seller accepts | API-NEG-006 | UI-NEG-01 | AC-053 AT-053 | done |  |
| FR-054 | M | M07 | Preserve each counteroffer as a new immutable revision | API-NEG-013 | UI-NEG-02 | AC-054 AT-054 ; TS-026, TS-073 | done |  |
| FR-055 | M | M07 | Accept only the latest unexpired revision | API-NEG-014 | UI-NEG-02 | AC-055 AT-055 | done |  |
| FR-056 | M | M07 | Declare a fixed auction closing instant and ranking policy before opening | API-NEG-019 | UI-NEG-03 | AC-056 AT-056 ; TS-027, TS-072 | done | A close cannot be brought forward; bids at the closing instant are refused. |
| FR-057 | M | M07 | Rank eligible bids by price then recorded time and stable ID | API-NEG-018 | UI-NEG-03 | AC-057 AT-057 | done |  |
| FR-058 | M | M07 | Keep competing bidder identities and private offers confidential | API-NEG-025 | UI-NEG-04 | AC-058 AT-058 ; TS-028, TS-072 | done |  |
| FR-059 | M | M07 | Require an atomic capacity hold before declaring the winning allocation | API-NEG-026 | UI-NEG-04 | AC-059 AT-059 | done | Awarded to the first ranked bid that fits; none fits: UNFILLED. Names are shown to the seller only after the close. |
| FR-060 | M | M07 | Mark a closed auction unfilled when no bid meets its reserve | API-NEG-026 | UI-NEG-04 | AC-060 AT-060 | done |  |
| FR-061 | M | M08 | Reserve inventory atomically under the shared crop pool | API-RES-005 | UI-RES-01, UI-RES-05 | AC-061 AT-061 ; TS-029, TS-065, TS-066, TS-076, TS-092 | done |  |
| FR-062 | M | M08 | Release an unconfirmed hold exactly once at timeout | API-RES-006 | UI-RES-01, UI-RES-05 | AC-062 AT-062 | done |  |
| FR-063 | M | M08 | Create one order from an active hold and frozen terms | API-RES-013 | UI-RES-02, UI-RES-05 | AC-063 AT-063 ; TS-030, TS-090 | done | Converting confirms the hold. Personal orders of ready stock confirm themselves. |
| FR-064 | M | M08 | Apply cancellation terms by order state and evidence | API-RES-014 | UI-RES-02, UI-RES-05 | AC-064 AT-064 | done |  |
| FR-065 | M | M08 | Price lines using accepted base units and currency | API-RES-021 | UI-RES-03 | AC-065 AT-065 ; TS-031 | done |  |
| FR-066 | M | M08 | Separate quantity amendments from the original purchase | API-RES-022 | UI-RES-03 | AC-066 AT-066 | done |  |
| FR-067 | M | M08 | Match forward commitments to measured lots before selling surplus | API-RES-028 | UI-RES-04, UI-RES-05 | AC-067 AT-067 ; TS-032, TS-078 | done |  |
| FR-068 | M | M08 | Prevent a physical lot being assigned beyond its usable balance | API-RES-029 | UI-RES-04, UI-RES-05 | AC-068 AT-068 | done |  |
| FR-069 | M | M08 | Reject a simultaneous competing claim on the same remaining kilograms | API-RES-005 | UI-RES-01, UI-RES-05 | AC-069 AT-069 ; TS-029, TS-065, TS-066, TS-076, TS-092 | done |  |
| FR-070 | M | M09 | Freeze variety, grade, unit, tolerance, price, location and remedy terms for review | API-AGR-005 | UI-AGR-01, UI-AGR-05 | AC-070 AT-070 ; TS-033, TS-075 | done |  |
| FR-071 | M | M09 | Require both parties to accept the same digest before activation | API-AGR-006 | UI-AGR-01, UI-AGR-05 | AC-071 AT-071 | done | Editing sent terms makes a new revision and both sides sign again. A signed agreement without its deposit expires after 72 h. |
| FR-072 | M | M09 | Preserve actor, party, revision, language and time of acceptance | API-AGR-012 | UI-AGR-02, UI-AGR-05 | AC-072 AT-072 ; TS-034 | done |  |
| FR-073 | M | M09 | Route post-activation withdrawal to formal cancellation review | API-AGR-011 | UI-AGR-02, UI-AGR-05 | AC-073 AT-073 | done | Cancelling an ACTIVE agreement is a request plus a confirmation. |
| FR-074 | M | M09 | Identify changed fields and effects on delivery and money | API-AGR-017 | UI-AGR-03, UI-AGR-05 | AC-074 AT-074 ; TS-035, TS-075 | done |  |
| FR-075 | M | M09 | Apply revisions only after both authorized parties agree | API-AGR-018 | UI-AGR-03, UI-AGR-05 | AC-075 AT-075 | done | Submitting an amendment is the proposer's consent. Order and shortfall changes create an approved amendment. |
| FR-076 | M | M09 | Allow a signed agreement to be fulfilled in installments | API-AGR-025 | UI-AGR-04 | AC-076 AT-076 ; TS-036 | done |  |
| FR-077 | M | M09 | Block installment totals exceeding the latest approved quantity | API-AGR-026 | UI-AGR-04 | AC-077 AT-077 | done |  |
| FR-078 | M | M09 | Retain the original obligation until both parties accept the identical revision | API-AGR-018 | UI-AGR-03, UI-AGR-05 | AC-078 AT-078 | done |  |
| FR-079 | M | M10 | Assign unique lot codes to actual picked produce | API-LOT-004 | UI-LOT-01, UI-LOT-05 | AC-079 AT-079 ; TS-037, TS-078, TS-079, TS-080, TS-081, TS-094 | done |  |
| FR-080 | M | M10 | Release measured usable supply only after reconciliation | API-LOT-003 | UI-LOT-01, UI-LOT-05 | AC-080 AT-080 | done |  |
| FR-081 | M | M10 | Subtract tare in a common base unit and reject nonpositive net | API-LOT-009 | UI-LOT-02 | AC-081 AT-081 ; TS-038, TS-081 | done | Check weighings never change stock. |
| FR-082 | M | M10 | Correct readings through a linked revision | API-LOT-008 | UI-LOT-02 | AC-082 AT-082 | done |  |
| FR-083 | M | M10 | Maintain an immutable physical quantity ledger per lot | API-LOT-013 | UI-LOT-03, UI-LOT-05 | AC-083 AT-083 ; TS-039, TS-080 | done |  |
| FR-084 | M | M10 | Reject duplicate stock effects on retry | API-LOT-012 | UI-LOT-03, UI-LOT-05 | AC-084 AT-084 | done |  |
| FR-085 | M | M10 | Conserve mass when splitting a lot into tagged consignments | API-LOT-018 | UI-LOT-04, UI-LOT-05 | AC-085 AT-085 ; TS-040, TS-079 | done | A lot that was split cannot be weighed again. |
| FR-086 | M | M10 | Trace a consumer package to its farm and source season | API-LOT-019 | UI-LOT-04, UI-LOT-05 | AC-086 AT-086 | done |  |
| FR-087 | M | M10 | Prevent child lot quantities exceeding the unallocated parent weight | API-LOT-018 | UI-LOT-04, UI-LOT-05 | AC-087 AT-087 ; TS-040, TS-079 | done |  |
| FR-088 | M | M11 | Use the contract grade scheme and named inspector on each inspection | API-QLT-004 | UI-QLT-01 | AC-088 AT-088 ; TS-041, TS-082 | done | The opener is the named inspector. Criteria are frozen from the agreement. |
| FR-089 | M | M11 | Capture observation evidence before issuing a decision | API-QLT-003 | UI-QLT-01 | AC-089 AT-089 | done |  |
| FR-090 | M | M11 | Record measured or observed findings per agreed criterion | API-QLT-009 | UI-QLT-02 | AC-090 AT-090 ; TS-042 | done |  |
| FR-091 | M | M11 | Retain both versions of a corrected observation | API-QLT-008 | UI-QLT-02 | AC-091 AT-091 | done |  |
| FR-092 | M | M11 | Require accepted, rejected and pending quantities to reconcile to presented net | API-QLT-015 | UI-QLT-03 | AC-092 AT-092 ; TS-043, TS-082, TS-084, TS-088 | done | Finalized by a different person than the submitter. |
| FR-093 | M | M11 | Prevent final billing of unresolved quantities | API-QLT-016 | UI-QLT-03 | AC-093 AT-093 | done |  |
| FR-094 | M | M11 | Track objections and isolate disputed goods and money | API-QLT-021 | UI-QLT-04 | AC-094 AT-094 ; TS-044 | done | Settled only by an automatically assigned independent moderator, as a new decision revision. |
| FR-095 | M | M11 | Require a documented independent resolution before releasing held amounts | API-QLT-020 | UI-QLT-04 | AC-095 AT-095 | done |  |
| FR-096 | M | M12 | Support buyer pickup, farmer delivery and third-party transport | API-LOG-005 | UI-LOG-01 | AC-096 AT-096 ; TS-045, TS-083, TS-087 | done |  |
| FR-097 | M | M12 | Dispatch only allocated lots with a confirmed collection window | API-LOG-006 | UI-LOG-01 | AC-097 AT-097 | done |  |
| FR-098 | M | M12 | Validate scanned lot and quantity against the shipment manifest | API-LOG-011 | UI-LOG-02 | AC-098 AT-098 ; TS-046 | done |  |
| FR-099 | M | M12 | Prevent one allocation from being loaded twice | API-LOG-010 | UI-LOG-02 | AC-099 AT-099 | done |  |
| FR-100 | M | M12 | Record named custody changes at pickup and arrival | API-LOG-016 | UI-LOG-03 | AC-100 AT-100 ; TS-047 | done |  |
| FR-101 | M | M12 | Confirm receipt separately from quality acceptance | API-LOG-015 | UI-LOG-03 | AC-101 AT-101 | done |  |
| FR-102 | M | M12 | Capture delivery proof or a documented failed attempt | API-LOG-020 | UI-LOG-04 | AC-102 AT-102 ; TS-048, TS-088 | done | A failed attempt keeps the load in transit; RETURNED puts it back at the farm. |
| FR-103 | M | M12 | Verify recipient authority before final delivery status | API-LOG-019 | UI-LOG-04 | AC-103 AT-103 | done | Release code: 8 characters, new for each attempt, shown to the buyer only. |
| FR-104 | M | M13 | Generate a dynamic KHQR request for the exact approved deposit or balance | API-PAY-004 | UI-PAY-01, UI-PAY-05 | AC-104 AT-104 ; TS-049, TS-076 | partial | The server computes every amount. KHQR provider connection deferred (no provider contract): finance or signed events confirm receipts. |
| FR-105 | M | M13 | Reconcile an expired intent before creating a new payable attempt | API-PAY-003 | UI-PAY-01, UI-PAY-05 | AC-105 AT-105 | done | An expired request must be reconciled before a new one. |
| FR-106 | M | M13 | Apply only verified transfers or authorized cash receipts | API-PAY-009 | UI-PAY-02, UI-PAY-05 | AC-106 AT-106 ; TS-050, TS-076, TS-077, TS-085 | done | Cash is confirmed by the seller or finance. |
| FR-107 | M | M13 | Deduplicate by provider, receiver and transfer reference | API-PAY-008 | UI-PAY-02, UI-PAY-05 | AC-107 AT-107 | done |  |
| FR-108 | M | M13 | Invoice accepted quantities plus agreed fees less available deposit | API-PAY-014 | UI-PAY-03, UI-PAY-05 | AC-108 AT-108 ; TS-051, TS-083, TS-084, TS-085, TS-086 | done | The buyer never sees a draft invoice. |
| FR-109 | M | M13 | Preserve issued documents through linked adjustments | API-PAY-015 | UI-PAY-03, UI-PAY-05 | AC-109 AT-109 | done |  |
| FR-110 | M | M13 | Limit refunds to independently approved remaining balances | API-PAY-021 | UI-PAY-04, UI-PAY-05 | AC-110 AT-110 ; TS-052, TS-086, TS-089 | done | Carrier payouts are made outside the system and are not posted. |
| FR-111 | M | M13 | Reconcile uncertain payouts before retrying | API-PAY-022 | UI-PAY-04, UI-PAY-05 | AC-111 AT-111 | done |  |
| FR-112 | M | M13 | Apply advances only once to accepted quantities and agreed charges | API-PAY-014 | UI-PAY-03, UI-PAY-05 | AC-112 AT-112 ; TS-051, TS-083, TS-084, TS-085, TS-086 | done |  |
| FR-113 | M | M14 | Allow reciprocal reviews only after a completed trade | API-RAT-005 | UI-RAT-01 | AC-113 AT-113 ; TS-053, TS-090 | done | Reviews cannot be edited after publishing. |
| FR-114 | M | M14 | Keep removed review evidence outside the public profile | API-RAT-006 | UI-RAT-01 | AC-114 AT-114 | done |  |
| FR-115 | M | M14 | Compute ratings only from eligible reviews | API-RAT-012 | UI-RAT-02 | AC-115 AT-115 ; TS-054 | done |  |
| FR-116 | M | M14 | Distinguish an unrated account from a zero score | API-RAT-013 | UI-RAT-02 | AC-116 AT-116 | done | No reviews: no rating. PATCH on a score always answers 409. |
| FR-117 | M | M14 | Accept reports of false availability, identity abuse or misleading prices | API-RAT-018 | UI-RAT-03 | AC-117 AT-117 ; TS-055 | done |  |
| FR-118 | M | M14 | Record action and outcome before closing a report | API-RAT-017 | UI-RAT-03 | AC-118 AT-118 | done | The reported party sees only closed cases with an action, without the reporter. |
| FR-119 | M | M14 | Accept an appeal against a marketplace restriction | API-RAT-024 | UI-RAT-04 | AC-119 AT-119 ; TS-056 | done |  |
| FR-120 | M | M14 | Require a reviewer independent from the initial decision | API-RAT-025 | UI-RAT-04 | AC-120 AT-120 | done |  |
| FR-121 | M | M15 | Link an authorized Telegram chat or in-app inbox by explicit consent | API-ALT-005 | UI-ALT-01 | AC-121 AT-121 ; TS-057 | done | Signed Mini App data, at most five minutes old. Without a bot token the channel answers 503 and alerts stay in the inbox. |
| FR-122 | M | M15 | Stop optional sends after withdrawal | API-ALT-006 | UI-ALT-01 | AC-122 AT-122 | done |  |
| FR-123 | M | M15 | Notify eligible buyers of a harvest window, date change or farmer readiness | API-ALT-011 | UI-ALT-02 | AC-123 AT-123 ; TS-058, TS-069, TS-091 | done |  |
| FR-124 | M | M15 | Record acknowledgment separately from message delivery | API-ALT-010 | UI-ALT-02 | AC-124 AT-124 | done |  |
| FR-125 | M | M15 | Use durable retries for transient notification failures | API-ALT-017 | UI-ALT-03 | AC-125 AT-125 ; TS-059, TS-091 | done | Retries after 1, 5, 30 and 120 minutes, five attempts at most. |
| FR-126 | M | M15 | Suppress stale sends when a newer revision supersedes the message | API-ALT-018 | UI-ALT-03 | AC-126 AT-126 | done |  |
| FR-127 | M | M15 | Issue short-lived action links scoped to a trade participant | API-ALT-024 | UI-ALT-04 | AC-127 AT-127 ; TS-060 | done | 15 minutes, named person only, token stored as a hash. Inline bot commands deferred. |
| FR-128 | M | M15 | Recheck duties on every chat-initiated command | API-ALT-025 | UI-ALT-04 | AC-128 AT-128 | done |  |
| FR-129 | M | M15 | Separate message receipt from signature and reservation | API-ALT-010 | UI-ALT-02 | AC-129 AT-129 | done |  |
| FR-130 | M | M16 | Distinguish forecast, committed, measured, accepted and paid quantities in reports | API-GOV-004 | UI-GOV-01 | AC-130 AT-130 ; TS-061, TS-093 | done | 22 SRS reports plus trade chain and journal, saved with their rows and cutoff. |
| FR-131 | M | M16 | Limit exports to authorized organizations and fields | API-GOV-003 | UI-GOV-01 | AC-131 AT-131 | done |  |
| FR-132 | M | M16 | Record each restricted approval and override without storing raw credentials | API-GOV-009 | UI-GOV-02 | AC-132 AT-132 ; TS-062 | done | Auditors and administrators read everything, others their own actions. No update or delete endpoint exists. |
| FR-133 | M | M16 | Prevent operational deletion of financial evidence | API-GOV-008 | UI-GOV-02 | AC-133 AT-133 | done |  |
| FR-134 | M | M16 | Authenticate and deduplicate partner events before changing trade state | API-GOV-013 | UI-GOV-03 | AC-134 AT-134 ; TS-063, TS-077, TS-089 | done | HMAC-signed with PAYMENT_WEBHOOK_SECRET. A bad signature is kept as UNVERIFIED and never replayed. |
| FR-135 | M | M16 | Detect payload conflicts under the same event key | API-GOV-012 | UI-GOV-03 | AC-135 AT-135 | done |  |
| FR-136 | M | M16 | Produce private Khmer-compatible CSV and PDF exports with reproducible cutoffs | API-GOV-017 | UI-GOV-04 | AC-136 AT-136 ; TS-064, TS-093 | done | Files end after 10 minutes and are checked on each download. |
| FR-137 | M | M16 | Recheck authority and expiry on retrieval | API-GOV-016 | UI-GOV-04 | AC-137 AT-137 | done |  |

## Conventions that apply to every module

- A stale `row_version` answers 412 `VERSION_CHANGED`. An ended session answers 401 `SESSION_EXPIRED` (section 18).
- Actions such as register, open, record, run, generate and upload are `POST /<resource>/<verb>`.
- Records that the SRS lists with a PATCH but also calls immutable (scores, counteroffers, order lines) answer 409.
- Own drafts of reviews, appeals, channels and chat links are edited with the create permission.
- One marketplace per installation, so there is no `tenant_id`. Organization checks are in the API. On PostgreSQL the requests of traders also run as role `kf_trader` with row-level security (12.3).
- The exchange rate has a source, a direction, a start and an optional end (LOC-06). When none is valid, riel amounts are hidden. Orders and agreements freeze the rate; accepting an agreement with an expired quote answers 409 `QUOTE_EXPIRED`.
- Khmer is the language until the person chooses another one. A user's saved language still wins after sign-in.

## Deferred

| Item | Reason |
|---|---|
| KHQR / bank connection | Needs a provider contract. Finance confirms each transfer, or the partner sends signed events. |
| SMS delivery of one-time codes | Needs an SMS gateway. |
| Telegram inline commands | The Mini App and chat links cover the same steps. |
| Package units (sack, crate) for quantities | Refused: their weight is not fixed. Kilograms and tonnes are accepted and the typed value is kept (LOC-05, `tests/test_srs_units.py`). |
| Map tiles on the public site | The supply map is drawn by the app, one circle per province, so it needs no map provider and no farm position. |
| Google Maps in the pin picker | Built, but never tried with a real key. Set `NEXT_PUBLIC_GOOGLE_MAPS_KEY` and rebuild. Without a key: current position of the phone, or typed numbers and a landmark. |
| Photos in offline field updates | A photo needs a connection. Add it with a correction later. |
| Offline work in the phone app | The phone app has no field updates. Use the console in the phone's browser. |
| Short-lived cached reads in Redis (12.3) | Market order and totals are reused for up to 15 seconds inside each web process instead (`MARKET_CACHE_SECONDS`). |

## Controls added on 22 December 2026

| SRS | What it does | Code | Test |
|---|---|---|---|
| 12.3 row-level security | A trader's database session sees only its own agreements, payment requests, payments, invoices, refunds, verifications and exact locations, and cannot change ledgers | `app/models/row_security.py`, switch `ROW_SECURITY` | `test_srs_controls.py` (PostgreSQL only) |
| 10.3.1 nightly reconciliation | Lots, lot places, supply pools, advances, balances and refunds are compared once a day. Each difference is kept once until someone explains it | `app/services/reconcile.py`, screen `/gov/reconciliations` | `test_srs_controls.py` |
| 10.4 retries | A deadlock or serialization failure is tried three times with the same key, then 503 `TRY_AGAIN` | `app/core/idempotency.py` | `test_srs_controls.py` |
| LOC-06 exchange rate | See Conventions | `app/services/fx.py`, `/settings/exchange-rates` | `test_srs_controls.py` |
| NFR-34 | Administrators hear about a chat message that failed for good, once a day per chat | `app/services/alerts.py` | `test_srs_controls.py` |
| Appendix L import | CSV files, trial run by default, quarantine file, signed control totals, safe to repeat | `app/tools/import_data.py` | `test_srs_controls.py` |
| 12.4 offline | Field updates wait on the device and are sent once. If the season changed meanwhile, the person decides. The public catalogue shows a saved copy with its time | `frontend-admin/src/lib/offline.ts`, `public/sw.js`, `frontend-web/src/lib/api.ts` | tried in a browser |
| NFR-03, SEC-19 map | One circle per province at its published centre | `/public/map`, `app/services/geo.py` | `test_srs_controls.py` |
| SEC-26, NFR-35 backups | Full backup once a day; every database change and new file within about a minute; encrypted and signed; a second place on another machine (`BACKUP_SECOND_DIR`). Recovery to the end or to a chosen moment. Changed files, a missing change file and non-empty targets are refused | `backup/`, `app/api/v1/system.py` | tried with Docker, `test_srs_remaining.py` |
| SEC-13 badges | A lot shows a certificate only after a reviewer approved the evidence, only if it was picked inside the period, always with the end date, and never after it. Also for the farm and crop only | `app/api/v1/certifications.py`, `app/services/badges.py`, screen `/far/certifications` | `test_srs_remaining.py` |
| SEC-23 clean-up | Sign-in history, ended sessions and read notifications, after periods an administrator sets. Off until then, because the SRS leaves the periods to the advisers. Records about an open dispute, disputed shortfall, complaint or appeal stay, and so do all records of the people in it. Trades, payments, files, audit log and operation keys are never deleted | `app/services/retention.py`, Settings | `test_srs_remaining.py` |
| 12.3 and 18 request limits | Counted in Redis for all web processes, 429 `RATE_LIMITED` with `Retry-After`. If Redis is away, each process counts for itself | `app/core/limits.py` | `test_srs_remaining.py` |

Without a connection, the console opens only on `https` or `localhost`, because browsers allow stored pages only there. On plain `http` an update is saved only while the page is already open.

## Non-functional and security criteria (AC-NFR-01 to 41, AC-SEC-01 to 28)

These 69 criteria name their own checks (load test, pilot, device matrix, restore drill, penetration test). Only the checks in the next table were tried, in a shorter form than the SRS asks for. The rest have **not** been run.

### Load check of 20 December 2026

100,004 listings on 100,002 farms, 500,002 lots and 2 million audit events, on one 8-core computer that also ran the load generator and other projects. Requests went straight to the backend (nginx limits requests per address). Figures are p95 after the first 20 seconds.

| Criterion | Limit | 700 sessions, 3 web processes, 75 s | 1,400 sessions, 5 web processes, 75 s |
|---|---|---|---|
| NFR-01 server errors | below 0.5% | 0 of 3,498 | 0 of 5,559 |
| NFR-02 search, first 20 listings | 1 s | 0.31 s | 8.0 s |
| NFR-04 hold | 1.5 s | 0.26 s | 7.8 s |
| NFR-05 progress update | 1 s | 0.25 s | 7.7 s |
| NFR-07 source trace (one step, not ten) | 2 s | 0.17 s | 6.4 s |
| NFR-09 search at double load | 3 s | | **not met**: 8.0 s |

- A session sends a request about every 15 seconds. The SRS gives no figure, so this is an assumption. All sessions shared four accounts.
- The SRS asks for 30 minutes (NFR-01) and 10 minutes (NFR-09). Repeat both on the real server.
- At double load every processor core was in use. NFR-09 is meant to be verified by adding API replicas; that was not tried.
- Before tuning, the same 700 sessions gave 32% errors. Search now keeps province and harvest window on the listing (`app/models/search_copy.py`), document numbers come from PostgreSQL sequences, and market-wide order and large totals are reused for up to 15 seconds (`MARKET_CACHE_SECONDS`). A search stops counting at 200 matches.

These figures were measured before row-level security was added. Repeat them on the real server.

An encrypted backup of the database and the uploaded files was restored on 22 December 2026 (see README).

| Covered by automated tests | Still to be proven before go-live |
|---|---|
| Organization isolation, bilateral access, mandates, driver access, independent review, sessions, operation keys, payment matching and replay, refunds under approval, upload checks, photo metadata, export expiry, audit immutability (SEC-01 to 05, 09, 11, 12, 14 to 16, 18 to 22, 27, 28) | Full-length load test and double load (NFR-01 to 09), uptime (NFR-10), restore and rollback drills (NFR-35 to 37, 39), device and accessibility matrix (NFR-18 to 25), native Khmer review (NFR-26), penetration test and HTTPS (SEC-24, 25) |

`REQUIRE_STAFF_MFA=true` is needed for SEC-08. It is off by default so that the demo accounts work.
