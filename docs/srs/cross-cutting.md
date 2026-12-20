# Cross-cutting requirements — ICT_BMC_KampuFarm_SRS_v1.0

## Roles

| Code | Role | Description |
|---|---|---|
| ADM | Platform administrator | Assigned duties in marketplace access, analytics and governance, reputation and case management. |
| FARM | Farmer | Assigned duties in farms and cooperative mandates, crop seasons and field updates, harvest forecasting and capacity, produce listings and discovery, farm purchase agreements, harvest lots and traceability, marketplace access, buyer demand and market prices, offers and competitive bidding, advance reservations and orders, grading and quantity acceptance, collection and delivery, deposits and final settlement, reputation and case management, harvest alerts and telegram, analytics and governance. |
| BUY | Buyer | Assigned duties in buyer demand and market prices, offers and competitive bidding, advance reservations and orders, harvest alerts and telegram, farms and cooperative mandates, crop seasons and field updates, harvest forecasting and capacity, produce listings and discovery, farm purchase agreements, harvest lots and traceability, grading and quantity acceptance, collection and delivery, deposits and final settlement, reputation and case management, analytics and governance. |
| INS | Quality inspector | Assigned duties in grading and quantity acceptance, farm purchase agreements, advance reservations and orders, harvest lots and traceability, collection and delivery. |
| DSP | Dispatcher | Assigned duties in collection and delivery, farms and cooperative mandates, advance reservations and orders, farm purchase agreements, harvest lots and traceability, grading and quantity acceptance. |
| FIN | Finance officer | Assigned duties in deposits and final settlement, farm purchase agreements, advance reservations and orders, grading and quantity acceptance, collection and delivery, analytics and governance. |
| MOD | Marketplace moderator | Assigned duties in reputation and case management, marketplace access, buyer demand and market prices, produce listings and discovery, grading and quantity acceptance, analytics and governance. |
| AUD | Marketplace auditor | Assigned duties in analytics and governance, deposits and final settlement, grading and quantity acceptance, farm purchase agreements. |
| SYS | Service worker | Assigned duties in harvest forecasting and capacity, buyer demand and market prices, offers and competitive bidding, advance reservations and orders, deposits and final settlement, harvest alerts and telegram, analytics and governance, reputation and case management. |
| COOP | Cooperative agent | Assigned duties in farms and cooperative mandates, crop seasons and field updates, harvest forecasting and capacity, produce listings and discovery, advance reservations and orders, offers and competitive bidding, farm purchase agreements, harvest lots and traceability, harvest alerts and telegram, analytics and governance. |
| DRV | Delivery driver | Assigned duties in collection and delivery, harvest lots and traceability. |

## Role-by-module permission matrix

| Role | IAM | FAR | CRP | HVT | MKT | SRC | NEG | RES | AGR | LOT | QLT | LOG | PAY | RAT | ALT | GOV |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Platform administrator | VCUM | — | — | — | — | — | — | — | — | — | — | — | — | V | — | V |
| Farmer | V | VCUM | VCUM | VCUM | VCUM | VM | VM | VM | VCUM | VCUM | V | VM | VM | VCM | VCM | V |
| Buyer | — | V | V | VM | VCM | VCUM | VCUM | VCUM | VCM | V | VCM | VM | VM | VCM | VCUM | V |
| Quality inspector | — | — | — | — | — | — | — | V | V | VM | VCUM | V | — | — | — | — |
| Dispatcher | — | V | — | — | — | — | — | V | V | VM | V | VCUM | — | — | — | — |
| Finance officer | — | — | — | — | — | — | — | V | V | — | V | V | VCUM | — | — | VM |
| Marketplace moderator | VM | — | — | — | VM | VM | — | — | — | — | VM | — | — | VCUM | — | V |
| Marketplace auditor | — | — | — | — | — | — | — | — | V | — | V | — | V | — | — | VCUM |
| Service worker | — | — | — | VM | — | VM | VM | VM | — | — | — | — | VM | VM | VM | VM |
| Cooperative agent | — | VCM | VCM | VCM | VCM | — | VM | VM | VCM | VCM | — | — | — | — | VCM | V |
| Delivery driver | — | — | — | — | — | — | — | — | — | V | — | VM | — | — | — | — |

## Non-functional requirements

| NFR ID | Category | Attribute | Measurable Requirement Specification |
|---|---|---|---|
| NFR-01 | Performance | Concurrent users | Proposed pilot with 500 buyers, 150 growers and 50 operational sessions for 30 minutes. Unexpected server errors below 0.5%. |
| NFR-02 | Performance | Large dataset handling | On 100,000 farms, 500,000 seasonal lots and two million events, return the first 20 eligible crop listings within 1 second p95. |
| NFR-03 | Performance | Map search | Render first 50 generalized pins within 2 seconds p95 after map initialization. |
| NFR-04 | Performance | Reservation | Confirm a valid single-pool hold within 1.5 seconds p95 excluding external payment. |
| NFR-05 | Performance | Field save | Persist a text-only progress update within 1 second p95. |
| NFR-06 | Performance | Alert latency | Queue 95% of readiness alerts within 30 seconds of committed confirmation. |
| NFR-07 | Performance | Ledger lookup | Return an authorized ten-hop source trace within 2 seconds p95. |
| NFR-08 | Performance | Settlement | Reflect a verified bank result within 3 seconds p95 of the authoritative response. |
| NFR-09 | Scalability | Regional demand | At double pilot load for ten minutes keep p95 listing search below 3 seconds. |
| NFR-10 | Availability | Marketplace uptime | Proposed monthly availability of 99.9% for search and trading measured by one-minute probes including maintenance. |
| NFR-11 | Availability | Bot outage | During a 15-minute Telegram outage retain all 100 test notifications in the authorized inbox. |
| NFR-12 | Reliability | Capacity race | Across 100 concurrent requests for the last 500 kg minimum permit exactly one reservation. |
| NFR-13 | Reliability | Deadline processing | Release eligible expired holds within 60 seconds while enforcing expiry immediately on every command. |
| NFR-14 | Reliability | Late payments | Create one reconciliation case in every simulated transfer-after-expiry test. |
| NFR-15 | Reliability | Replay | Replaying 500 provider events produces zero extra allocations or refunds. |
| NFR-16 | Reliability | Load reconciliation | Recover every unconfirmed consignment to its last known custodian after restart. |
| NFR-17 | Reliability | Weak signal | Recover 50 interrupted forecast saves by key without losing accepted edits or duplicating updates. |
| NFR-18 | Usability | Rural connectivity | Display actionable saved listings within 5 seconds p75 at 1 Mbps down, 256 kbps up and 300 ms latency. |
| NFR-19 | Usability | Farmer tasks | Nine of ten pilot users can update a saved harvest date in under 90 seconds without re-entering profile details. |
| NFR-20 | Usability | Small displays | At 360 CSS pixels the quantity, unit, currency and commitment action remain visible without horizontal scrolling. |
| NFR-21 | Accessibility | Controls | Provide at least 44 by 44 CSS pixel primary touch targets for field data entry. |
| NFR-22 | Accessibility | Status | All readiness, grade and payment states have explicit text independent of color. |
| NFR-23 | Accessibility | Keyboard | Complete search, offer review and agreement acceptance by keyboard only. |
| NFR-24 | Compatibility | Mobile | Complete the reference trade on the approved 2 GB Android device, mobile browser and Telegram WebView. |
| NFR-25 | Compatibility | Scanning | Read all 100 printed pilot lot codes using the supported camera devices. |
| NFR-26 | Localization | Khmer | Native reviewers verify 50 crop names, agreements, invoices and messages with zero clipped Khmer clusters. |
| NFR-27 | Localization | Currency | All KHR and USD examples reconcile exactly to configured minor units. |
| NFR-28 | Localization | Time | All local midnight and deadline cases produce the same decision across devices with one-hour clock drift. |
| NFR-29 | Data | Mass balance | Reconcile every measured lot to six decimal places including splitting and returned quantities. |
| NFR-30 | Data | Historical accuracy | Preserve all agreement digests, prior acceptance references and monetary snapshots across upgrade rehearsal. |
| NFR-31 | Data | Market reporting | Reject all benchmark test samples with unapproved grade, date, currency or unit conversion. |
| NFR-32 | Operability | Reconciliation | Notify finance within two minutes of an unmatched verified payment reaching its review queue. |
| NFR-33 | Operability | Stale forecasts | Flag all unconfirmed open windows on a daily job and retain the last producer review time. |
| NFR-34 | Operability | Queue health | Alert operations within five minutes when a notification task exceeds its retry budget. |
| NFR-35 | Backup | Recovery point | Proposed database recovery point within five minutes of simulated site loss with separate bank reconciliation. |
| NFR-36 | Backup | Recovery time | Proposed controlled trading restoration within 60 minutes of declaration in quarterly drills. |
| NFR-37 | Backup | Evidence restore | Restore and verify checksums for 30 random signed agreements and inspection files every month. |
| NFR-38 | Maintainability | Contracts | Pass all enabled bank, mapping and notification adapter fixtures before each release. |
| NFR-39 | Maintainability | Rollback | Demonstrate a compatible application rollback within 15 minutes without losing in-flight keys. |
| NFR-40 | Deployment | Hosting profiles | Deploy cloud and on-premises pilot profiles from pinned images with zero embedded credentials. |
| NFR-41 | Supportability | Trace search | Resolve a sampled failed trade to the responsible event within five minutes without exposing contact text. |

## Security requirements

| SEC ID | Category | Attribute | Measurable Requirement Specification |
|---|---|---|---|
| SEC-01 | Authorization | Organization isolation | Block every unauthorized cross-organization read, write and file request in the negative suite. |
| SEC-02 | Authorization | Bilateral trade | Limit shared agreement records to named parties, assigned duties and explicitly reviewed support windows. |
| SEC-03 | Authorization | Cooperatives | Recheck farm, crop, quantity, date and remaining delegation on every assisted sale. |
| SEC-04 | Authorization | Driver | Deny exact farm directions after delivery closure or reassignment on the next request. |
| SEC-05 | Authorization | Independent review | Reject self-approval of refunds, verification evidence and dispute outcomes. |
| SEC-06 | Authentication | Phone challenge | Expire codes at 180 seconds and lock after five failed attempts under the pilot policy. |
| SEC-07 | Authentication | Telegram launch | Reject modified or stale launch evidence before issuing a platform session. |
| SEC-08 | Authentication | Privileged access | Require multifactor authentication for all moderation, finance and platform administration sessions. |
| SEC-09 | Authentication | Session removal | Invalidate sessions at suspension and check active grants before each sensitive command. |
| SEC-10 | Authentication | Worker identities | Deny interactive login and human acceptance actions to background service principals. |
| SEC-11 | Integrity | Agreement evidence | Recompute the accepted document digest before activation and fail on any difference. |
| SEC-12 | Integrity | Operation keys | Reject a changed request body under an existing scoped operation key. |
| SEC-13 | Integrity | Source claims | Restrict lot certification badges to reviewed evidence with a visible validity date. |
| SEC-14 | Integrity | Uploads | Reject unsupported content and oversized inputs before public image processing. |
| SEC-15 | Payment | Callback authenticity | Reject unauthenticated provider events and require authoritative confirmation before applying funds. |
| SEC-16 | Payment | Exact match | Quarantine receiver, amount, currency and transfer-reference mismatches with no fulfillment effect. |
| SEC-17 | Payment | Sensitive data | Require zero raw PINs, payment credentials, OTPs or secret keys in logs, exports and customer clients. |
| SEC-18 | Payment | Protected payouts | Recheck refundable capacity and approval under lock on every payout. |
| SEC-19 | Privacy | Public maps | Inspect every public map projection for zero private pins and unapproved contact fields. |
| SEC-20 | Privacy | Images | Remove location metadata from all derivative public field images. |
| SEC-21 | Privacy | Recipients | Suppress pending optional messages on permission withdrawal before the next dispatch. |
| SEC-22 | Privacy | Evidence expiry | Deny private export access at ten minutes or immediately on role loss. |
| SEC-23 | Privacy | Legal holds | Exclude every active dispute record from ordinary retention cleanup. |
| SEC-24 | Storage | Transport | Reject unencrypted public access to all account, trade and evidence endpoints. |
| SEC-25 | Storage | Secrets | Demonstrate revocation of a retired provider credential during a rotation drill. |
| SEC-26 | Storage | Backups | Encrypt backups and deny direct retrieval to ordinary marketplace users. |
| SEC-27 | Auditability | History | Deny ordinary update and delete grants on evidence ledgers and audit events. |
| SEC-28 | Auditability | Coverage | Capture actor, organization, time, source revision, operation reference and outcome on each privileged action. |

## Error handling

| HTTP | Code | Recovery |
|---|---|---|
| 401 | SESSION_EXPIRED | Reauthenticate and reload current state. |
| 403 | MANDATE_INVALID | Route to the owner. Do not retry as agent. |
| 404 | RESOURCE_UNAVAILABLE | Show a neutral unavailable message for inaccessible IDs. |
| 409 | CAPACITY_CHANGED | Reload availability and offer an editable quantity. |
| 410 | HOLD_EXPIRED | Request a fresh claim. Preserve incoming payment evidence separately. |
| 412 | VERSION_CHANGED | Compare versions before reapplying edits. |
| 422 | MASS_IMBALANCE | Highlight inconsistent weights and block posting. |
| 429 | RATE_LIMITED | Respect Retry-After. |
| 503 | PARTNER_UNAVAILABLE | Show pending status and provide operation lookup. |

## Status transitions (all)

| Document table | Module | Allowed transitions |
|---|---|---|
| verifications | M01 Marketplace access | draft → submitted → approved; submitted → rejected; approved → expired |
| seasons | M03 Crop seasons and field updates | open → harvesting → closed |
| forecasts | M04 Harvest forecasting and capacity | draft → published → superseded; published → withdrawn |
| shortfalls | M04 Harvest forecasting and capacity | open → proposed → resolved; proposed → disputed → resolved |
| listings | M05 Produce listings and discovery | draft → published → paused → published; published → closed; published → expired |
| requests | M06 Buyer demand and market prices | draft → published → closed |
| offers | M07 Offers and competitive bidding | draft → submitted → accepted; submitted → declined; submitted → expired |
| auctions | M07 Offers and competitive bidding | open → closed → awarded; closed → unfilled |
| reservations | M08 Advance reservations and orders | held → confirmed → converted; held → expired; held → released; confirmed → released |
| orders | M08 Advance reservations and orders | placed → confirmed → allocated → delivered → settled → completed; placed → cancelled; confirmed → cancelled; delivered → disputed → settled |
| agreements | M09 Farm purchase agreements | draft → submitted → signed → active → fulfilled; active → cancelled; signed → expired |
| amendments | M09 Farm purchase agreements | draft → submitted → approved; submitted → declined |
| inspections | M11 Grading and quantity acceptance | open → submitted → finalized |
| disputes | M11 Grading and quantity acceptance | open → reviewing → resolved |
| shipments | M12 Collection and delivery | planned → dispatched → delivered; dispatched → failed → dispatched; failed → returned |
| intents | M13 Deposits and final settlement | pending → verified → applied; pending → expired; expired → review; pending → failed |
| invoices | M13 Deposits and final settlement | draft → issued → settled; issued → adjusted → settled |
| refunds | M13 Deposits and final settlement | requested → approved → submitted → paid; submitted → uncertain → paid; uncertain → failed |
| complaints | M14 Reputation and case management | open → reviewing → closed |
| appeals | M14 Reputation and case management | draft → submitted → decided |

## Report logic

| Report ID | Formulas and logic | Source tables | Permission | Grouping and totals | Currency treatment |
|---|---|---|---|---|---|
| RPT-01 | Count approved active sellers once per organization. Keep farm and seller counts separate. | farms, organizations, verifications | far.farms:V | By organization and listed dimensions | Separate monetary columns by currency; display quantities in their base units. |
| RPT-02 | Sum active registered areas by season and flag overlapping plot periods for review. | seasons, plots, crops | crp.seasons:V | By organization and listed dimensions | Separate monetary columns by currency; display quantities in their base units. |
| RPT-03 | Use only latest approved forecast per season and show projected windows separately from confirmed readiness. | forecasts, seasons, readiness | hvt.forecasts:V | By organization and listed dimensions | Separate monetary columns by currency; display quantities in their base units. |
| RPT-04 | Compare the frozen 30-day baseline to measured harvest for closed seasons. Report absolute difference divided by baseline. Exclude zero and unavailable baselines. | forecasts, lots | hvt.forecasts:V | By organization and listed dimensions | Separate monetary columns by currency; display quantities in their base units. |
| RPT-05 | Compute current released cap less exclusive held, committed, consumed and blocked quantities once per pool. | supply_pools, reservations | hvt.supply_pools:V | By organization and listed dimensions | Separate monetary columns by currency; display quantities in their base units. |
| RPT-06 | Group outstanding affected quantities by revised due date. Count each open case once. | shortfalls, agreements | hvt.shortfalls:V | By organization and listed dimensions | Separate monetary columns by currency; display quantities in their base units. |
| RPT-07 | Divide listings with a confirmed reservation by published listings in the cohort. Show unavailable for zero denominator. | listings, reservations | mkt.listings:V | By organization and listed dimensions | Separate monetary columns by currency; display quantities in their base units. |
| RPT-08 | Subtract accepted linked quantities from buyer requests. Do not treat suggestions as orders. | requests, matches, offers | src.requests:V | By organization and listed dimensions | Separate monetary columns by currency; display quantities in their base units. |
| RPT-09 | Median of approved comparable observations with distinct reviewed sources and comparable units. | price_samples, price_bulletins | src.price_samples:V | By organization and listed dimensions | Separate monetary columns by currency; display quantities in their base units. |
| RPT-10 | Reconstruct ranking at close using eligible bid value and tie rules. Restrict identities to authorized review. | auctions, bids | neg.auctions:V | By organization and listed dimensions | Separate monetary columns by currency; display quantities in their base units. |
| RPT-11 | List active holds with positive seconds remaining up to the selected threshold. | reservations, supply_pools | res.reservations:V | By organization and listed dimensions | Separate monetary columns by currency; display quantities in their base units. |
| RPT-12 | Show original terms, approved changes and currently due installments, excluding superseded copies from totals. | agreements, amendments, schedules | agr.agreements:V | By organization and listed dimensions | Separate monetary columns by currency; display quantities in their base units. |
| RPT-13 | Sum signed stock movements and reconcile splits, custody and return locations with measured net. | lots, movements, lot_links | lot.lots:V | By organization and listed dimensions | Separate monetary columns by currency; display quantities in their base units. |
| RPT-14 | Divide accepted quantity by presented mass for finalized decisions only. Do not average unweighted percentages. | decisions, inspections | qlt.decisions:V | By organization and listed dimensions | Separate monetary columns by currency; display quantities in their base units. |
| RPT-15 | Show open quantities and held value by review owner. Mask evidence from unauthorized parties. | disputes, decisions | qlt.disputes:V | By organization and listed dimensions | Separate monetary columns by currency; display quantities in their base units. |
| RPT-16 | Count verified arrivals by end of contracted window divided by completed arrivals. List failed attempts separately. | shipments, schedules, proofs | log.shipments:V | By organization and listed dimensions | Separate monetary columns by currency; display quantities in their base units. |
| RPT-17 | Confirmed advances less applied and refunded amounts by currency. Age open balances from confirmation. | payments, orders, invoices | pay.payments:V | By organization and listed dimensions | Separate monetary columns by currency; display quantities in their base units. |
| RPT-18 | Match verified transfers to intended receiver, amount, currency and unique reference. Flag uncertain payouts separately. | intents, payments, refunds | pay.intents:V | By organization and listed dimensions | Separate monetary columns by currency; display quantities in their base units. |
| RPT-19 | Sum accepted net merchandise excluding pass-through freight, tax and unapplied advances. Record paid and outstanding separately. | invoices, payments, orders | pay.invoices:V | By organization and listed dimensions | Separate monetary columns by currency; display quantities in their base units. |
| RPT-20 | Count eligible reviews and show average plus sample size. Exclude moderated entries. | reviews, scores | rat.reviews:V | By organization and listed dimensions | Separate monetary columns by currency; display quantities in their base units. |
| RPT-21 | Divide explicitly acknowledged logical alerts by eligible logical alerts. Report transport outcomes separately. | notifications, deliveries | alt.notifications:V | By organization and listed dimensions | Separate monetary columns by currency; display quantities in their base units. |
| RPT-22 | Compare distinct forecast pools with open compatible demand per province and crop week. Keep measured and projected quantities separate. | reports, supply_pools, requests | gov.reports:V | By organization and listed dimensions | Separate monetary columns by currency; display quantities in their base units. |

## Navigation groups

| Navigation group | Screens |
|---|---|
| Marketplace access > Users | Marketplace access > Users (UI-IAM-01) |
| Marketplace access > Organizations | Marketplace access > Organizations (UI-IAM-02) |
| Marketplace access > Memberships | Marketplace access > Memberships (UI-IAM-03) |
| Marketplace access > Verifications | Marketplace access > Verifications (UI-IAM-04) |
| Farms and cooperative mandates > Farms | Farms and cooperative mandates > Farms (UI-FAR-01) |
| Farms and cooperative mandates > Plots | Farms and cooperative mandates > Plots (UI-FAR-02) |
| Farms and cooperative mandates > Locations | Farms and cooperative mandates > Locations (UI-FAR-03) |
| Farms and cooperative mandates > Mandates | Farms and cooperative mandates > Mandates (UI-FAR-04) |
| Crop seasons and field updates > Crops | Crop seasons and field updates > Crops (UI-CRP-01) |
| Crop seasons and field updates > Seasons | Crop seasons and field updates > Seasons (UI-CRP-02) |
| Crop seasons and field updates > Observations | Crop seasons and field updates > Observations (UI-CRP-03) |
| Crop seasons and field updates > Milestones | Crop seasons and field updates > Milestones (UI-CRP-04) |
| Harvest forecasting and capacity > Forecasts | Harvest forecasting and capacity > Forecasts (UI-HVT-01) |
| Harvest forecasting and capacity > Supply pools | Harvest forecasting and capacity > Supply pools (UI-HVT-02) |
| Harvest forecasting and capacity > Shortfalls | Harvest forecasting and capacity > Shortfalls (UI-HVT-03) |
| Harvest forecasting and capacity > Readiness | Harvest forecasting and capacity > Readiness (UI-HVT-04) |
| Produce listings and discovery > Listings | Produce listings and discovery > Listings (UI-MKT-01) |
| Produce listings and discovery > Listing media | Produce listings and discovery > Listing media (UI-MKT-02) |
| Produce listings and discovery > Searches | Produce listings and discovery > Searches (UI-MKT-03) |
| Produce listings and discovery > Watchlists | Produce listings and discovery > Watchlists (UI-MKT-04) |
| Buyer demand and market prices > Requests | Buyer demand and market prices > Requests (UI-SRC-01) |
| Buyer demand and market prices > Matches | Buyer demand and market prices > Matches (UI-SRC-02) |
| Buyer demand and market prices > Price samples | Buyer demand and market prices > Price samples (UI-SRC-03) |
| Buyer demand and market prices > Price bulletins | Buyer demand and market prices > Price bulletins (UI-SRC-04) |
| Offers and competitive bidding > Offers | Offers and competitive bidding > Offers (UI-NEG-01) |
| Offers and competitive bidding > Counters | Offers and competitive bidding > Counters (UI-NEG-02) |
| Offers and competitive bidding > Auctions | Offers and competitive bidding > Auctions (UI-NEG-03) |
| Offers and competitive bidding > Bids | Offers and competitive bidding > Bids (UI-NEG-04) |
| Advance reservations and orders > Reservations | Advance reservations and orders > Reservations (UI-RES-01) |
| Advance reservations and orders > Orders | Advance reservations and orders > Orders (UI-RES-02) |
| Advance reservations and orders > Order lines | Advance reservations and orders > Order lines (UI-RES-03) |
| Advance reservations and orders > Allocations | Advance reservations and orders > Allocations (UI-RES-04) |
| Farm purchase agreements > Agreements | Farm purchase agreements > Agreements (UI-AGR-01) |
| Farm purchase agreements > Acceptances | Farm purchase agreements > Acceptances (UI-AGR-02) |
| Farm purchase agreements > Amendments | Farm purchase agreements > Amendments (UI-AGR-03) |
| Farm purchase agreements > Schedules | Farm purchase agreements > Schedules (UI-AGR-04) |
| Harvest lots and traceability > Lots | Harvest lots and traceability > Lots (UI-LOT-01) |
| Harvest lots and traceability > Weighings | Harvest lots and traceability > Weighings (UI-LOT-02) |
| Harvest lots and traceability > Movements | Harvest lots and traceability > Movements (UI-LOT-03) |
| Harvest lots and traceability > Lot links | Harvest lots and traceability > Lot links (UI-LOT-04) |
| Grading and quantity acceptance > Inspections | Grading and quantity acceptance > Inspections (UI-QLT-01) |
| Grading and quantity acceptance > Findings | Grading and quantity acceptance > Findings (UI-QLT-02) |
| Grading and quantity acceptance > Decisions | Grading and quantity acceptance > Decisions (UI-QLT-03) |
| Grading and quantity acceptance > Disputes | Grading and quantity acceptance > Disputes (UI-QLT-04) |
| Collection and delivery > Shipments | Collection and delivery > Shipments (UI-LOG-01) |
| Collection and delivery > Cargo | Collection and delivery > Cargo (UI-LOG-02) |
| Collection and delivery > Handoffs | Collection and delivery > Handoffs (UI-LOG-03) |
| Collection and delivery > Proofs | Collection and delivery > Proofs (UI-LOG-04) |
| Deposits and final settlement > Intents | Deposits and final settlement > Intents (UI-PAY-01) |
| Deposits and final settlement > Payments | Deposits and final settlement > Payments (UI-PAY-02) |
| Deposits and final settlement > Invoices | Deposits and final settlement > Invoices (UI-PAY-03) |
| Deposits and final settlement > Refunds | Deposits and final settlement > Refunds (UI-PAY-04) |
| Reputation and case management > Reviews | Reputation and case management > Reviews (UI-RAT-01) |
| Reputation and case management > Scores | Reputation and case management > Scores (UI-RAT-02) |
| Reputation and case management > Complaints | Reputation and case management > Complaints (UI-RAT-03) |
| Reputation and case management > Appeals | Reputation and case management > Appeals (UI-RAT-04) |
| Harvest alerts and Telegram > Subscriptions | Harvest alerts and Telegram > Subscriptions (UI-ALT-01) |
| Harvest alerts and Telegram > Notifications | Harvest alerts and Telegram > Notifications (UI-ALT-02) |
| Harvest alerts and Telegram > Deliveries | Harvest alerts and Telegram > Deliveries (UI-ALT-03) |
| Harvest alerts and Telegram > Chat links | Harvest alerts and Telegram > Chat links (UI-ALT-04) |
| Analytics and governance > Reports | Analytics and governance > Reports (UI-GOV-01) |
| Analytics and governance > Audits | Analytics and governance > Audits (UI-GOV-02) |
| Analytics and governance > Events | Analytics and governance > Events (UI-GOV-03) |
| Analytics and governance > Exports | Analytics and governance > Exports (UI-GOV-04) |
| Login | Login (UI-AUT-01) |
| Harvest forecasting and capacity > Harvest calendar | Harvest forecasting and capacity > Harvest calendar (UI-HVT-05) |
| Produce listings and discovery > Buyer discovery | Produce listings and discovery > Buyer discovery (UI-MKT-05) |
| Advance reservations and orders > Commitment review | Advance reservations and orders > Commitment review (UI-RES-05) |
| Farm purchase agreements > Agreement history | Farm purchase agreements > Agreement history (UI-AGR-05) |
| Harvest lots and traceability > Trace a consignment | Harvest lots and traceability > Trace a consignment (UI-LOT-05) |
| Deposits and final settlement > Trade reconciliation | Deposits and final settlement > Trade reconciliation (UI-PAY-05) |

## Screen inventory / sitemap

| Screen ID | Module | Sidebar path | Route |
|---|---|---|---|
| UI-IAM-01 | M01 Marketplace access | Marketplace access > Users | /iam/users |
| UI-IAM-02 | M01 Marketplace access | Marketplace access > Organizations | /iam/organizations |
| UI-IAM-03 | M01 Marketplace access | Marketplace access > Memberships | /iam/memberships |
| UI-IAM-04 | M01 Marketplace access | Marketplace access > Verifications | /iam/verifications |
| UI-FAR-01 | M02 Farms and cooperative mandates | Farms and cooperative mandates > Farms | /far/farms |
| UI-FAR-02 | M02 Farms and cooperative mandates | Farms and cooperative mandates > Plots | /far/plots |
| UI-FAR-03 | M02 Farms and cooperative mandates | Farms and cooperative mandates > Locations | /far/locations |
| UI-FAR-04 | M02 Farms and cooperative mandates | Farms and cooperative mandates > Mandates | /far/mandates |
| UI-CRP-01 | M03 Crop seasons and field updates | Crop seasons and field updates > Crops | /crp/crops |
| UI-CRP-02 | M03 Crop seasons and field updates | Crop seasons and field updates > Seasons | /crp/seasons |
| UI-CRP-03 | M03 Crop seasons and field updates | Crop seasons and field updates > Observations | /crp/observations |
| UI-CRP-04 | M03 Crop seasons and field updates | Crop seasons and field updates > Milestones | /crp/milestones |
| UI-HVT-01 | M04 Harvest forecasting and capacity | Harvest forecasting and capacity > Forecasts | /hvt/forecasts |
| UI-HVT-02 | M04 Harvest forecasting and capacity | Harvest forecasting and capacity > Supply pools | /hvt/supply-pools |
| UI-HVT-03 | M04 Harvest forecasting and capacity | Harvest forecasting and capacity > Shortfalls | /hvt/shortfalls |
| UI-HVT-04 | M04 Harvest forecasting and capacity | Harvest forecasting and capacity > Readiness | /hvt/readiness |
| UI-MKT-01 | M05 Produce listings and discovery | Produce listings and discovery > Listings | /mkt/listings |
| UI-MKT-02 | M05 Produce listings and discovery | Produce listings and discovery > Listing media | /mkt/listing-media |
| UI-MKT-03 | M05 Produce listings and discovery | Produce listings and discovery > Searches | /mkt/searches |
| UI-MKT-04 | M05 Produce listings and discovery | Produce listings and discovery > Watchlists | /mkt/watchlists |
| UI-SRC-01 | M06 Buyer demand and market prices | Buyer demand and market prices > Requests | /src/requests |
| UI-SRC-02 | M06 Buyer demand and market prices | Buyer demand and market prices > Matches | /src/matches |
| UI-SRC-03 | M06 Buyer demand and market prices | Buyer demand and market prices > Price samples | /src/price-samples |
| UI-SRC-04 | M06 Buyer demand and market prices | Buyer demand and market prices > Price bulletins | /src/price-bulletins |
| UI-NEG-01 | M07 Offers and competitive bidding | Offers and competitive bidding > Offers | /neg/offers |
| UI-NEG-02 | M07 Offers and competitive bidding | Offers and competitive bidding > Counters | /neg/counters |
| UI-NEG-03 | M07 Offers and competitive bidding | Offers and competitive bidding > Auctions | /neg/auctions |
| UI-NEG-04 | M07 Offers and competitive bidding | Offers and competitive bidding > Bids | /neg/bids |
| UI-RES-01 | M08 Advance reservations and orders | Advance reservations and orders > Reservations | /res/reservations |
| UI-RES-02 | M08 Advance reservations and orders | Advance reservations and orders > Orders | /res/orders |
| UI-RES-03 | M08 Advance reservations and orders | Advance reservations and orders > Order lines | /res/order-lines |
| UI-RES-04 | M08 Advance reservations and orders | Advance reservations and orders > Allocations | /res/allocations |
| UI-AGR-01 | M09 Farm purchase agreements | Farm purchase agreements > Agreements | /agr/agreements |
| UI-AGR-02 | M09 Farm purchase agreements | Farm purchase agreements > Acceptances | /agr/acceptances |
| UI-AGR-03 | M09 Farm purchase agreements | Farm purchase agreements > Amendments | /agr/amendments |
| UI-AGR-04 | M09 Farm purchase agreements | Farm purchase agreements > Schedules | /agr/schedules |
| UI-LOT-01 | M10 Harvest lots and traceability | Harvest lots and traceability > Lots | /lot/lots |
| UI-LOT-02 | M10 Harvest lots and traceability | Harvest lots and traceability > Weighings | /lot/weighings |
| UI-LOT-03 | M10 Harvest lots and traceability | Harvest lots and traceability > Movements | /lot/movements |
| UI-LOT-04 | M10 Harvest lots and traceability | Harvest lots and traceability > Lot links | /lot/lot-links |
| UI-QLT-01 | M11 Grading and quantity acceptance | Grading and quantity acceptance > Inspections | /qlt/inspections |
| UI-QLT-02 | M11 Grading and quantity acceptance | Grading and quantity acceptance > Findings | /qlt/findings |
| UI-QLT-03 | M11 Grading and quantity acceptance | Grading and quantity acceptance > Decisions | /qlt/decisions |
| UI-QLT-04 | M11 Grading and quantity acceptance | Grading and quantity acceptance > Disputes | /qlt/disputes |
| UI-LOG-01 | M12 Collection and delivery | Collection and delivery > Shipments | /log/shipments |
| UI-LOG-02 | M12 Collection and delivery | Collection and delivery > Cargo | /log/cargo |
| UI-LOG-03 | M12 Collection and delivery | Collection and delivery > Handoffs | /log/handoffs |
| UI-LOG-04 | M12 Collection and delivery | Collection and delivery > Proofs | /log/proofs |
| UI-PAY-01 | M13 Deposits and final settlement | Deposits and final settlement > Intents | /pay/intents |
| UI-PAY-02 | M13 Deposits and final settlement | Deposits and final settlement > Payments | /pay/payments |
| UI-PAY-03 | M13 Deposits and final settlement | Deposits and final settlement > Invoices | /pay/invoices |
| UI-PAY-04 | M13 Deposits and final settlement | Deposits and final settlement > Refunds | /pay/refunds |
| UI-RAT-01 | M14 Reputation and case management | Reputation and case management > Reviews | /rat/reviews |
| UI-RAT-02 | M14 Reputation and case management | Reputation and case management > Scores | /rat/scores |
| UI-RAT-03 | M14 Reputation and case management | Reputation and case management > Complaints | /rat/complaints |
| UI-RAT-04 | M14 Reputation and case management | Reputation and case management > Appeals | /rat/appeals |
| UI-ALT-01 | M15 Harvest alerts and Telegram | Harvest alerts and Telegram > Subscriptions | /alt/subscriptions |
| UI-ALT-02 | M15 Harvest alerts and Telegram | Harvest alerts and Telegram > Notifications | /alt/notifications |
| UI-ALT-03 | M15 Harvest alerts and Telegram | Harvest alerts and Telegram > Deliveries | /alt/deliveries |
| UI-ALT-04 | M15 Harvest alerts and Telegram | Harvest alerts and Telegram > Chat links | /alt/chat-links |
| UI-GOV-01 | M16 Analytics and governance | Analytics and governance > Reports | /gov/reports |
| UI-GOV-02 | M16 Analytics and governance | Analytics and governance > Audits | /gov/audits |
| UI-GOV-03 | M16 Analytics and governance | Analytics and governance > Events | /gov/events |
| UI-GOV-04 | M16 Analytics and governance | Analytics and governance > Exports | /gov/exports |
| UI-AUT-01 | M01 Marketplace access | Login | /login |
| UI-HVT-05 | M04 Harvest forecasting and capacity | Harvest forecasting and capacity > Harvest calendar | /hvt/workspace |
| UI-MKT-05 | M05 Produce listings and discovery | Produce listings and discovery > Buyer discovery | /mkt/workspace |
| UI-RES-05 | M08 Advance reservations and orders | Advance reservations and orders > Commitment review | /res/workspace |
| UI-AGR-05 | M09 Farm purchase agreements | Farm purchase agreements > Agreement history | /agr/workspace |
| UI-LOT-05 | M10 Harvest lots and traceability | Harvest lots and traceability > Trace a consignment | /lot/workspace |
| UI-PAY-05 | M13 Deposits and final settlement | Deposits and final settlement > Trade reconciliation | /pay/workspace |

## Workflows

### 13.1 WF-01 Trade a future mango harvest
| Element | Specification |
|---|---|
| Actors | Farmer, buyer, inspector, dispatcher, finance |
| Preconditions | Verified producer and authorized buyer |
| Trigger | Sok Lina expects 10,000 kg in January |
| Main flow | (1) Publish forecast and 9,000 kg capacity (2) Match buyer watch (3) Reserve 2,000 kg (4) Accept terms and verify USD 200 (5) Amend by consent to 1,800 kg (6) Confirm readiness and allocate LOT17 (7) Deliver and accept 1,700 kg (8) Apply deposit and collect USD 680 (9) Close and review |
| Alternative flows | (A1) Pickup removes the agreed freight if both parties accept revised terms |
| Exceptions | (E1) A disputed quantity cannot enter the final payable amount |
| Document statuses | forecasts: draft → published → superseded; published → withdrawn; listings: draft → published → paused → published; published → closed; published → expired; reservations: held → confirmed → converted; held → expired; held → released; confirmed → released; agreements: draft → submitted → signed → active → fulfilled; active → cancelled; signed → expired; invoices: draft → issued → settled; issued → adjusted → settled |
| Approval gates | A disputed quantity cannot enter the final payable amount |
| Database changes | forecasts, listings, reservations, agreements, payments, lots, decisions, invoices |
| Operational and financial effect | One traceable order with USD 850 produce and USD 30 freight |
| Related functional requirements | FR-025, FR-035, FR-043, FR-061, FR-069, FR-070, FR-079, FR-092, FR-106, FR-108, FR-112 |
| Audit requirements | Retain the source document, organization, user, decision time and operation key for each transition. |
| Acceptance criteria | One traceable order with USD 850 produce and USD 30 freight. A disputed quantity cannot enter the final payable amount. |

### 13.2 WF-02 Verify a grower
| Element | Specification |
|---|---|
| Actors | Farmer and independent reviewer |
| Preconditions | Phone or Telegram access |
| Trigger | A producer requests publication |
| Main flow | (1) Verify identity (2) Register seller organization (3) Submit private evidence (4) Review conflicts (5) Record approval (6) Enable publication |
| Alternative flows | (A1) An authorized agent assists using a named account |
| Exceptions | (E1) A rejected applicant cannot display verified status |
| Document statuses | verifications: draft → submitted → approved; submitted → rejected; approved → expired |
| Approval gates | A rejected applicant cannot display verified status |
| Database changes | users, organizations, verifications, farms |
| Operational and financial effect | Public profile contains only approved attributes |
| Related functional requirements | FR-001, FR-003, FR-007, FR-009 |
| Audit requirements | Retain the source document, organization, user, decision time and operation key for each transition. |
| Acceptance criteria | Public profile contains only approved attributes. A rejected applicant cannot display verified status. |

### 13.3 WF-03 Assign a cooperative mandate
| Element | Specification |
|---|---|
| Actors | Farmer and cooperative agent |
| Preconditions | Farm and counterpart are verified |
| Trigger | Producer delegates a portion of expected output |
| Main flow | (1) Select crop and period (2) Set quantity ceiling (3) Confirm authority (4) Publish shared-pool listing (5) Track mandate use |
| Alternative flows | (A1) Producer may revoke future authority |
| Exceptions | (E1) An expired mandate cannot accept a new offer |
| Document statuses | listings: draft → published → paused → published; published → closed; published → expired |
| Approval gates | An expired mandate cannot accept a new offer |
| Database changes | mandates, farms, listings, supply_pools |
| Operational and financial effect | Delegation creates no additional supply |
| Related functional requirements | FR-009, FR-015, FR-027, FR-033, FR-035, FR-043 |
| Audit requirements | Retain the source document, organization, user, decision time and operation key for each transition. |
| Acceptance criteria | Delegation creates no additional supply. An expired mandate cannot accept a new offer. |

### 13.4 WF-04 Update a season
| Element | Specification |
|---|---|
| Actors | Farmer |
| Preconditions | A farm and active plot exist |
| Trigger | Change in field progress |
| Main flow | (1) Choose crop (2) Record dated stage (3) Attach evidence if permitted (4) Review expected window (5) Confirm revised forecast |
| Alternative flows | (A1) Manual entry is available without a photo |
| Exceptions | (E1) Conflicting queued updates require comparison before commit |
| Document statuses | seasons: open → harvesting → closed; forecasts: draft → published → superseded; published → withdrawn |
| Approval gates | Conflicting queued updates require comparison before commit |
| Database changes | plots, seasons, observations, forecasts |
| Operational and financial effect | One current forecast and retained prior revisions |
| Related functional requirements | FR-011, FR-019, FR-021, FR-025 |
| Audit requirements | Retain the source document, organization, user, decision time and operation key for each transition. |
| Acceptance criteria | One current forecast and retained prior revisions. Conflicting queued updates require comparison before commit. |

### 13.5 WF-05 Notify interested buyers
| Element | Specification |
|---|---|
| Actors | Buyer, farmer and worker |
| Preconditions | Buyer has an active mango watch |
| Trigger | A matching listing is published |
| Main flow | (1) Filter by province and quantity (2) Check price and window (3) Create inbox event (4) Check Telegram permission (5) Deliver link (6) Record explicit acknowledgment |
| Alternative flows | (A1) Use the inbox if the bot is blocked |
| Exceptions | (E1) Never treat reading a message as contract acceptance |
| Document statuses | listings: draft → published → paused → published; published → closed; published → expired |
| Approval gates | Never treat reading a message as contract acceptance |
| Database changes | watchlists, listings, subscriptions, notifications, deliveries |
| Operational and financial effect | One logical alert per buyer and published revision |
| Related functional requirements | FR-035, FR-041, FR-043, FR-121, FR-123, FR-125 |
| Audit requirements | Retain the source document, organization, user, decision time and operation key for each transition. |
| Acceptance criteria | One logical alert per buyer and published revision. Never treat reading a message as contract acceptance. |

### 13.6 WF-06 Publish market prices
| Element | Specification |
|---|---|
| Actors | Buyer contributor and moderator |
| Preconditions | Source and unit available |
| Trigger | Daily reporting cutoff |
| Main flow | (1) Collect observations (2) Review source (3) Normalize comparable quantities (4) Exclude stale and incompatible samples (5) Calculate median (6) Publish sample count |
| Alternative flows | (A1) Show unavailable when evidence is insufficient |
| Exceptions | (E1) Never mix currencies or unverified crate sizes |
| Document statuses | Append a dated event and reconcile the source balance. |
| Approval gates | Never mix currencies or unverified crate sizes |
| Database changes | price_samples, price_bulletins, crops |
| Operational and financial effect | Transparent reference price independent of seller asking price |
| Related functional requirements | FR-017, FR-048, FR-050 |
| Audit requirements | Retain the source document, organization, user, decision time and operation key for each transition. |
| Acceptance criteria | Transparent reference price independent of seller asking price. Never mix currencies or unverified crate sizes. |

### 13.7 WF-07 Source against demand
| Element | Specification |
|---|---|
| Actors | Wholesaler and farmer |
| Preconditions | Verified trade profiles |
| Trigger | Buyer requests 2,000 kg |
| Main flow | (1) Post grade and date (2) Match eligible listings (3) Review coverage (4) Invite offers (5) Accept selected quantity (6) Update remaining demand |
| Alternative flows | (A1) Use multiple independent seller orders to fill the request |
| Exceptions | (E1) The total confirmed quantity cannot exceed approved demand |
| Document statuses | requests: draft → published → closed; offers: draft → submitted → accepted; submitted → declined; submitted → expired; reservations: held → confirmed → converted; held → expired; held → released; confirmed → released |
| Approval gates | The total confirmed quantity cannot exceed approved demand |
| Database changes | requests, matches, offers, reservations |
| Operational and financial effect | Linked commitments reduce unfilled demand |
| Related functional requirements | FR-044, FR-046, FR-052, FR-061, FR-069 |
| Audit requirements | Retain the source document, organization, user, decision time and operation key for each transition. |
| Acceptance criteria | Linked commitments reduce unfilled demand. The total confirmed quantity cannot exceed approved demand. |

### 13.8 WF-08 Negotiate a counteroffer
| Element | Specification |
|---|---|
| Actors | Buyer and farmer |
| Preconditions | An active listing is open |
| Trigger | Buyer proposes a different price |
| Main flow | (1) Submit USD 0.45 (2) Seller proposes USD 0.48 (3) Buyer checks terms (4) Validate latest version (5) Hold supply (6) Create agreement draft |
| Alternative flows | (A1) Declined offers leave the listing open |
| Exceptions | (E1) Expired counters cannot create reservations |
| Document statuses | offers: draft → submitted → accepted; submitted → declined; submitted → expired; reservations: held → confirmed → converted; held → expired; held → released; confirmed → released; agreements: draft → submitted → signed → active → fulfilled; active → cancelled; signed → expired |
| Approval gates | Expired counters cannot create reservations |
| Database changes | offers, counters, reservations, agreements |
| Operational and financial effect | Separate example with USD 960 for 2,000 kg |
| Related functional requirements | FR-052, FR-054, FR-061, FR-069, FR-070 |
| Audit requirements | Retain the source document, organization, user, decision time and operation key for each transition. |
| Acceptance criteria | Separate example with USD 960 for 2,000 kg. Expired counters cannot create reservations. |

### 13.9 WF-09 Award a bid
| Element | Specification |
|---|---|
| Actors | Buyers and seller |
| Preconditions | Auction terms published |
| Trigger | Closing instant reached |
| Main flow | (1) Freeze bids (2) Exclude late or invalid bids (3) Rank by approved rules (4) Lock supply (5) Reserve for selected bidder (6) Notify participants |
| Alternative flows | (A1) If no eligible bid exists close unfilled |
| Exceptions | (E1) Do not award unavailable supply or silently switch winner |
| Document statuses | auctions: open → closed → awarded; closed → unfilled; reservations: held → confirmed → converted; held → expired; held → released; confirmed → released |
| Approval gates | Do not award unavailable supply or silently switch winner |
| Database changes | auctions, bids, supply_pools, reservations |
| Operational and financial effect | One winner per indivisible auction and one matching hold |
| Related functional requirements | FR-027, FR-033, FR-056, FR-058, FR-061, FR-069 |
| Audit requirements | Retain the source document, organization, user, decision time and operation key for each transition. |
| Acceptance criteria | One winner per indivisible auction and one matching hold. Do not award unavailable supply or silently switch winner. |

### 13.10 WF-10 Secure the deposit
| Element | Specification |
|---|---|
| Actors | Farmer, buyer and finance |
| Preconditions | Buyer has an active capacity hold |
| Trigger | Both parties review terms |
| Main flow | (1) Capture matching acceptance evidence (2) Create deposit intent (3) Display exact amount (4) Verify provider result (5) Convert hold to commitment (6) Activate agreement |
| Alternative flows | (A1) An approved cash receipt requires independent confirmation |
| Exceptions | (E1) Late funds after expiry enter reconciliation without creating new stock rights |
| Document statuses | reservations: held → confirmed → converted; held → expired; held → released; confirmed → released; agreements: draft → submitted → signed → active → fulfilled; active → cancelled; signed → expired; intents: pending → verified → applied; pending → expired; expired → review; pending → failed |
| Approval gates | Late funds after expiry enter reconciliation without creating new stock rights |
| Database changes | reservations, agreements, acceptances, intents, payments |
| Operational and financial effect | One USD 200 deposit and one 2,000 kg commitment |
| Related functional requirements | FR-061, FR-069, FR-070, FR-072, FR-104, FR-106 |
| Audit requirements | Retain the source document, organization, user, decision time and operation key for each transition. |
| Acceptance criteria | One USD 200 deposit and one 2,000 kg commitment. Late funds after expiry enter reconciliation without creating new stock rights. |

### 13.11 WF-11 Revise promised supply
| Element | Specification |
|---|---|
| Actors | Farmer and buyer |
| Preconditions | 2,000 kg promised on SP17 |
| Trigger | Updated eligible capacity falls to 1,800 kg |
| Main flow | (1) Freeze new holds (2) Notify parties (3) Propose 1,800 kg (4) Show USD 100 value reduction (5) Obtain both approvals (6) Replace active terms (7) Reconcile availability |
| Alternative flows | (A1) Buyer may refuse and request contractual remedy |
| Exceptions | (E1) No unilateral allocation cut is permitted |
| Document statuses | forecasts: draft → published → superseded; published → withdrawn; shortfalls: open → proposed → resolved; proposed → disputed → resolved; amendments: draft → submitted → approved; submitted → declined |
| Approval gates | No unilateral allocation cut is permitted |
| Database changes | forecasts, shortfalls, amendments, schedules, supply_pools |
| Operational and financial effect | Original quantities remain visible and active quantity becomes 1,800 kg only by consent |
| Related functional requirements | FR-025, FR-027, FR-029, FR-033, FR-074, FR-076 |
| Audit requirements | Retain the source document, organization, user, decision time and operation key for each transition. |
| Acceptance criteria | Original quantities remain visible and active quantity becomes 1,800 kg only by consent. No unilateral allocation cut is permitted. |

### 13.12 WF-12 Confirm picking and allocate
| Element | Specification |
|---|---|
| Actors | Farmer and inspector |
| Preconditions | Revised terms active |
| Trigger | Farmer confirms harvest readiness |
| Main flow | (1) Weigh produce (2) Deduct tare (3) Assign lot code (4) Protect existing commitments (5) Allocate lot (6) Publish residual spot stock |
| Alternative flows | (A1) Use several traceable lots for an installment |
| Exceptions | (E1) Do not add forecast and harvested stock together |
| Document statuses | Append a dated event and reconcile the source balance. |
| Approval gates | Do not add forecast and harvested stock together |
| Database changes | readiness, lots, weighings, allocations, movements |
| Operational and financial effect | 1,800 kg allocated with zero remaining saleable quantity |
| Related functional requirements | FR-031, FR-067, FR-079, FR-081, FR-083 |
| Audit requirements | Retain the source document, organization, user, decision time and operation key for each transition. |
| Acceptance criteria | 1,800 kg allocated with zero remaining saleable quantity. Do not add forecast and harvested stock together. |

### 13.13 WF-13 Sell available produce to a household
| Element | Specification |
|---|---|
| Actors | Individual buyer and producer |
| Preconditions | Separate measured lot has 100 kg available |
| Trigger | Buyer chooses a 5 kg pack at USD 0.60 per kg |
| Main flow | (1) Check spot availability (2) Hold 5 kg (3) Confirm USD 3 (4) Verify payment or authorize pickup cash (5) Inspect pack (6) Release once |
| Alternative flows | (A1) Use local delivery after fee acceptance |
| Exceptions | (E1) An individual cannot use wholesale pricing without eligibility |
| Document statuses | listings: draft → published → paused → published; published → closed; published → expired; reservations: held → confirmed → converted; held → expired; held → released; confirmed → released; orders: placed → confirmed → allocated → delivered → settled → completed; placed → cancelled; confirmed → cancelled; delivered → disputed → settled; invoices: draft → issued → settled; issued → adjusted → settled |
| Approval gates | An individual cannot use wholesale pricing without eligibility |
| Database changes | listings, reservations, orders, allocations, invoices, payments |
| Operational and financial effect | One USD 3 order and 95 kg remaining |
| Related functional requirements | FR-035, FR-043, FR-061, FR-063, FR-067, FR-069, FR-106, FR-108, FR-112 |
| Audit requirements | Retain the source document, organization, user, decision time and operation key for each transition. |
| Acceptance criteria | One USD 3 order and 95 kg remaining. An individual cannot use wholesale pricing without eligibility. |

### 13.14 WF-14 Move a consignment
| Element | Specification |
|---|---|
| Actors | Dispatcher and driver |
| Preconditions | Allocated lot and collection date |
| Trigger | Shipment SH17 is assigned |
| Main flow | (1) Verify driver (2) Release permitted directions (3) Scan manifest (4) Confirm loading (5) Record departure (6) Obtain arrival proof |
| Alternative flows | (A1) An authorized buyer may collect at the farm |
| Exceptions | (E1) A failed delivery records custody and no automatic acceptance |
| Document statuses | shipments: planned → dispatched → delivered; dispatched → failed → dispatched; failed → returned |
| Approval gates | A failed delivery records custody and no automatic acceptance |
| Database changes | shipments, cargo, handoffs, proofs |
| Operational and financial effect | One holder at a time for each shipment portion |
| Related functional requirements | FR-096, FR-098, FR-100, FR-102 |
| Audit requirements | Retain the source document, organization, user, decision time and operation key for each transition. |
| Acceptance criteria | One holder at a time for each shipment portion. A failed delivery records custody and no automatic acceptance. |

### 13.15 WF-15 Grade and resolve
| Element | Specification |
|---|---|
| Actors | Inspector, buyer, seller and moderator |
| Preconditions | Arrival recorded |
| Trigger | Buyer identifies a 100 kg issue |
| Main flow | (1) Record net presented (2) Inspect agreed criteria (3) Accept 1,700 kg (4) Hold 100 kg (5) Review evidence (6) Agree rejection and return (7) Finalize |
| Alternative flows | (A1) A mutually accepted new grade requires a priced amendment |
| Exceptions | (E1) A decision with unexplained mass difference fails |
| Document statuses | inspections: open → submitted → finalized; disputes: open → reviewing → resolved |
| Approval gates | A decision with unexplained mass difference fails |
| Database changes | inspections, findings, decisions, disputes, movements |
| Operational and financial effect | 1,700 kg payable and 100 kg returned under documented authority |
| Related functional requirements | FR-083, FR-088, FR-090, FR-092, FR-094 |
| Audit requirements | Retain the source document, organization, user, decision time and operation key for each transition. |
| Acceptance criteria | 1,700 kg payable and 100 kg returned under documented authority. A decision with unexplained mass difference fails. |

### 13.16 WF-16 Settle the final invoice
| Element | Specification |
|---|---|
| Actors | Finance and buyer |
| Preconditions | Decision final and freight approved |
| Trigger | Invoice is ready |
| Main flow | (1) Calculate accepted merchandise (2) Add freight (3) Apply deposit once (4) Request USD 680 (5) Match confirmation (6) Close financial balance |
| Alternative flows | (A1) Excess deposit produces a refund case |
| Exceptions | (E1) Do not allocate one transfer to multiple orders |
| Document statuses | invoices: draft → issued → settled; issued → adjusted → settled; intents: pending → verified → applied; pending → expired; expired → review; pending → failed; refunds: requested → approved → submitted → paid; submitted → uncertain → paid; uncertain → failed |
| Approval gates | Do not allocate one transfer to multiple orders |
| Database changes | invoices, intents, payments, refunds |
| Operational and financial effect | USD 880 received in total including prior deposit |
| Related functional requirements | FR-104, FR-106, FR-108, FR-110, FR-112 |
| Audit requirements | Retain the source document, organization, user, decision time and operation key for each transition. |
| Acceptance criteria | USD 880 received in total including prior deposit. Do not allocate one transfer to multiple orders. |

### 13.17 WF-17 Resolve cancellation
| Element | Specification |
|---|---|
| Actors | Buyer, farmer and independent finance approver |
| Preconditions | A paid commitment cannot proceed |
| Trigger | Both parties request cancellation |
| Main flow | (1) Review signed terms (2) Agree disposition (3) Release unused capacity when appropriate (4) Approve refund (5) Verify payout (6) Close order |
| Alternative flows | (A1) Unresolved responsibility enters case review |
| Exceptions | (E1) A timeout must not generate a second payout |
| Document statuses | agreements: draft → submitted → signed → active → fulfilled; active → cancelled; signed → expired; orders: placed → confirmed → allocated → delivered → settled → completed; placed → cancelled; confirmed → cancelled; delivered → disputed → settled; reservations: held → confirmed → converted; held → expired; held → released; confirmed → released; refunds: requested → approved → submitted → paid; submitted → uncertain → paid; uncertain → failed; complaints: open → reviewing → closed |
| Approval gates | A timeout must not generate a second payout |
| Database changes | agreements, orders, reservations, refunds, complaints |
| Operational and financial effect | Independent full cancellation returns the USD 200 deposit once |
| Related functional requirements | FR-061, FR-063, FR-069, FR-070, FR-110, FR-117 |
| Audit requirements | Retain the source document, organization, user, decision time and operation key for each transition. |
| Acceptance criteria | Independent full cancellation returns the USD 200 deposit once. A timeout must not generate a second payout. |

### 13.18 WF-18 Review completed trade
| Element | Specification |
|---|---|
| Actors | Buyer, producer and moderator |
| Preconditions | Order completed |
| Trigger | A participant submits a rating |
| Main flow | (1) Verify participation (2) Accept one rating (3) Recompute public score (4) Review reports (5) Record moderation (6) Support independent appeal |
| Alternative flows | (A1) A participant may skip rating |
| Exceptions | (E1) A trader cannot rate an unrelated order |
| Document statuses | complaints: open → reviewing → closed; appeals: draft → submitted → decided |
| Approval gates | A trader cannot rate an unrelated order |
| Database changes | reviews, scores, complaints, appeals |
| Operational and financial effect | Only eligible completed-trade feedback affects reputation |
| Related functional requirements | FR-113, FR-115, FR-117, FR-119 |
| Audit requirements | Retain the source document, organization, user, decision time and operation key for each transition. |
| Acceptance criteria | Only eligible completed-trade feedback affects reputation. A trader cannot rate an unrelated order. |

## Acceptance criteria not tied to one module

| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-NFR-01 | Performance: Concurrent users | NFR-01 | Proposed pilot with 500 buyers, 150 growers and 50 operational sessions for 30 minutes. Unexpected server errors below 0.5%. Verified by: Load test (k6/Locust) on the reference dataset; results recorded per endpoint. |
| AC-NFR-02 | Performance: Large dataset handling | NFR-02 | On 100,000 farms, 500,000 seasonal lots and two million events, return the first 20 eligible crop listings within 1 second p95. Verified by: Load test (k6/Locust) on the reference dataset; results recorded per endpoint. |
| AC-NFR-03 | Performance: Map search | NFR-03 | Render first 50 generalized pins within 2 seconds p95 after map initialization. Verified by: Load test (k6/Locust) on the reference dataset; results recorded per endpoint. |
| AC-NFR-04 | Performance: Reservation | NFR-04 | Confirm a valid single-pool hold within 1.5 seconds p95 excluding external payment. Verified by: Load test (k6/Locust) on the reference dataset; results recorded per endpoint. |
| AC-NFR-05 | Performance: Field save | NFR-05 | Persist a text-only progress update within 1 second p95. Verified by: Load test (k6/Locust) on the reference dataset; results recorded per endpoint. |
| AC-NFR-06 | Performance: Alert latency | NFR-06 | Queue 95% of readiness alerts within 30 seconds of committed confirmation. Verified by: Load test (k6/Locust) on the reference dataset; results recorded per endpoint. |
| AC-NFR-07 | Performance: Ledger lookup | NFR-07 | Return an authorized ten-hop source trace within 2 seconds p95. Verified by: Load test (k6/Locust) on the reference dataset; results recorded per endpoint. |
| AC-NFR-08 | Performance: Settlement | NFR-08 | Reflect a verified bank result within 3 seconds p95 of the authoritative response. Verified by: Load test (k6/Locust) on the reference dataset; results recorded per endpoint. |
| AC-NFR-09 | Scalability: Regional demand | NFR-09 | At double pilot load for ten minutes keep p95 listing search below 3 seconds. Verified by: Scale-out test adding API replicas. |
| AC-NFR-10 | Availability: Marketplace uptime | NFR-10 | Proposed monthly availability of 99.9% for search and trading measured by one-minute probes including maintenance. Verified by: Monitoring report over a 30-day pilot. |
| AC-NFR-11 | Availability: Bot outage | NFR-11 | During a 15-minute Telegram outage retain all 100 test notifications in the authorized inbox. Verified by: Monitoring report over a 30-day pilot. |
| AC-NFR-12 | Reliability: Capacity race | NFR-12 | Across 100 concurrent requests for the last 500 kg minimum permit exactly one reservation. Verified by: Fault-injection and restore tests. |
| AC-NFR-13 | Reliability: Deadline processing | NFR-13 | Release eligible expired holds within 60 seconds while enforcing expiry immediately on every command. Verified by: Fault-injection and restore tests. |
| AC-NFR-14 | Reliability: Late payments | NFR-14 | Create one reconciliation case in every simulated transfer-after-expiry test. Verified by: Fault-injection and restore tests. |
| AC-NFR-15 | Reliability: Replay | NFR-15 | Replaying 500 provider events produces zero extra allocations or refunds. Verified by: Fault-injection and restore tests. |
| AC-NFR-16 | Reliability: Load reconciliation | NFR-16 | Recover every unconfirmed consignment to its last known custodian after restart. Verified by: Fault-injection and restore tests. |
| AC-NFR-17 | Reliability: Weak signal | NFR-17 | Recover 50 interrupted forecast saves by key without losing accepted edits or duplicating updates. Verified by: Fault-injection and restore tests. |
| AC-NFR-18 | Usability: Rural connectivity | NFR-18 | Display actionable saved listings within 5 seconds p75 at 1 Mbps down, 256 kbps up and 300 ms latency. Verified by: UAT timed tasks with 5 trained users. |
| AC-NFR-19 | Usability: Farmer tasks | NFR-19 | Nine of ten pilot users can update a saved harvest date in under 90 seconds without re-entering profile details. Verified by: UAT timed tasks with 5 trained users. |
| AC-NFR-20 | Usability: Small displays | NFR-20 | At 360 CSS pixels the quantity, unit, currency and commitment action remain visible without horizontal scrolling. Verified by: UAT timed tasks with 5 trained users. |
| AC-NFR-21 | Accessibility: Controls | NFR-21 | Provide at least 44 by 44 CSS pixel primary touch targets for field data entry. Verified by: axe automated scan and manual keyboard review. |
| AC-NFR-22 | Accessibility: Status | NFR-22 | All readiness, grade and payment states have explicit text independent of color. Verified by: axe automated scan and manual keyboard review. |
| AC-NFR-23 | Accessibility: Keyboard | NFR-23 | Complete search, offer review and agreement acceptance by keyboard only. Verified by: axe automated scan and manual keyboard review. |
| AC-NFR-24 | Compatibility: Mobile | NFR-24 | Complete the reference trade on the approved 2 GB Android device, mobile browser and Telegram WebView. Verified by: Cross-browser and device test matrix. |
| AC-NFR-25 | Compatibility: Scanning | NFR-25 | Read all 100 printed pilot lot codes using the supported camera devices. Verified by: Cross-browser and device test matrix. |
| AC-NFR-26 | Localization: Khmer | NFR-26 | Native reviewers verify 50 crop names, agreements, invoices and messages with zero clipped Khmer clusters. Verified by: Visual regression with Khmer sample set; native review. |
| AC-NFR-27 | Localization: Currency | NFR-27 | All KHR and USD examples reconcile exactly to configured minor units. Verified by: Visual regression with Khmer sample set; native review. |
| AC-NFR-28 | Localization: Time | NFR-28 | All local midnight and deadline cases produce the same decision across devices with one-hour clock drift. Verified by: Visual regression with Khmer sample set; native review. |
| AC-NFR-29 | Data: Mass balance | NFR-29 | Reconcile every measured lot to six decimal places including splitting and returned quantities. Verified by: Schema CI check and unit tests. |
| AC-NFR-30 | Data: Historical accuracy | NFR-30 | Preserve all agreement digests, prior acceptance references and monetary snapshots across upgrade rehearsal. Verified by: Schema CI check and unit tests. |
| AC-NFR-31 | Data: Market reporting | NFR-31 | Reject all benchmark test samples with unapproved grade, date, currency or unit conversion. Verified by: Schema CI check and unit tests. |
| AC-NFR-32 | Operability: Reconciliation | NFR-32 | Notify finance within two minutes of an unmatched verified payment reaching its review queue. Verified by: Dashboard and alert test. |
| AC-NFR-33 | Operability: Stale forecasts | NFR-33 | Flag all unconfirmed open windows on a daily job and retain the last producer review time. Verified by: Dashboard and alert test. |
| AC-NFR-34 | Operability: Queue health | NFR-34 | Alert operations within five minutes when a notification task exceeds its retry budget. Verified by: Dashboard and alert test. |
| AC-NFR-35 | Backup: Recovery point | NFR-35 | Proposed database recovery point within five minutes of simulated site loss with separate bank reconciliation. Verified by: Monthly restore test record. |
| AC-NFR-36 | Backup: Recovery time | NFR-36 | Proposed controlled trading restoration within 60 minutes of declaration in quarterly drills. Verified by: Monthly restore test record. |
| AC-NFR-37 | Backup: Evidence restore | NFR-37 | Restore and verify checksums for 30 random signed agreements and inspection files every month. Verified by: Monthly restore test record. |
| AC-NFR-38 | Maintainability: Contracts | NFR-38 | Pass all enabled bank, mapping and notification adapter fixtures before each release. Verified by: CI quality gates and code review checklist. |
| AC-NFR-39 | Maintainability: Rollback | NFR-39 | Demonstrate a compatible application rollback within 15 minutes without losing in-flight keys. Verified by: CI quality gates and code review checklist. |
| AC-NFR-40 | Deployment: Hosting profiles | NFR-40 | Deploy cloud and on-premises pilot profiles from pinned images with zero embedded credentials. Verified by: Image scan and deployment rehearsal. |
| AC-NFR-41 | Supportability: Trace search | NFR-41 | Resolve a sampled failed trade to the responsible event within five minutes without exposing contact text. Verified by: Error trace exercise. |
| AC-SEC-01 | Authorization: Organization isolation | SEC-01 | Block every unauthorized cross-organization read, write and file request in the negative suite. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-02 | Authorization: Bilateral trade | SEC-02 | Limit shared agreement records to named parties, assigned duties and explicitly reviewed support windows. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-03 | Authorization: Cooperatives | SEC-03 | Recheck farm, crop, quantity, date and remaining delegation on every assisted sale. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-04 | Authorization: Driver | SEC-04 | Deny exact farm directions after delivery closure or reassignment on the next request. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-05 | Authorization: Independent review | SEC-05 | Reject self-approval of refunds, verification evidence and dispute outcomes. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-06 | Authentication: Phone challenge | SEC-06 | Expire codes at 180 seconds and lock after five failed attempts under the pilot policy. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-07 | Authentication: Telegram launch | SEC-07 | Reject modified or stale launch evidence before issuing a platform session. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-08 | Authentication: Privileged access | SEC-08 | Require multifactor authentication for all moderation, finance and platform administration sessions. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-09 | Authentication: Session removal | SEC-09 | Invalidate sessions at suspension and check active grants before each sensitive command. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-10 | Authentication: Worker identities | SEC-10 | Deny interactive login and human acceptance actions to background service principals. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-11 | Integrity: Agreement evidence | SEC-11 | Recompute the accepted document digest before activation and fail on any difference. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-12 | Integrity: Operation keys | SEC-12 | Reject a changed request body under an existing scoped operation key. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-13 | Integrity: Source claims | SEC-13 | Restrict lot certification badges to reviewed evidence with a visible validity date. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-14 | Integrity: Uploads | SEC-14 | Reject unsupported content and oversized inputs before public image processing. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-15 | Payment: Callback authenticity | SEC-15 | Reject unauthenticated provider events and require authoritative confirmation before applying funds. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-16 | Payment: Exact match | SEC-16 | Quarantine receiver, amount, currency and transfer-reference mismatches with no fulfillment effect. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-17 | Payment: Sensitive data | SEC-17 | Require zero raw PINs, payment credentials, OTPs or secret keys in logs, exports and customer clients. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-18 | Payment: Protected payouts | SEC-18 | Recheck refundable capacity and approval under lock on every payout. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-19 | Privacy: Public maps | SEC-19 | Inspect every public map projection for zero private pins and unapproved contact fields. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-20 | Privacy: Images | SEC-20 | Remove location metadata from all derivative public field images. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-21 | Privacy: Recipients | SEC-21 | Suppress pending optional messages on permission withdrawal before the next dispatch. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-22 | Privacy: Evidence expiry | SEC-22 | Deny private export access at ten minutes or immediately on role loss. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-23 | Privacy: Legal holds | SEC-23 | Exclude every active dispute record from ordinary retention cleanup. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-24 | Storage: Transport | SEC-24 | Reject unencrypted public access to all account, trade and evidence endpoints. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-25 | Storage: Secrets | SEC-25 | Demonstrate revocation of a retired provider credential during a rotation drill. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-26 | Storage: Backups | SEC-26 | Encrypt backups and deny direct retrieval to ordinary marketplace users. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-27 | Auditability: History | SEC-27 | Deny ordinary update and delete grants on evidence ledgers and audit events. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |
| AC-SEC-28 | Auditability: Coverage | SEC-28 | Capture actor, organization, time, source revision, operation reference and outcome on each privileged action. Verified by: ASVS 5.0 L2 checklist item review, automated security tests and penetration test report. |

## Glossary

| Term | Meaning |
|---|---|
| O2O | Online negotiation connected to physical inspection and handover |
| B2B / B2C | Sales to organizations or individual consumers |
| Forecast window | Inclusive local dates when picking is expected |
| Supply pool | Single physical source shared across sales channels |
| Hold | Expiring exclusive claim before conversion to an order |
| Mandate | Dated authority granted by a farmer to a cooperative |
| Lot | Identifiable quantity of harvested produce with origin and weight |
| Grade | Versioned quality criteria agreed by both parties |
| KHQR | Cambodian payment QR used through a contracted provider |
| COD | Cash on delivery against a recorded collection obligation |
| Mini App | Web interface launched within Telegram |

## Other tables (conventions, decisions, appendices)

### 2.2 Approval record
| Authority | Review responsibility | Status |
|---|---|---|
| Product sponsor | Pilot geography, feature scope, commercial terms | Pending |
| Cooperative and buyer leads | Capacity, grading and delivery trial | Pending |
| Finance and local advisers | Contracts, payment flow, tax and retention | Pending |
| Security and engineering leads | Isolation, operational readiness and recovery | Pending |

### 6.3 User classes
| Role code | User class (role) | Characteristics and typical use | Main modules |
|---|---|---|---|
| ADM | Platform administrator | Assigned duties in marketplace access, analytics and governance, reputation and case management. | IAM, RAT, GOV |
| FARM | Farmer | Assigned duties in farms and cooperative mandates, crop seasons and field updates, harvest forecasting and capacity, produce listings and discovery, farm purchase agreements, harvest lots and traceability, marketplace access, buyer demand and market prices, offers and competitive bidding, advance reservations and orders, grading and quantity acceptance, collection and delivery, deposits and final settlement, reputation and case management, harvest alerts and telegram, analytics and governance. | IAM, FAR, CRP, HVT, MKT, SRC, NEG, RES, AGR, LOT, QLT, LOG, PAY, RAT, ALT, GOV |
| BUY | Buyer | Assigned duties in buyer demand and market prices, offers and competitive bidding, advance reservations and orders, harvest alerts and telegram, farms and cooperative mandates, crop seasons and field updates, harvest forecasting and capacity, produce listings and discovery, farm purchase agreements, harvest lots and traceability, grading and quantity acceptance, collection and delivery, deposits and final settlement, reputation and case management, analytics and governance. | FAR, CRP, HVT, MKT, SRC, NEG, RES, AGR, LOT, QLT, LOG, PAY, RAT, ALT, GOV |
| INS | Quality inspector | Assigned duties in grading and quantity acceptance, farm purchase agreements, advance reservations and orders, harvest lots and traceability, collection and delivery. | RES, AGR, LOT, QLT, LOG |
| DSP | Dispatcher | Assigned duties in collection and delivery, farms and cooperative mandates, advance reservations and orders, farm purchase agreements, harvest lots and traceability, grading and quantity acceptance. | FAR, RES, AGR, LOT, QLT, LOG |
| FIN | Finance officer | Assigned duties in deposits and final settlement, farm purchase agreements, advance reservations and orders, grading and quantity acceptance, collection and delivery, analytics and governance. | RES, AGR, QLT, LOG, PAY, GOV |
| MOD | Marketplace moderator | Assigned duties in reputation and case management, marketplace access, buyer demand and market prices, produce listings and discovery, grading and quantity acceptance, analytics and governance. | IAM, MKT, SRC, QLT, RAT, GOV |
| AUD | Marketplace auditor | Assigned duties in analytics and governance, deposits and final settlement, grading and quantity acceptance, farm purchase agreements. | AGR, QLT, PAY, GOV |
| SYS | Service worker | Assigned duties in harvest forecasting and capacity, buyer demand and market prices, offers and competitive bidding, advance reservations and orders, deposits and final settlement, harvest alerts and telegram, analytics and governance, reputation and case management. | HVT, SRC, NEG, RES, PAY, RAT, ALT, GOV |
| COOP | Cooperative agent | Assigned duties in farms and cooperative mandates, crop seasons and field updates, harvest forecasting and capacity, produce listings and discovery, advance reservations and orders, offers and competitive bidding, farm purchase agreements, harvest lots and traceability, harvest alerts and telegram, analytics and governance. | FAR, CRP, HVT, MKT, NEG, RES, AGR, LOT, ALT, GOV |
| DRV | Delivery driver | Assigned duties in collection and delivery, harvest lots and traceability. | LOT, LOG |

### 7.0 Requirement Summary by Module
| Module | Mandatory (M) | Optional (O) | Total | FR range |
|---|---|---|---|---|
| M01 Marketplace access | 8 | 0 | 8 | FR-001 – FR-008 |
| M02 Farms and cooperative mandates | 8 | 0 | 8 | FR-009 – FR-016 |
| M03 Crop seasons and field updates | 8 | 0 | 8 | FR-017 – FR-024 |
| M04 Harvest forecasting and capacity | 10 | 0 | 10 | FR-025 – FR-034 |
| M05 Produce listings and discovery | 9 | 0 | 9 | FR-035 – FR-043 |
| M06 Buyer demand and market prices | 8 | 0 | 8 | FR-044 – FR-051 |
| M07 Offers and competitive bidding | 9 | 0 | 9 | FR-052 – FR-060 |
| M08 Advance reservations and orders | 9 | 0 | 9 | FR-061 – FR-069 |
| M09 Farm purchase agreements | 9 | 0 | 9 | FR-070 – FR-078 |
| M10 Harvest lots and traceability | 9 | 0 | 9 | FR-079 – FR-087 |
| M11 Grading and quantity acceptance | 8 | 0 | 8 | FR-088 – FR-095 |
| M12 Collection and delivery | 8 | 0 | 8 | FR-096 – FR-103 |
| M13 Deposits and final settlement | 9 | 0 | 9 | FR-104 – FR-112 |
| M14 Reputation and case management | 8 | 0 | 8 | FR-113 – FR-120 |
| M15 Harvest alerts and Telegram | 9 | 0 | 9 | FR-121 – FR-129 |
| M16 Analytics and governance | 8 | 0 | 8 | FR-130 – FR-137 |
| Total | 137 | 0 | 137 |  |

### 9.2 Language, quantities and currency
| ID | Requirement |
|---|---|
| LOC-01 | The system shall default to Khmer, retain the preference and show both localized crop names on bilingual receipts. |
| LOC-02 | The system shall accept Khmer and Latin numerals, normalize digits before validation and reject ambiguous separators. |
| LOC-03 | The system shall store UTC instants and evaluate local business dates in Asia/Phnom_Penh. Preserve date-only harvest windows without shifting them. |
| LOC-04 | The system shall use exact decimals, round half up at line total to two places for USD and whole riel for KHR, and sum rounded lines. |
| LOC-05 | The system shall retain the quoted unit, base quantity and conversion factor. A tonne equals 1,000 kg. Reject unweighed sacks without an approved conversion. |
| LOC-06 | The system shall record source, effective time and direction for an approved exchange rate. Expired quotes require renewed consent. |

### 15.18 Forward purchase example
| Action | Request data | Expected result |
|---|---|---|
| Publish forecast | S17, 10000 kg, 2027-01-15 through 2027-01-20, buffer 0.10 | Published revision 1 with 9000 kg capacity |
| Reserve against listing | L17, revision 1, quantity 2000 kg, operation KF17A | H17 held, 7000 kg free and expiry returned |
| Retry KF17A | Same body and buyer | Same H17 and original expiry |
| Change KF17A | Quantity 2500 kg | HTTP 409 IDEMPOTENCY_CONFLICT |
| Convert H17 | Buyer, seller, quote and hold IDs | O17 placed, hold converted once |
| Record acceptance | Agreement ID, revision, document digest, signer | Second distinct authorized signer completes signatures |
| Generate deposit | O17, USD 200.00, merchant account | Pending intent with expiry and unique reference |
| Receive partner event | Verified event and transaction references | Apply USD 200.00 once after exact matching |
| Finalize receipt | SH17, accepted 1700 kg, rejected 100 kg | Issue eligible balance USD 680.00 including freight |

### 17. Data Validation Rules
| Condition | Required behavior |
|---|---|
| Estimate or date invalid | Reject negative yield, reserve outside 0 to 100 percent or inverted window. Zero yield freezes supply. |
| Buyer requests stock | Check positive quantity, minimum, step, grade, available balance and collection window at commit. |
| Competing claim | Return current revision and remaining capacity. Require explicit resubmission for a smaller order. |
| Delayed harvest | Show prior and revised dates. Preserve signed terms until counterparties approve an amendment. |
| Inspection incomplete | Require accepted plus rejected plus pending to equal delivered net weight. Block final settlement while pending is positive. |
| Duplicate payment | Acknowledge verified replay without another credit. Route cross-order references to finance review. |
| Cancellation | Release only unconsumed claims. Create a linked refund review for any unused advance. |

### 23.17 Cross-module acceptance
| Scenario type | Count |
|---|---|
| Positive | 40 |
| Negative | 21 |
| Calculation | 19 |
| Concurrency | 2 |
| Edge | 3 |
| Security | 2 |
| Privacy | 2 |
| Recovery | 5 |
| Total | 94 |

### 24. Project Scope and Implementation Phases
| Stage | Deliverables | Exit requirement |
|---|---|---|
| Discovery | Farmer and buyer interviews, grade cards, partner sandbox | Sponsor approves commercial assumptions and pilot cohort |
| Foundation | Identity, ownership, farms, seasons, forecasts, discovery and alerts | Two organizations complete a Khmer mobile listing and match |
| Trade | Negotiation, bidding, reservations and agreements | Last-unit concurrency, shortfall, expiry and mandate tests pass |
| Fulfillment | Lots, inspection, logistics, finance, moderation and reports | Rehearsal reconciles physical and financial balances |
| Release 1 pilot | All sixteen modules, training, monitoring, restore exercise | No unresolved critical or high defects and named business sign-off |
| Expansion | Additional crops and provinces | Validate conversions, local grades, fees and support capacity first |

### 25. Risks and Mitigation
| Risk | Trigger and response | Owner |
|---|---|---|
| Forecast loss | Capacity below claims freezes new sales and creates individual amendment tasks | Grower lead |
| Duplicate supply | Shared physical source on two channels requires one locked pool | Trading lead |
| False quality claims | Isolate disputed lot and preserve timestamped photos and scale evidence | Quality lead |
| Payment outage | Leave transaction pending and inquire before reissue | Finance lead |
| Restricted data exposure | Revoke links and sessions, preserve audit evidence and initiate incident review | Security lead |
| Low adoption | Observe assisted Khmer onboarding and simplify failed tasks before expansion | Product lead |

### Appendix F. Accounting Export and Control Accounts
| Code | Account | Type | Normal balance | Group | Example | Transaction | Trigger and transaction boundary | Debit | Credit | Balanced | Notes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 101 | Bank clearing | Asset | DR | No |  |  |  |  |  |  |  |
| 110 | Buyer receivable | Asset | DR | No |  |  |  |  |  |  |  |
| 210 | Customer advances | Liability | CR | No |  |  |  |  |  |  |  |
| 220 | Carrier payable | Liability | CR | No |  |  |  |  |  |  |  |
| 400 | Produce revenue | Income | CR | No |  |  |  |  |  |  |  |
|  |  |  |  |  | EX-01 | Advance received | Seller confirms deposit | 101 Bank clearing 200.00 | 210 Customer advances 200.00 | Yes | No sale recognition at this event. |
|  |  |  |  |  | EX-02 | Accepted produce | Buyer accepts 1,700 kg and USD 30 pass-through freight | 110 Buyer receivable 880.00 | 400 Produce revenue 850.00; 220 Carrier payable 30.00 | Yes | Illustrative seller ledger with zero tax. |
|  |  |  |  |  | EX-03 | Apply deposit | Match original advance | 210 Customer advances 200.00 | 110 Buyer receivable 200.00 | Yes | USD 680 remains due. |
|  |  |  |  |  | EX-04 | Settle buyer balance | Verified final receipt | 101 Bank clearing 680.00 | 110 Buyer receivable 680.00 | Yes | No remaining buyer debt. |
|  |  |  |  |  | EX-05 | Carrier transfer | Pay approved freight | 220 Carrier payable 30.00 | 101 Bank clearing 30.00 | Yes | USD 850 remains with seller. |
|  |  |  |  |  | EX-06 | Separate cancellation | Fully refundable deposit before invoicing | 210 Customer advances 200.00 | 101 Bank clearing 200.00 | Yes | Independent case. Do not combine with completed trade. |

### Appendix J. Environment Variable and Configuration Specifications
| Parameter | Proposed pilot value | Change authority |
|---|---|---|
| Market and timezone | BM01 and Asia/Phnom_Penh | Operations |
| Languages | Khmer default and English optional | Product |
| Forecast reserve | 10 percent of expected yield | Grower within policy |
| Planning reminder | Seven days before window | Subscriber |
| Initial hold | 15 minutes by server clock | Trading lead |
| Deposit | 20 percent of initial produce value for example forward orders | Both parties |
| VAT | Configurable by approved transaction class. Example zero only | Finance |
| FX | Quoted and frozen per approved settlement | Finance |

### Appendix K. Business Document Templates
| Record | Required visible content |
|---|---|
| Harvest bulletin | Crop, variety, province, forecast range, last revision, ready flag and contact action |
| Reservation slip | Parties, pool reference, quantity, units, expiry, price and hold status |
| Purchase agreement | Parties, grade card, inspection method, delivery window, shortfall terms, deposit, cancellation, signatures and digest |
| Weigh ticket | Lot, scale, gross, tare, net, operator, time and correction reference |
| Delivery receipt | Shipment, lot quantities, parties, custody time, accepted and returned weights and proof |
| Settlement statement | Accepted lines, tax, freight, advances, adjustments, payment references and residual balance |

### Appendix M. Outstanding Stakeholder Decisions and Assumptions
| Decision still pending | Accountable party | Gate |
|---|---|---|
| Pilot sellers, buyer types and eligible crops | Sponsor | Before onboarding |
| Reserve, minimum lot, hold and deposit policies | Trading lead | Before offers |
| Grade thresholds, scale tolerance, dispute period and crop loss allocation | Grower and buyer representatives | Before agreement signing |
| Electronic acceptance, trading terms, privacy and retention periods | Local advisers | Before live data |
| Merchant routing, refund policy, fee schedules, tax and FX | Finance and provider | Before live payments |
| Map access, coverage zones, carrier liability and COD remittance | Logistics lead | Before dispatch |
| Hosting, support hours, recovery tests and Khmer sign-off | Operations and QA | Before public launch |
