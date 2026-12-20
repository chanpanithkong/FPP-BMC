ICT BMC   /   ENTERPRISE SOFTWARE ENGINEERING DIVISION

KampuFarm

Agricultural Marketplace

Software Requirements Specification

Document identifier     ICTBMC-KF-SRS-2026-001

Version     1.0 / Draft for stakeholder review

Issue date     17 December 2026

Prepared for     Farmers, cooperatives, buyers, carriers and technical teams

Organization     ICT BMC, Cambodia

Deployment     Cloud multi-tenant or on-premises

Languages and currencies     English / Khmer     •     USD / KHR

Reference structure     ISO/IEC/IEEE 29148:2018

Approvals     Pending

Illustrative amounts and policies support acceptance testing. Appendix M lists the decisions required from the business, finance and technology leads.


# 2. Document Control


### 2.1 Ownership and audience

ICT BMC maintains this specification for the KampuFarm product sponsor. Farmer representatives, buyer procurement teams, finance, dispatch, engineering and QA shall review the same baseline. This is a proposed product specification for review.


### 2.2 Approval record


| Authority | Review responsibility | Status |
|---|---|---|
| Product sponsor | Pilot geography, feature scope, commercial terms | Pending |
| Cooperative and buyer leads | Capacity, grading and delivery trial | Pending |
| Finance and local advisers | Contracts, payment flow, tax and retention | Pending |
| Security and engineering leads | Isolation, operational readiness and recovery | Pending |


### 2.3 Change control

Record the request, impacted identifiers, migrations, operational exposure, owner and approval date. Retain prior revisions. Re-run affected scenarios before release. A revised policy shall leave accepted trade terms intact.


### 2.4 Document identity

ICTBMC-KF-SRS-2026-001 • Version 1.0 • 17 December 2026 • Cambodia. The PDF fixes pagination. The editable registries control regeneration.


# 3. Revision History


| Version | Date | Author | Change |
|---|---|---|---|
| 1.0 | 17 December 2026 | ICT BMC | Initial review baseline for forward and ready-stock trading |

4. Table of Contents

2. Document Control

3. Revision History

5. Introduction

6. Overall Description

7. Functional Requirements

8. Business Rules

9. Non-Functional Requirements

10. Database Design

11. Entity Relationship Diagram (ERD)

12. System Architecture

13. System Workflows

14. User Interface Requirements

15. API Specifications

16. Role and Permission Matrix

17. Data Validation Rules

18. Error Handling

19. Security Requirements

20. Reporting Requirements

21. Integration Requirements

22. Acceptance Criteria

23. Test Scenarios (Given-When-Then)

24. Project Scope and Implementation Phases

25. Risks and Mitigation

26. Appendices

Contents  /  Appendices

Appendix A. Docker Compose Deployment Blueprint

Appendix B. Requirements Traceability Matrix

Appendix C. Database Data Dictionary Catalogue

Appendix D. API Endpoint Inventory

Appendix E. UI Screen Inventory and Navigation Map

Appendix F. Accounting Export and Control Accounts

Appendix G. Document Numbering Conventions

Appendix H. Business Document Status Transitions

Appendix I. Sample Business Data and Transaction Scenarios

Appendix J. Environment Variable and Configuration Specifications

Appendix K. Business Document Templates

Appendix L. Data Migration and Reconciliation Plan

Appendix M. Outstanding Stakeholder Decisions and Assumptions

Appendix N. Requirements Coverage Summary and Quality Control Report

Appendix O. Mermaid Diagram Source


# 5. Introduction


### 5.1 Purpose

Enable a grower to find buyers before picking and a buyer to secure a quantity, grade, price and collection window. Each party must see how changing conditions affect delivery and payment. Acceptance requires evidence linking the published crop through to accepted kilograms and final receipts.


### 5.2 Scope

One shared Cambodian marketplace serves farms, cooperatives, collectors, wholesale and export buyers, restaurants, retailers and households. It supports advance and ready-stock orders. Physical collection, farm visits and inspection occur offline with digital evidence. Individual buyers may buy smaller packs under separate listing terms.

Growers own yield estimates. Automated agronomic prediction, lending, custody of customer funds, customs processing and guaranteed yields are excluded. Cross-border buyers may arrange domestic handover.


### 5.3 Terms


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


### 5.4 Reference basis

IEEE 830 and ISO/IEC/IEEE 29148 guide organization, verifiability and traceability. The team shall record approved versions of partner interfaces, commercial agreements, grading schedules and local policies before live use. This baseline makes no certification claim.


# 6. Overall Description


### 6.1 Product perspective

The farmer publishes a date range and estimate. The buyer follows a crop or posts demand. A match creates an invitation. The seller confirms actual readiness. A reservation consumes availability, mutual agreement fixes terms and the bank confirms payment separately. At collection a batch label joins the physical crop to the order. The inspector records evidence and the parties reconcile the accepted quantity.

System context of the KampuFarm Agricultural Marketplace, Harvest Forecasting & Farm-to-Market Trading System


### 6.2 Product Functions Summary

The KF consists of 16 modules. The dependency column lists modules whose services or data the module requires; the phase column refers to Section 24.


| Module ID | Module Name | Required Capabilities | Depends on | Phase | Type | FRs |
|---|---|---|---|---|---|---|
| M01 | Marketplace access | users, organizations, memberships, verifications | Network setup | 1 | Core | 8 |
| M02 | Farms and cooperative mandates | farms, plots, locations, mandates | IAM and organization scope | 1 | Core | 8 |
| M03 | Crop seasons and field updates | crops, seasons, observations, milestones | IAM and organization scope | 1 | Core | 8 |
| M04 | Harvest forecasting and capacity | forecasts, supply pools, shortfalls, readiness | IAM and organization scope | 1 | Core | 10 |
| M05 | Produce listings and discovery | listings, listing media, searches, watchlists | IAM and organization scope | 1 | Core | 9 |
| M06 | Buyer demand and market prices | requests, matches, price samples, price bulletins | IAM and organization scope | 1 | Core | 8 |
| M07 | Offers and competitive bidding | offers, counters, auctions, bids | IAM and organization scope | 1 | Core | 9 |
| M08 | Advance reservations and orders | reservations, orders, order lines, allocations | IAM and organization scope | 1 | Core | 9 |
| M09 | Farm purchase agreements | agreements, acceptances, amendments, schedules | IAM and organization scope | 1 | Core | 9 |
| M10 | Harvest lots and traceability | lots, weighings, movements, lot links | IAM and organization scope | 1 | Core | 9 |
| M11 | Grading and quantity acceptance | inspections, findings, decisions, disputes | IAM and organization scope | 1 | Core | 8 |
| M12 | Collection and delivery | shipments, cargo, handoffs, proofs | IAM and organization scope | 1 | Core | 8 |
| M13 | Deposits and final settlement | intents, payments, invoices, refunds | IAM and organization scope | 1 | Core | 9 |
| M14 | Reputation and case management | reviews, scores, complaints, appeals | IAM and organization scope | 1 | Core | 8 |
| M15 | Harvest alerts and Telegram | subscriptions, notifications, deliveries, chat links | IAM and organization scope | 1 | Core | 9 |
| M16 | Analytics and governance | reports, audits, events, exports | IAM and organization scope | 1 | Core | 8 |

Module dependency map


### 6.3 User classes


| Role code | User class (role) | Characteristics and typical use | Main modules |
|---|---|---|---|
| ADM | Platform administrator | Assigned duties in marketplace access, analytics and governance, reputation and case management. | IAM, RAT, GOV |
| FARM | Farmer | Assigned duties in farms and cooperative mandates, crop seasons and field updates, harvest forecasting and capacity, produce listings and discovery, farm purchase agreements, harvest lots and traceability, marketplace access, buyer demand and market prices, offers and competitive bidding, advance reservations and orders, grading and quantity acceptance, collection and delivery, deposits and final settlement, reputation and case management, harvest alerts and telegram, analytics and governance. | IAM, FAR, CRP, HVT, MKT, SRC, NEG, RES, AGR, LOT, QLT, LOG, PAY, RAT, ALT, GOV |

6.3 User classes


| Role code | User class (role) | Characteristics and typical use | Main modules |
|---|---|---|---|
| BUY | Buyer | Assigned duties in buyer demand and market prices, offers and competitive bidding, advance reservations and orders, harvest alerts and telegram, farms and cooperative mandates, crop seasons and field updates, harvest forecasting and capacity, produce listings and discovery, farm purchase agreements, harvest lots and traceability, grading and quantity acceptance, collection and delivery, deposits and final settlement, reputation and case management, analytics and governance. | FAR, CRP, HVT, MKT, SRC, NEG, RES, AGR, LOT, QLT, LOG, PAY, RAT, ALT, GOV |
| INS | Quality inspector | Assigned duties in grading and quantity acceptance, farm purchase agreements, advance reservations and orders, harvest lots and traceability, collection and delivery. | RES, AGR, LOT, QLT, LOG |
| DSP | Dispatcher | Assigned duties in collection and delivery, farms and cooperative mandates, advance reservations and orders, farm purchase agreements, harvest lots and traceability, grading and quantity acceptance. | FAR, RES, AGR, LOT, QLT, LOG |
| FIN | Finance officer | Assigned duties in deposits and final settlement, farm purchase agreements, advance reservations and orders, grading and quantity acceptance, collection and delivery, analytics and governance. | RES, AGR, QLT, LOG, PAY, GOV |
| MOD | Marketplace moderator | Assigned duties in reputation and case management, marketplace access, buyer demand and market prices, produce listings and discovery, grading and quantity acceptance, analytics and governance. | IAM, MKT, SRC, QLT, RAT, GOV |
| AUD | Marketplace auditor | Assigned duties in analytics and governance, deposits and final settlement, grading and quantity acceptance, farm purchase agreements. | AGR, QLT, PAY, GOV |
| SYS | Service worker | Assigned duties in harvest forecasting and capacity, buyer demand and market prices, offers and competitive bidding, advance reservations and orders, deposits and final settlement, harvest alerts and telegram, analytics and governance, reputation and case management. | HVT, SRC, NEG, RES, PAY, RAT, ALT, GOV |
| COOP | Cooperative agent | Assigned duties in farms and cooperative mandates, crop seasons and field updates, harvest forecasting and capacity, produce listings and discovery, advance reservations and orders, offers and competitive bidding, farm purchase agreements, harvest lots and traceability, harvest alerts and telegram, analytics and governance. | FAR, CRP, HVT, MKT, NEG, RES, AGR, LOT, ALT, GOV |
| DRV | Delivery driver | Assigned duties in collection and delivery, harvest lots and traceability. | LOT, LOG |


### 6.4 Operating environment

Support mobile web and Telegram Mini App on low-memory Android devices, plus desktop browser for procurement and administration. Provide a list alternative to maps and manual lot entry if the camera is unavailable. Use Khmer first and support English throughout. Test in direct sunlight and with unstable mobile coverage.


### 6.5 Constraints

Share only approved listing data across organizations. Keep private evidence and exact farm pins restricted. One order shall have one selling organization, buyer and settlement currency. Split multi-seller baskets before confirmation and disclose separate charges and outcomes.


### 6.6 Pilot inputs

Start with mangoes in Banteay Meanchey and buyers in Phnom Penh. Load approved crop names, grades, administrative areas, collection points and calendars. Require a local coordinator to validate units and harvest terms before adding a province or crop.


# 7. Functional Requirements

The system shall apply the same rules to the mobile website, Mini App, operations console and partner requests. Each criterion describes an observable outcome. Test both permitted and denied access under the scope rules in section 16.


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


### 7.1 M01 Marketplace access

Capabilities — users, organizations, memberships, verifications. Dependencies — Network setup.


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


### 7.2 M02 Farms and cooperative mandates

Capabilities — farms, plots, locations, mandates. Dependencies — IAM and organization scope.


| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-009 | M | Register each producing farm under a verified seller | The system shall register each producing farm under a verified seller. Acceptance: AC-009 (Section 22). Trace: Rules: BR-FAR-01; Tables: farms; API: API-FAR-004; UI: UI-FAR-01 |
| FR-010 | M | Expose only the approved public location | The system shall expose only the approved public location. Acceptance: AC-010 (Section 22). Trace: Rules: BR-FAR-01; Tables: farms; API: API-FAR-003; UI: UI-FAR-01 |
| FR-011 | M | Maintain plot areas and unique local block codes | The system shall maintain plot areas and unique local block codes. Acceptance: AC-011 (Section 22). Trace: Rules: BR-FAR-02; Tables: plots; API: API-FAR-009; UI: UI-FAR-02 |
| FR-012 | M | Retain historical crop links after plot retirement | The system shall retain historical crop links after plot retirement. Acceptance: AC-012 (Section 22). Trace: Rules: BR-FAR-02; Tables: plots; API: API-FAR-008; UI: UI-FAR-02 |
| FR-013 | M | Validate farmer-supplied pickup coordinates and landmark | The system shall validate farmer-supplied pickup coordinates and landmark. Acceptance: AC-013 (Section 22). Trace: Tables: locations; API: API-FAR-015; UI: UI-FAR-03 |
| FR-014 | M | Reveal precise collection directions only to authorized parties | The system shall reveal precise collection directions only to authorized parties. Acceptance: AC-014 (Section 22). Trace: Tables: locations; API: API-FAR-016; UI: UI-FAR-03 |
| FR-015 | M | Constrain cooperative selling to signed scope and quantities | The system shall constrain cooperative selling to signed scope and quantities. Acceptance: AC-015 (Section 22). Trace: Rules: BR-FAR-04; Tables: mandates; API: API-FAR-022; UI: UI-FAR-04 |
| FR-016 | M | Stop new commitments immediately upon revocation | The system shall stop new commitments immediately upon revocation. Acceptance: AC-016 (Section 22). Trace: Rules: BR-FAR-04; Tables: mandates; API: API-FAR-023; UI: UI-FAR-04 |


### 7.3 M03 Crop seasons and field updates

Capabilities — crops, seasons, observations, milestones. Dependencies — IAM and organization scope.


| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-017 | M | Maintain bilingual product and variety definitions with base units | The system shall maintain bilingual product and variety definitions with base units. Acceptance: AC-017 (Section 22). Trace: Rules: BR-CRP-01; Tables: crops; API: API-CRP-005; UI: UI-CRP-01 |
| FR-018 | M | Preserve historical specifications when a variety is retired | The system shall preserve historical specifications when a variety is retired. Acceptance: AC-018 (Section 22). Trace: Rules: BR-CRP-01; Tables: crops; API: API-CRP-006; UI: UI-CRP-01 |
| FR-019 | M | Link each growing season to one source plot and variety | The system shall link each growing season to one source plot and variety. Acceptance: AC-019 (Section 22). Trace: Rules: BR-CRP-02; Tables: seasons; API: API-CRP-011; UI: UI-CRP-02 |
| FR-020 | M | Block closure until harvest quantities and open commitments reconcile | The system shall block closure until harvest quantities and open commitments reconcile. Acceptance: AC-020 (Section 22). Trace: Rules: BR-CRP-02; Tables: seasons; API: API-CRP-010; UI: UI-CRP-02 |
| FR-021 | M | Record dated field progress with optional photo evidence | The system shall record dated field progress with optional photo evidence. Acceptance: AC-021 (Section 22). Trace: Tables: observations; API: API-CRP-016; UI: UI-CRP-03 |
| FR-022 | M | Append corrections with the original observation reference | The system shall append corrections with the original observation reference. Acceptance: AC-022 (Section 22). Trace: Tables: observations; API: API-CRP-015; UI: UI-CRP-03 |
| FR-023 | M | Schedule grower reminders for forecast review and picking readiness | The system shall schedule grower reminders for forecast review and picking readiness. Acceptance: AC-023 (Section 22). Trace: Tables: milestones; API: API-CRP-021; UI: UI-CRP-04 |
| FR-024 | M | Stop repeated reminders when the task is complete | The system shall stop repeated reminders when the task is complete. Acceptance: AC-024 (Section 22). Trace: Tables: milestones; API: API-CRP-022; UI: UI-CRP-04 |


### 7.4 M04 Harvest forecasting and capacity

Capabilities — forecasts, supply pools, shortfalls, readiness. Dependencies — IAM and organization scope.


| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-025 | M | Publish a farmer-confirmed expected quantity and harvest window | The system shall publish a farmer-confirmed expected quantity and harvest window. Acceptance: AC-025 (Section 22). Trace: Rules: BR-HVT-01; Tables: forecasts; API: API-HVT-005; UI: UI-HVT-01, UI-HVT-05 |
| FR-026 | M | Retain prior forecasts and identify changed delivery windows | The system shall retain prior forecasts and identify changed delivery windows. Acceptance: AC-026 (Section 22). Trace: Rules: BR-HVT-01; Tables: forecasts; API: API-HVT-006; UI: UI-HVT-01, UI-HVT-05 |
| FR-027 | M | Calculate shared availability across direct and cooperative listings | The system shall calculate shared availability across direct and cooperative listings. Acceptance: AC-027 (Section 22). Trace: Rules: BR-HVT-02; Tables: supply_pools; API: API-HVT-012; UI: UI-HVT-02, UI-HVT-05 |
| FR-028 | M | Freeze new commitments when revised capacity is insufficient | The system shall freeze new commitments when revised capacity is insufficient. Acceptance: AC-028 (Section 22). Trace: Rules: BR-HVT-02; Tables: supply_pools; API: API-HVT-013; UI: UI-HVT-02, UI-HVT-05 |
| FR-029 | M | Flag affected agreements without reducing promised quantities unilaterally | The system shall flag affected agreements without reducing promised quantities unilaterally. Acceptance: AC-029 (Section 22). Trace: Tables: shortfalls; API: API-HVT-018; UI: UI-HVT-03 |
| FR-030 | M | Require buyer consent to reduced quantities or revised dates | The system shall require buyer consent to reduced quantities or revised dates. Acceptance: AC-030 (Section 22). Trace: Tables: shortfalls; API: API-HVT-017; UI: UI-HVT-03 |
| FR-031 | M | Require a farmer action before announcing harvest readiness | The system shall require a farmer action before announcing harvest readiness. Acceptance: AC-031 (Section 22). Trace: Rules: BR-HVT-04; Tables: readiness; API: API-HVT-024; UI: UI-HVT-04, UI-HVT-05 |
| FR-032 | M | Notify affected buyers when readiness is withdrawn | The system shall notify affected buyers when readiness is withdrawn. Acceptance: AC-032 (Section 22). Trace: Rules: BR-HVT-04; Tables: readiness; API: API-HVT-025; UI: UI-HVT-04, UI-HVT-05 |
| FR-033 | M | Replace forecast capacity with final measured supply when picking closes | The system shall replace forecast capacity with final measured supply when picking closes. Acceptance: AC-033 (Section 22). Trace: Tables: supply_pools; API: API-HVT-012; UI: UI-HVT-02, UI-HVT-05 |
| FR-034 | M | Cancel obsolete reminders and publish one revision notice to each affected subscriber | The system shall cancel obsolete reminders and publish one revision notice to each affected subscriber. Acceptance: AC-034 (Section 22). Trace: Tables: forecasts; API: API-HVT-006; UI: UI-HVT-01, UI-HVT-05 |


### 7.5 M05 Produce listings and discovery

Capabilities — listings, listing media, searches, watchlists. Dependencies — IAM and organization scope.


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


### 7.6 M06 Buyer demand and market prices

Capabilities — requests, matches, price samples, price bulletins. Dependencies — IAM and organization scope.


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


### 7.7 M07 Offers and competitive bidding

Capabilities — offers, counters, auctions, bids. Dependencies — IAM and organization scope.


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


### 7.8 M08 Advance reservations and orders

Capabilities — reservations, orders, order lines, allocations. Dependencies — IAM and organization scope.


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


### 7.9 M09 Farm purchase agreements

Capabilities — agreements, acceptances, amendments, schedules. Dependencies — IAM and organization scope.


| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-070 | M | Freeze variety, grade, unit, tolerance, price, location and remedy terms for review | The system shall freeze variety, grade, unit, tolerance, price, location and remedy terms for review. Acceptance: AC-070 (Section 22). Trace: Rules: BR-AGR-01; Tables: agreements; API: API-AGR-005; UI: UI-AGR-01, UI-AGR-05 |
| FR-071 | M | Require both parties to accept the same digest before activation | The system shall require both parties to accept the same digest before activation. Acceptance: AC-071 (Section 22). Trace: Rules: BR-AGR-01; Tables: agreements; API: API-AGR-006; UI: UI-AGR-01, UI-AGR-05 |
| FR-072 | M | Preserve actor, party, revision, language and time of acceptance | The system shall preserve actor, party, revision, language and time of acceptance. Acceptance: AC-072 (Section 22). Trace: Rules: BR-AGR-02; Tables: acceptances; API: API-AGR-012; UI: UI-AGR-02, UI-AGR-05 |
| FR-073 | M | Route post-activation withdrawal to formal cancellation review | The system shall route post-activation withdrawal to formal cancellation review. Acceptance: AC-073 (Section 22). Trace: Rules: BR-AGR-02; Tables: acceptances; API: API-AGR-011; UI: UI-AGR-02, UI-AGR-05 |
| FR-074 | M | Identify changed fields and effects on delivery and money | The system shall identify changed fields and effects on delivery and money. Acceptance: AC-074 (Section 22). Trace: Rules: BR-AGR-03; Tables: amendments; API: API-AGR-017; UI: UI-AGR-03, UI-AGR-05 |
| FR-075 | M | Apply revisions only after both authorized parties agree | The system shall apply revisions only after both authorized parties agree. Acceptance: AC-075 (Section 22). Trace: Rules: BR-AGR-03; Tables: amendments; API: API-AGR-018; UI: UI-AGR-03, UI-AGR-05 |
| FR-076 | M | Allow a signed agreement to be fulfilled in installments | The system shall allow a signed agreement to be fulfilled in installments. Acceptance: AC-076 (Section 22). Trace: Tables: schedules; API: API-AGR-025; UI: UI-AGR-04 |
| FR-077 | M | Block installment totals exceeding the latest approved quantity | The system shall block installment totals exceeding the latest approved quantity. Acceptance: AC-077 (Section 22). Trace: Tables: schedules; API: API-AGR-026; UI: UI-AGR-04 |
| FR-078 | M | Retain the original obligation until both parties accept the identical revision | The system shall retain the original obligation until both parties accept the identical revision. Acceptance: AC-078 (Section 22). Trace: Tables: amendments; API: API-AGR-018; UI: UI-AGR-03, UI-AGR-05 |


### 7.10 M10 Harvest lots and traceability

Capabilities — lots, weighings, movements, lot links. Dependencies — IAM and organization scope.


| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-079 | M | Assign unique lot codes to actual picked produce | The system shall assign unique lot codes to actual picked produce. Acceptance: AC-079 (Section 22). Trace: Rules: BR-LOT-01; Tables: lots; API: API-LOT-004; UI: UI-LOT-01, UI-LOT-05 |
| FR-080 | M | Release measured usable supply only after reconciliation | The system shall release measured usable supply only after reconciliation. Acceptance: AC-080 (Section 22). Trace: Rules: BR-LOT-01; Tables: lots; API: API-LOT-003; UI: UI-LOT-01, UI-LOT-05 |
| FR-081 | M | Subtract tare in a common base unit and reject nonpositive net | The system shall subtract tare in a common base unit and reject nonpositive net. Acceptance: AC-081 (Section 22). Trace: Rules: BR-LOT-02; Tables: weighings; API: API-LOT-009; UI: UI-LOT-02 |
| FR-082 | M | Correct readings through a linked revision | The system shall correct readings through a linked revision. Acceptance: AC-082 (Section 22). Trace: Rules: BR-LOT-02; Tables: weighings; API: API-LOT-008; UI: UI-LOT-02 |
| FR-083 | M | Maintain an immutable physical quantity ledger per lot | The system shall maintain an immutable physical quantity ledger per lot. Acceptance: AC-083 (Section 22). Trace: Tables: movements; API: API-LOT-013; UI: UI-LOT-03, UI-LOT-05 |
| FR-084 | M | Reject duplicate stock effects on retry | The system shall reject duplicate stock effects on retry. Acceptance: AC-084 (Section 22). Trace: Tables: movements; API: API-LOT-012; UI: UI-LOT-03, UI-LOT-05 |
| FR-085 | M | Conserve mass when splitting a lot into tagged consignments | The system shall conserve mass when splitting a lot into tagged consignments. Acceptance: AC-085 (Section 22). Trace: Tables: lot_links; API: API-LOT-018; UI: UI-LOT-04, UI-LOT-05 |
| FR-086 | M | Trace a consumer package to its farm and source season | The system shall trace a consumer package to its farm and source season. Acceptance: AC-086 (Section 22). Trace: Tables: lot_links; API: API-LOT-019; UI: UI-LOT-04, UI-LOT-05 |
| FR-087 | M | Prevent child lot quantities exceeding the unallocated parent weight | The system shall prevent child lot quantities exceeding the unallocated parent weight. Acceptance: AC-087 (Section 22). Trace: Tables: lot_links; API: API-LOT-018; UI: UI-LOT-04, UI-LOT-05 |


### 7.11 M11 Grading and quantity acceptance

Capabilities — inspections, findings, decisions, disputes. Dependencies — IAM and organization scope.


| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-088 | M | Use the contract grade scheme and named inspector on each inspection | The system shall use the contract grade scheme and named inspector on each inspection. Acceptance: AC-088 (Section 22). Trace: Rules: BR-QLT-01; Tables: inspections; API: API-QLT-004; UI: UI-QLT-01 |
| FR-089 | M | Capture observation evidence before issuing a decision | The system shall capture observation evidence before issuing a decision. Acceptance: AC-089 (Section 22). Trace: Rules: BR-QLT-01; Tables: inspections; API: API-QLT-003; UI: UI-QLT-01 |
| FR-090 | M | Record measured or observed findings per agreed criterion | The system shall record measured or observed findings per agreed criterion. Acceptance: AC-090 (Section 22). Trace: Rules: BR-QLT-02; Tables: findings; API: API-QLT-009; UI: UI-QLT-02 |
| FR-091 | M | Retain both versions of a corrected observation | The system shall retain both versions of a corrected observation. Acceptance: AC-091 (Section 22). Trace: Rules: BR-QLT-02; Tables: findings; API: API-QLT-008; UI: UI-QLT-02 |
| FR-092 | M | Require accepted, rejected and pending quantities to reconcile to presented net | The system shall require accepted, rejected and pending quantities to reconcile to presented net. Acceptance: AC-092 (Section 22). Trace: Rules: BR-QLT-03; Tables: decisions; API: API-QLT-015; UI: UI-QLT-03 |
| FR-093 | M | Prevent final billing of unresolved quantities | The system shall prevent final billing of unresolved quantities. Acceptance: AC-093 (Section 22). Trace: Rules: BR-QLT-03; Tables: decisions; API: API-QLT-016; UI: UI-QLT-03 |
| FR-094 | M | Track objections and isolate disputed goods and money | The system shall track objections and isolate disputed goods and money. Acceptance: AC-094 (Section 22). Trace: Tables: disputes; API: API-QLT-021; UI: UI-QLT-04 |
| FR-095 | M | Require a documented independent resolution before releasing held amounts | The system shall require a documented independent resolution before releasing held amounts. Acceptance: AC-095 (Section 22). Trace: Tables: disputes; API: API-QLT-020; UI: UI-QLT-04 |


### 7.12 M12 Collection and delivery

Capabilities — shipments, cargo, handoffs, proofs. Dependencies — IAM and organization scope.


| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-096 | M | Support buyer pickup, farmer delivery and third-party transport | The system shall support buyer pickup, farmer delivery and third-party transport. Acceptance: AC-096 (Section 22). Trace: Rules: BR-LOG-01; Tables: shipments; API: API-LOG-005; UI: UI-LOG-01 |
| FR-097 | M | Dispatch only allocated lots with a confirmed collection window | The system shall dispatch only allocated lots with a confirmed collection window. Acceptance: AC-097 (Section 22). Trace: Rules: BR-LOG-01; Tables: shipments; API: API-LOG-006; UI: UI-LOG-01 |
| FR-098 | M | Validate scanned lot and quantity against the shipment manifest | The system shall validate scanned lot and quantity against the shipment manifest. Acceptance: AC-098 (Section 22). Trace: Rules: BR-LOG-02; Tables: cargo; API: API-LOG-011; UI: UI-LOG-02 |
| FR-099 | M | Prevent one allocation from being loaded twice | The system shall prevent one allocation from being loaded twice. Acceptance: AC-099 (Section 22). Trace: Rules: BR-LOG-02; Tables: cargo; API: API-LOG-010; UI: UI-LOG-02 |
| FR-100 | M | Record named custody changes at pickup and arrival | The system shall record named custody changes at pickup and arrival. Acceptance: AC-100 (Section 22). Trace: Tables: handoffs; API: API-LOG-016; UI: UI-LOG-03 |
| FR-101 | M | Confirm receipt separately from quality acceptance | The system shall confirm receipt separately from quality acceptance. Acceptance: AC-101 (Section 22). Trace: Tables: handoffs; API: API-LOG-015; UI: UI-LOG-03 |
| FR-102 | M | Capture delivery proof or a documented failed attempt | The system shall capture delivery proof or a documented failed attempt. Acceptance: AC-102 (Section 22). Trace: Tables: proofs; API: API-LOG-020; UI: UI-LOG-04 |
| FR-103 | M | Verify recipient authority before final delivery status | The system shall verify recipient authority before final delivery status. Acceptance: AC-103 (Section 22). Trace: Tables: proofs; API: API-LOG-019; UI: UI-LOG-04 |


### 7.13 M13 Deposits and final settlement

Capabilities — intents, payments, invoices, refunds. Dependencies — IAM and organization scope.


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


### 7.14 M14 Reputation and case management

Capabilities — reviews, scores, complaints, appeals. Dependencies — IAM and organization scope.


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


### 7.15 M15 Harvest alerts and Telegram

Capabilities — subscriptions, notifications, deliveries, chat links. Dependencies — IAM and organization scope.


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


### 7.16 M16 Analytics and governance

Capabilities — reports, audits, events, exports. Dependencies — IAM and organization scope.


| Req ID | Prio | Requirement Title | Detailed Functional Specification |
|---|---|---|---|
| FR-130 | M | Distinguish forecast, committed, measured, accepted and paid quantities in reports | The system shall distinguish forecast, committed, measured, accepted and paid quantities in reports. Acceptance: AC-130 (Section 22). Trace: Rules: BR-GOV-01; Tables: reports; API: API-GOV-004; UI: UI-GOV-01 |
| FR-131 | M | Limit exports to authorized organizations and fields | The system shall limit exports to authorized organizations and fields. Acceptance: AC-131 (Section 22). Trace: Rules: BR-GOV-01; Tables: reports; API: API-GOV-003; UI: UI-GOV-01 |
| FR-132 | M | Record each restricted approval and override without storing raw credentials | The system shall record each restricted approval and override without storing raw credentials. Acceptance: AC-132 (Section 22). Trace: Rules: BR-GOV-02; Tables: audits; API: API-GOV-009; UI: UI-GOV-02 |
| FR-133 | M | Prevent operational deletion of financial evidence | The system shall prevent operational deletion of financial evidence. Acceptance: AC-133 (Section 22). Trace: Rules: BR-GOV-02; Tables: audits; API: API-GOV-008; UI: UI-GOV-02 |
| FR-134 | M | Authenticate and deduplicate partner events before changing trade state | The system shall authenticate and deduplicate partner events before changing trade state. Acceptance: AC-134 (Section 22). Trace: Tables: events; API: API-GOV-013; UI: UI-GOV-03 |
| FR-135 | M | Detect payload conflicts under the same event key | The system shall detect payload conflicts under the same event key. Acceptance: AC-135 (Section 22). Trace: Tables: events; API: API-GOV-012; UI: UI-GOV-03 |
| FR-136 | M | Produce private Khmer-compatible CSV and PDF exports with reproducible cutoffs | The system shall produce private Khmer-compatible CSV and PDF exports with reproducible cutoffs. Acceptance: AC-136 (Section 22). Trace: Tables: exports; API: API-GOV-017; UI: UI-GOV-04 |
| FR-137 | M | Recheck authority and expiry on retrieval | The system shall recheck authority and expiry on retrieval. Acceptance: AC-137 (Section 22). Trace: Tables: exports; API: API-GOV-016; UI: UI-GOV-04 |


# 8. Business Rules

Apply these controls to every organization, including imported transactions. The examples use synthetic prices and fixture policies.


### 8.1 Business Rule Register


| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-IAM-01 | Users | Verify a phone or linked Telegram identity before permitting trade. Two retries for the same verified subject return one account. | Revoke active access after suspension. A suspended bidder cannot submit another offer. |
| BR-IAM-02 | Organizations | Distinguish household farmers, cooperatives, individuals and business buyers. An individual buyer can create a personal order without a company account. | Suspend new trading while preserving existing obligations. Suspension blocks a new listing but leaves settlement history available. |
| BR-FAR-01 | Farms | Register each producing farm under a verified seller. An approved producer can publish two farms with separate identities. | Expose only the approved public location. Searching for mangoes returns a commune without the exact farm pin. |
| BR-FAR-02 | Plots | Maintain plot areas and unique local block codes. The same farm cannot register plot P01 twice. | Retain historical crop links after plot retirement. A retired plot cannot start a new season but prior deliveries remain traceable. |
| BR-FAR-04 | Mandates | Constrain cooperative selling to signed scope and quantities. A mango-only mandate cannot publish a rice offer. | Stop new commitments immediately upon revocation. Existing signed agreements remain assigned for resolution. |
| BR-CRP-01 | Crops | Maintain bilingual product and variety definitions with base units. Two mango varieties retain separate catalog IDs. | Preserve historical specifications when a variety is retired. A prior sale retains its original grade labels. |
| BR-CRP-02 | Seasons | Link each growing season to one source plot and variety. An area of 3 ha fails against a 2 ha plot. | Block closure until harvest quantities and open commitments reconcile. One unresolved promise prevents normal closure. |
| BR-HVT-01 | Forecasts | Publish a farmer-confirmed expected quantity and harvest window. 10,000 kg at a 10% reserve exposes at most 9,000 kg for advance commitments. | Retain prior forecasts and identify changed delivery windows. Moving 15 January to 22 January produces one dated revision notice. |
| BR-HVT-02 | Supply pools | Calculate shared availability across direct and cooperative listings. 9,000 kg capacity less 2,000 kg committed leaves 7,000 kg available. | Freeze new commitments when revised capacity is insufficient. A cap of 1,800 kg against 2,000 kg promised displays zero available and 200 kg at risk. |
| BR-HVT-04 | Readiness | Require a farmer action before announcing harvest readiness. Reaching the forecast date alone creates no ready alert. | Notify affected buyers when readiness is withdrawn. A withdrawal removes the ready badge and queues a correction. |
| BR-MKT-01 | Listings | Publish quantity, minimum, grade, asking price and harvest window. A buyer sees USD 0.50 per kg, minimum 500 kg and expected 15 January for L17. | Pause new orders without deleting confirmed commitments. A paused listing cannot accept new holds. |

8.1 Business Rule Register


| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-MKT-02 | Listing media | Label each approved image with its observation date. A December field photograph is not labeled as January harvested stock. | Remove rejected media from public delivery. A revoked asset cannot be fetched through an old public reference. |
| BR-SRC-01 | Requests | Allow a buyer to publish demand by quantity, grade and required date. A wholesaler can request 2,000 kg for 15 January. | Close filled requests to new proposals. A closed request rejects a further response. |
| BR-SRC-02 | Matches | Explain each listing match by product, coverage and timing. A listing covering only half the requested quantity is marked partial. | Suppress dismissed recommendations without blocking direct search. A dismissed farm remains accessible by explicit lookup. |
| BR-SRC-04 | Price bulletins | Calculate the median only over approved comparable observations. USD 0.45, 0.50 and 0.60 per kg produce USD 0.50 per kg. | Show insufficient evidence or stale status explicitly. Two observations below the proposed minimum of three show no benchmark. |
| BR-NEG-01 | Offers | Validate proposed price, minimum quantity and expiry. A 400 kg offer fails a 500 kg minimum. | Recheck available capacity when a seller accepts. An otherwise valid offer cannot acquire already committed quantity. |
| BR-NEG-02 | Counters | Preserve each counteroffer as a new immutable revision. A USD 0.48 counter keeps the initial USD 0.45 offer visible to both parties. | Accept only the latest unexpired revision. Acceptance of a superseded price returns a conflict. |
| BR-NEG-04 | Bids | Keep competing bidder identities and private offers confidential. A bidder cannot view another company's confidential bid. | Require an atomic capacity hold before declaring the winning allocation. Replaying an award produces one hold and one winner. |
| BR-RES-01 | Reservations | Reserve inventory atomically under the shared crop pool. Two requests for the final 500 kg yield only one successful hold. | Release an unconfirmed hold exactly once at timeout. A second expiry worker changes available quantity by zero. |
| BR-RES-02 | Orders | Create one order from an active hold and frozen terms. Replaying O17 returns one order for 2,000 kg at USD 0.50. | Apply cancellation terms by order state and evidence. A paid order requires a reviewed deposit disposition before final cancellation. |
| BR-RES-04 | Allocations | Match forward commitments to measured lots before selling surplus. A protected 1,800 kg obligation takes precedence over new spot stock. | Prevent a physical lot being assigned beyond its usable balance. A second allocation exceeding available kilograms is rejected. |
| BR-AGR-01 | Agreements | Freeze variety, grade, unit, tolerance, price, location and remedy terms for review. The contract records USD 1,000 expected value and USD 200 deposit at 20%. | Require both parties to accept the same digest before activation. Acceptance of different versions leaves the agreement pending. |
| BR-AGR-02 | Acceptances | Preserve actor, party, revision, language and time of acceptance. Two actions from one party cannot replace the other party's consent. | Route post-activation withdrawal to formal cancellation review. An attempted withdrawal leaves the active record intact. |
| BR-AGR-03 | Amendments | Identify changed fields and effects on delivery and money. A 200 kg reduction displays a USD 100 provisional decrease. | Apply revisions only after both authorized parties agree. One approval leaves the original quantity effective. |

8.1 Business Rule Register


| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-LOT-01 | Lots | Assign unique lot codes to actual picked produce. Two lots picked on the same day retain separate QR references. | Release measured usable supply only after reconciliation. Unallocated kilograms from active forward obligations cannot reappear as spot supply. |
| BR-LOT-02 | Weighings | Subtract tare in a common base unit and reject nonpositive net. 1,850 kg gross less 50 kg tare yields 1,800 kg net. | Correct readings through a linked revision. Changing tare creates a new reading with the original retained. |
| BR-QLT-01 | Inspections | Use the contract grade scheme and named inspector on each inspection. A later change to a grade template cannot alter the agreed standard. | Capture observation evidence before issuing a decision. A required but missing finding blocks sign-off. |
| BR-QLT-02 | Findings | Record measured or observed findings per agreed criterion. A size objection refers to its specific contract criterion. | Retain both versions of a corrected observation. Reviewers can distinguish the original finding and the correction. |
| BR-QLT-03 | Decisions | Require accepted, rejected and pending quantities to reconcile to presented net. 1,700 kg accepted plus 100 kg rejected reconciles to 1,800 kg. | Prevent final billing of unresolved quantities. 100 kg pending contributes zero final payable quantity. |
| BR-LOG-01 | Shipments | Support buyer pickup, farmer delivery and third-party transport. Pickup has zero automatically added freight in the pilot. | Dispatch only allocated lots with a confirmed collection window. An unmapped shipment cannot leave the farm. |
| BR-LOG-02 | Cargo | Validate scanned lot and quantity against the shipment manifest. Scanning a lot from a different seller fails. | Prevent one allocation from being loaded twice. A repeated scan adds zero kilograms. |
| BR-PAY-01 | Intents | Generate a dynamic KHQR request for the exact approved deposit or balance. The initial H17 deposit request is USD 200, separate from final settlement. | Reconcile an expired intent before creating a new payable attempt. A late verified transfer enters review without restoring sold capacity. |
| BR-PAY-02 | Payments | Apply only verified transfers or authorized cash receipts. A screenshot cannot confirm a deposit. | Deduplicate by provider, receiver and transfer reference. Two matching notifications post one USD 200 receipt. |
| BR-PAY-03 | Invoices | Invoice accepted quantities plus agreed fees less available deposit. 1,700 kg at USD 0.50 plus USD 30 freight less USD 200 yields USD 680 due. | Preserve issued documents through linked adjustments. A completed invoice cannot be overwritten. |
| BR-PAY-04 | Refunds | Limit refunds to independently approved remaining balances. A USD 201 refund on a USD 200 deposit fails. | Reconcile uncertain payouts before retrying. Duplicate payout confirmation leaves one refund. |
| BR-RAT-01 | Reviews | Allow reciprocal reviews only after a completed trade. One buyer can rate a completed order once from one to five stars. | Keep removed review evidence outside the public profile. A hidden review ceases to affect the displayed score. |
| BR-RAT-02 | Scores | Compute ratings only from eligible reviews. Scores 5, 4 and 3 produce 4.00 from three ratings. | Distinguish an unrated account from a zero score. A new seller shows no ratings yet. |

8.1 Business Rule Register


| Rule ID | Rule Name | Mandatory Specification | Exceptions and Governance |
|---|---|---|---|
| BR-ALT-01 | Subscriptions | Link an authorized Telegram chat or in-app inbox by explicit consent. Linking a buyer account never binds a different person's chat. | Stop optional sends after withdrawal. Queued harvest promotions are suppressed on revocation. |
| BR-ALT-02 | Notifications | Notify eligible buyers of a harvest window, date change or farmer readiness. A seven-day reminder and a ready event have different identities. | Record acknowledgment separately from message delivery. Telegram acceptance alone never acknowledges a buyer's decision. |
| BR-ALT-03 | Deliveries | Use durable retries for transient notification failures. An outage preserves the buyer inbox and does not cancel the order. | Suppress stale sends when a newer revision supersedes the message. An old 15 January reminder is suppressed after a verified move to 22 January. |
| BR-GOV-01 | Reports | Distinguish forecast, committed, measured, accepted and paid quantities in reports. The reference trade shows 2,000 kg original, 1,800 kg measured and 1,700 kg accepted. | Limit exports to authorized organizations and fields. A public demand report excludes exact farm pins and private buyer contacts. |
| BR-GOV-02 | Audits | Record each restricted approval and override without storing raw credentials. A capacity correction records actor, justification and previous reference. | Prevent operational deletion of financial evidence. An administrator cannot erase posted transfer records. |


### 8.2 Capacity and settlement examples

The forecast ceiling equals estimated saleable weight multiplied by one minus reserve rate and rounded down to the base precision. Available quantity equals the greater of zero and ceiling less held, committed, consumed and blocked quantities. The four deductions are mutually exclusive. Move dispatched commitments to consumed on handover. Keep returned produce unavailable until a new inspection permits release.

During partial picking keep a single season ceiling. Measured lots provide physical backing within that ceiling. At final close replace it with total actual eligible yield including prior dispatches. Never add the full forecast to picked lots. Ready orders also require unallocated released stock. A rejected portion remains in custody records until disposition.

A hold expires at the server deadline. Conversion transfers the hold to a provisional commitment with a stated signing and payment deadline. Missing that deadline cancels the provisional commitment unless a payment inquiry is unresolved. Resolve uncertain funds before releasing capacity. A signed active agreement requires a mutually accepted amendment or documented cancellation under its terms.


### 8.3 Trading routes

Fixed price checkout, accepted negotiation and successful auction award all use the same claim operation. Make a counteroffer supersede its predecessor. Reject seller self-bids, bids below the floor and prices off the declared increment. Award one full eligible quantity by descending unit price, earliest receipt and ascending ID. If no candidate fits, close unfilled. No partial award without fresh consent.

Household checkout may use the seller's published ready-stock terms with immediate acceptance and no deposit. A COD carrier records a cash receipt and outstanding remittance. Finance clears it only against verified handover. A collector shortage remains a carrier exception and shall never create a second buyer charge.


# 9. Non-Functional Requirements

Non-functional requirements are measurable. Targets marked "Proposed" are ICT BMC proposals pending stakeholder confirmation (Appendix M). The reference workload for performance targets is defined in NFR rows "Concurrent users" and "Large dataset handling". Security requirements are specified separately in Section 19.


### 9.1 Quality Attribute Requirements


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

9.1 Quality Attribute Requirements


| NFR ID | Category | Attribute | Measurable Requirement Specification |
|---|---|---|---|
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

9.1 Quality Attribute Requirements


| NFR ID | Category | Attribute | Measurable Requirement Specification |
|---|---|---|---|
| NFR-38 | Maintainability | Contracts | Pass all enabled bank, mapping and notification adapter fixtures before each release. |
| NFR-39 | Maintainability | Rollback | Demonstrate a compatible application rollback within 15 minutes without losing in-flight keys. |
| NFR-40 | Deployment | Hosting profiles | Deploy cloud and on-premises pilot profiles from pinned images with zero embedded credentials. |
| NFR-41 | Supportability | Trace search | Resolve a sampled failed trade to the responsible event within five minutes without exposing contact text. |


### 9.2 Language, quantities and currency


| ID | Requirement |
|---|---|
| LOC-01 | The system shall default to Khmer, retain the preference and show both localized crop names on bilingual receipts. |
| LOC-02 | The system shall accept Khmer and Latin numerals, normalize digits before validation and reject ambiguous separators. |
| LOC-03 | The system shall store UTC instants and evaluate local business dates in Asia/Phnom_Penh. Preserve date-only harvest windows without shifting them. |
| LOC-04 | The system shall use exact decimals, round half up at line total to two places for USD and whole riel for KHR, and sum rounded lines. |
| LOC-05 | The system shall retain the quoted unit, base quantity and conversion factor. A tonne equals 1,000 kg. Reject unweighed sacks without an approved conversion. |
| LOC-06 | The system shall record source, effective time and direction for an approved exchange rate. Expired quotes require renewed consent. |


# 10. Database Design


### 10.1 Ownership and identity

Use immutable opaque IDs. Enforce unique active provider identities and organization memberships. Personal buyers receive a private scope. Restrict cross-organization reads to a public listing projection or an explicit trade-party relationship. Composite ownership constraints shall reject a plot attached to an unrelated farm.


### 10.2 Normalized PostgreSQL Table Specifications

The data dictionary defines 64 tables. Each table lists its standard columns followed by table-specific columns; audit and versioning columns follow the kind definitions in Section 10.1. Store original transaction evidence and use tenant-scoped foreign keys. Current balances can be rebuilt from posted movements.


#### 10.2.1 users

Users for marketplace access. Module: M01 Marketplace access. Kind: master.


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


#### 10.2.2 organizations

Organizations for marketplace access. Module: M01 Marketplace access. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| kind | TEXT | - | N | - | Kind. |
| name_km | TEXT | - | N | - | Name km. |
| name_en | TEXT | - | N | - | Name en. |
| region | TEXT | - | N | - | Region. |
| active | BOOLEAN | - | N | - | Active. |
| base_currency | TEXT | - | N | - | Base currency. |


#### 10.2.3 memberships

Memberships for marketplace access. Module: M01 Marketplace access. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| user_id | UUID | FK→users; IDX | N | - | Reference to users in this network. |
| organization_id | UUID | FK→organizations; IDX | N | - | Reference to organizations in this network. |
| role_code | TEXT | IDX | N | - | Role code. |
| starts_at | TIMESTAMPTZ | IDX | N | - | Starts at. UTC instant. |
| ends_at | TIMESTAMPTZ | IDX | Y | - | Ends at. UTC instant. |


#### 10.2.4 verifications

Verifications for marketplace access. Module: M01 Marketplace access. Kind: doc. Status transitions: Appendix H.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version, doc_no and status. |
| organization_id | UUID | FK→organizations; IDX | N | - | Reference to organizations in this network. |
| evidence_ref | TEXT | IDX | N | - | Evidence ref. |
| review_by | UUID | FK→users; IDX | Y | - | Reference to users in this network. |
| reason | TEXT | - | Y | - | Reason. |
| expires_on | DATE | - | Y | - | Expires on. |


#### 10.2.5 farms

Farms for farms and cooperative mandates. Module: M02 Farms and cooperative mandates. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| organization_id | UUID | FK→organizations; IDX | N | - | Reference to organizations in this network. |
| display_name | TEXT | - | N | - | Display name. |
| province | TEXT | - | N | - | Province. |
| district | TEXT | - | N | - | District. |
| commune | TEXT | - | N | - | Commune. |
| public_area | TEXT | - | N | - | Public area. |
| verified | BOOLEAN | - | N | - | Verified. |


#### 10.2.6 plots

Plots for farms and cooperative mandates. Module: M02 Farms and cooperative mandates. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| farm_id | UUID | FK→farms; IDX | N | - | Reference to farms in this network. |
| plot_code | TEXT | IDX | N | - | Plot code. |
| area_ha | NUMERIC(18,6) | - | N | - | Area ha. Record source precision and unit. |
| land_ref | TEXT | IDX | Y | - | Land ref. |
| active | BOOLEAN | - | N | - | Active. |


#### 10.2.7 locations

Locations for farms and cooperative mandates. Module: M02 Farms and cooperative mandates. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| farm_id | UUID | FK→farms; IDX | N | - | Reference to farms in this network. |
| latitude | NUMERIC(18,8) | - | N | - | Latitude. Store exact rate at event time. |
| longitude | NUMERIC(18,8) | - | N | - | Longitude. Store exact rate at event time. |
| instructions | TEXT | - | Y | - | Instructions. |
| permitted_from | TIMESTAMPTZ | - | Y | - | Permitted from. UTC instant. |
| consent_ref | TEXT | IDX | Y | - | Consent ref. |


#### 10.2.8 mandates

Mandates for farms and cooperative mandates. Module: M02 Farms and cooperative mandates. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| farm_id | UUID | FK→farms; IDX | N | - | Reference to farms in this network. |
| agent_id | UUID | FK→organizations; IDX | N | - | Reference to organizations in this network. |
| crop_scope | JSONB | - | N | - | Crop scope. |
| starts_on | DATE | - | N | - | Starts on. |
| ends_on | DATE | - | N | - | Ends on. |
| limits | JSONB | - | N | - | Limits. |


#### 10.2.9 crops

Crops for crop seasons and field updates. Module: M03 Crop seasons and field updates. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| name_km | TEXT | - | N | - | Name km. |
| name_en | TEXT | - | N | - | Name en. |
| variety | TEXT | - | N | - | Variety. |
| base_unit | TEXT | - | N | - | Base unit. |
| grade_scheme | JSONB | - | N | - | Grade scheme. |


#### 10.2.10 seasons

Seasons for crop seasons and field updates. Module: M03 Crop seasons and field updates. Kind: doc. Status transitions: Appendix H.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version, doc_no and status. |
| plot_id | UUID | FK→plots; IDX | N | - | Reference to plots in this network. |
| crop_id | UUID | FK→crops; IDX | N | - | Reference to crops in this network. |
| planted_on | DATE | - | N | - | Planted on. |
| area_ha | NUMERIC(18,6) | - | N | - | Area ha. Record source precision and unit. |
| owner_id | UUID | FK→users; IDX | N | - | Reference to users in this network. |


#### 10.2.11 observations

Observations for crop seasons and field updates. Module: M03 Crop seasons and field updates. Kind: ledger.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "ledger": UUID id, tenant_id, created_at, created_by, organization scope as applicable; immutable event. |
| season_id | UUID | FK→seasons; IDX | N | - | Reference to seasons in this network. |
| stage | TEXT | - | N | - | Stage. |
| observed_on | DATE | - | N | - | Observed on. |
| note | TEXT | - | Y | - | Note. |
| photo_ref | TEXT | IDX | Y | - | Photo ref. |
| actor_id | UUID | FK→users; IDX | N | - | Reference to users in this network. |
| prior_id | UUID | FK→observations; IDX | Y | - | Reference to observations in this network. |


#### 10.2.12 milestones

Milestones for crop seasons and field updates. Module: M03 Crop seasons and field updates. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| season_id | UUID | FK→seasons; IDX | N | - | Reference to seasons in this network. |
| kind | TEXT | - | N | - | Kind. |
| target_on | DATE | - | N | - | Target on. |
| owner_id | UUID | FK→users; IDX | N | - | Reference to users in this network. |
| completed_at | TIMESTAMPTZ | IDX | Y | - | Completed at. UTC instant. |


#### 10.2.13 forecasts

Forecasts for harvest forecasting and capacity. Module: M04 Harvest forecasting and capacity. Kind: doc. Status transitions: Appendix H.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version, doc_no and status. |
| season_id | UUID | FK→seasons; IDX | N | - | Reference to seasons in this network. |
| revision | INTEGER | - | N | - | Revision. |
| start_on | DATE | - | N | - | Start on. |
| end_on | DATE | - | N | - | End on. |
| estimate | NUMERIC(18,6) | - | N | - | Estimate. Record source precision and unit. |
| reserve_rate | NUMERIC(18,8) | - | N | - | Reserve rate. Store exact rate at event time. |
| source | TEXT | - | N | - | Source. |
| confirmed_at | TIMESTAMPTZ | IDX | Y | - | Confirmed at. UTC instant. |
| prior_id | UUID | FK→forecasts; IDX | Y | - | Reference to forecasts in this network. |
| method_notes | TEXT | - | Y | - | Method notes. |


#### 10.2.14 supply_pools

Supply pools for harvest forecasting and capacity. Module: M04 Harvest forecasting and capacity. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| season_id | UUID | FK→seasons; IDX | N | - | Reference to seasons in this network. |
| forecast_id | UUID | FK→forecasts; IDX | N | - | Reference to forecasts in this network. |
| phase | TEXT | - | N | - | Phase. |
| cap | NUMERIC(18,6) | - | N | - | Cap. Record source precision and unit. |
| held | NUMERIC(18,6) | - | N | - | Held. Record source precision and unit. |
| committed | NUMERIC(18,6) | - | N | - | Committed. Record source precision and unit. |
| consumed | NUMERIC(18,6) | - | N | - | Consumed. Record source precision and unit. |
| blocked | NUMERIC(18,6) | - | N | - | Blocked. Record source precision and unit. |
| seq | INTEGER | - | N | - | Seq. |
| revision | INTEGER | - | N | - | Revision. |


#### 10.2.15 shortfalls

Shortfalls for harvest forecasting and capacity. Module: M04 Harvest forecasting and capacity. Kind: doc. Status transitions: Appendix H.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version, doc_no and status. |
| pool_id | UUID | FK→supply_pools; IDX | N | - | Reference to supply pools in this network. |
| agreement_id | UUID | FK→agreements; IDX | N | - | Reference to agreements in this network. |
| deficit | NUMERIC(18,6) | - | N | - | Deficit. Record source precision and unit. |
| proposal | JSONB | - | N | - | Proposal. |
| decision | TEXT | - | Y | - | Decision. |
| due_at | TIMESTAMPTZ | IDX | N | - | Due at. UTC instant. |
| resolution_ref | TEXT | IDX | Y | - | Resolution ref. |


#### 10.2.16 readiness

Readiness for harvest forecasting and capacity. Module: M04 Harvest forecasting and capacity. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| forecast_id | UUID | FK→forecasts; IDX | N | - | Reference to forecasts in this network. |
| evidence_ref | TEXT | IDX | Y | - | Evidence ref. |
| available_on | DATE | - | N | - | Available on. |
| confirmed_by | UUID | FK→users; IDX | N | - | Reference to users in this network. |
| confirmed_at | TIMESTAMPTZ | IDX | N | - | Confirmed at. UTC instant. |


#### 10.2.17 listings

Listings for produce listings and discovery. Module: M05 Produce listings and discovery. Kind: doc. Status transitions: Appendix H.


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


#### 10.2.18 listing_media

Listing media for produce listings and discovery. Module: M05 Produce listings and discovery. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| listing_id | UUID | FK→listings; IDX | N | - | Reference to listings in this network. |
| object_ref | TEXT | IDX | N | - | Object ref. |
| checksum | TEXT | - | N | - | Checksum. |
| caption | TEXT | - | N | - | Caption. |
| taken_on | DATE | - | N | - | Taken on. |
| visibility | TEXT | - | N | - | Visibility. |


#### 10.2.19 searches

Searches for produce listings and discovery. Module: M05 Produce listings and discovery. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| buyer_id | UUID | FK→organizations; IDX | Y | - | Reference to organizations in this network. |
| filters | JSONB | - | N | - | Filters. |
| sort_order | TEXT | - | N | - | Sort order. |
| result_count | INTEGER | - | N | - | Result count. |
| searched_at | TIMESTAMPTZ | IDX | N | - | Searched at. UTC instant. |


#### 10.2.20 watchlists

Watchlists for produce listings and discovery. Module: M05 Produce listings and discovery. Kind: master.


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


#### 10.2.21 requests

Requests for buyer demand and market prices. Module: M06 Buyer demand and market prices. Kind: doc. Status transitions: Appendix H.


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


#### 10.2.22 matches

Matches for buyer demand and market prices. Module: M06 Buyer demand and market prices. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| request_id | UUID | FK→requests; IDX | N | - | Reference to requests in this network. |
| listing_id | UUID | FK→listings; IDX | N | - | Reference to listings in this network. |
| reasons | JSONB | - | N | - | Reasons. |
| score | NUMERIC(18,8) | - | N | - | Score. Store exact rate at event time. |
| matched_at | TIMESTAMPTZ | IDX | N | - | Matched at. UTC instant. |


#### 10.2.23 price_samples

Price samples for buyer demand and market prices. Module: M06 Buyer demand and market prices. Kind: master.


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


#### 10.2.24 price_bulletins

Price bulletins for buyer demand and market prices. Module: M06 Buyer demand and market prices. Kind: master.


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


#### 10.2.25 offers

Offers for offers and competitive bidding. Module: M07 Offers and competitive bidding. Kind: doc. Status transitions: Appendix H.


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


#### 10.2.26 counters

Counters for offers and competitive bidding. Module: M07 Offers and competitive bidding. Kind: master.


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


#### 10.2.27 auctions

Auctions for offers and competitive bidding. Module: M07 Offers and competitive bidding. Kind: doc. Status transitions: Appendix H.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version, doc_no and status. |
| listing_id | UUID | FK→listings; IDX | N | - | Reference to listings in this network. |
| opens_at | TIMESTAMPTZ | IDX | N | - | Opens at. UTC instant. |
| closes_at | TIMESTAMPTZ | IDX | N | - | Closes at. UTC instant. |
| minimum_rate | NUMERIC(18,4) | - | N | - | Minimum rate. In document currency. |
| increment | NUMERIC(18,4) | - | N | - | Increment. In document currency. |
| tie_rule | TEXT | - | N | - | Tie rule. |


#### 10.2.28 bids

Bids for offers and competitive bidding. Module: M07 Offers and competitive bidding. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| auction_id | UUID | FK→auctions; IDX | N | - | Reference to auctions in this network. |
| buyer_id | UUID | FK→organizations; IDX | N | - | Reference to organizations in this network. |
| amount | NUMERIC(18,4) | - | N | - | Amount. In document currency. |
| quantity | NUMERIC(18,6) | - | N | - | Quantity. Record source precision and unit. |
| submitted_at | TIMESTAMPTZ | IDX | N | - | Submitted at. UTC instant. |
| sequence | INTEGER | - | N | - | Sequence. |


#### 10.2.29 reservations

Reservations for advance reservations and orders. Module: M08 Advance reservations and orders. Kind: doc. Status transitions: Appendix H.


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


#### 10.2.30 orders

Orders for advance reservations and orders. Module: M08 Advance reservations and orders. Kind: doc. Status transitions: Appendix H.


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


#### 10.2.31 order_lines

Order lines for advance reservations and orders. Module: M08 Advance reservations and orders. Kind: master.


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


#### 10.2.32 allocations

Allocations for advance reservations and orders. Module: M08 Advance reservations and orders. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| reservation_id | UUID | FK→reservations; IDX | N | - | Reference to reservations in this network. |
| lot_id | UUID | FK→lots; IDX | N | - | Reference to lots in this network. |
| quantity | NUMERIC(18,6) | - | N | - | Quantity. Record source precision and unit. |
| committed_at | TIMESTAMPTZ | IDX | N | - | Committed at. UTC instant. |
| released_at | TIMESTAMPTZ | IDX | Y | - | Released at. UTC instant. |
| operation_key | TEXT | - | N | - | Operation key. |


#### 10.2.33 agreements

Agreements for farm purchase agreements. Module: M09 Farm purchase agreements. Kind: doc. Status transitions: Appendix H.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version, doc_no and status. |
| order_id | UUID | FK→orders; IDX | N | - | Reference to orders in this network. |
| revision | INTEGER | - | N | - | Revision. |
| terms | JSONB | - | N | - | Terms. |
| digest | TEXT | - | N | - | Digest. |
| deposit_rate | NUMERIC(18,8) | - | N | - | Deposit rate. Store exact rate at event time. |
| currency | TEXT | - | N | - | Currency. |
| effective_at | TIMESTAMPTZ | IDX | Y | - | Effective at. UTC instant. |


#### 10.2.34 acceptances

Acceptances for farm purchase agreements. Module: M09 Farm purchase agreements. Kind: ledger.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "ledger": UUID id, tenant_id, created_at, created_by, organization scope as applicable; immutable event. |
| agreement_id | UUID | FK→agreements; IDX | N | - | Reference to agreements in this network. |
| actor_id | UUID | FK→users; IDX | N | - | Reference to users in this network. |
| party_id | UUID | FK→organizations; IDX | N | - | Reference to organizations in this network. |
| digest | TEXT | - | N | - | Digest. |
| method | TEXT | - | N | - | Method. |
| accepted_at | TIMESTAMPTZ | IDX | N | - | Accepted at. UTC instant. |
| evidence_ref | TEXT | IDX | N | - | Evidence ref. |
| signature_ref | TEXT | IDX | Y | - | Signature ref. |


#### 10.2.35 amendments

Amendments for farm purchase agreements. Module: M09 Farm purchase agreements. Kind: doc. Status transitions: Appendix H.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version, doc_no and status. |
| agreement_id | UUID | FK→agreements; IDX | N | - | Reference to agreements in this network. |
| prior_hash | TEXT | - | N | - | Prior hash. |
| new_terms | JSONB | - | N | - | New terms. |
| reason | TEXT | - | N | - | Reason. |
| proposed_at | TIMESTAMPTZ | IDX | N | - | Proposed at. UTC instant. |
| decision_at | TIMESTAMPTZ | IDX | Y | - | Decision at. UTC instant. |


#### 10.2.36 schedules

Schedules for farm purchase agreements. Module: M09 Farm purchase agreements. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| agreement_id | UUID | FK→agreements; IDX | N | - | Reference to agreements in this network. |
| window_start | TIMESTAMPTZ | - | N | - | Window start. UTC instant. |
| window_end | TIMESTAMPTZ | - | N | - | Window end. UTC instant. |
| qty | NUMERIC(18,6) | - | N | - | Qty. Record source precision and unit. |
| destination | TEXT | - | N | - | Destination. |
| grade | TEXT | - | N | - | Grade. |


#### 10.2.37 lots

Lots for harvest lots and traceability. Module: M10 Harvest lots and traceability. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| season_id | UUID | FK→seasons; IDX | N | - | Reference to seasons in this network. |
| harvest_on | DATE | - | N | - | Harvest on. |
| grade | TEXT | - | N | - | Grade. |
| lot_code | TEXT | IDX | N | - | Lot code. |
| measured | NUMERIC(18,6) | - | N | - | Measured. Record source precision and unit. |
| usable | NUMERIC(18,6) | - | N | - | Usable. Record source precision and unit. |
| location | TEXT | - | N | - | Location. |
| state | TEXT | - | N | - | State. |
| pool_id | UUID | FK→supply_pools; IDX | N | - | Reference to supply pools in this network. |


#### 10.2.38 weighings

Weighings for harvest lots and traceability. Module: M10 Harvest lots and traceability. Kind: ledger.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "ledger": UUID id, tenant_id, created_at, created_by, organization scope as applicable; immutable event. |
| lot_id | UUID | FK→lots; IDX | N | - | Reference to lots in this network. |
| gross | NUMERIC(18,6) | - | N | - | Gross. Record source precision and unit. |
| tare | NUMERIC(18,6) | - | N | - | Tare. Record source precision and unit. |
| net | NUMERIC(18,6) | - | N | - | Net. Record source precision and unit. |
| unit | TEXT | - | N | - | Unit. |
| device_ref | TEXT | IDX | N | - | Device ref. |
| measured_at | TIMESTAMPTZ | IDX | N | - | Measured at. UTC instant. |
| supersedes_id | UUID | FK→weighings; IDX | Y | - | Reference to weighings in this network. |


#### 10.2.39 movements

Movements for harvest lots and traceability. Module: M10 Harvest lots and traceability. Kind: ledger.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "ledger": UUID id, tenant_id, created_at, created_by, organization scope as applicable; immutable event. |
| lot_id | UUID | FK→lots; IDX | N | - | Reference to lots in this network. |
| delta | NUMERIC(18,6) | - | N | - | Delta. Record source precision and unit. |
| reason | TEXT | - | N | - | Reason. |
| location | TEXT | - | N | - | Location. |
| event_key | TEXT | - | N | - | Event key. |
| at_time | TIMESTAMPTZ | - | N | - | At time. UTC instant. |
| reversal_id | UUID | FK→movements; IDX | Y | - | Reference to movements in this network. |


#### 10.2.40 lot_links

Lot links for harvest lots and traceability. Module: M10 Harvest lots and traceability. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| parent_id | UUID | FK→lots; IDX | N | - | Reference to lots in this network. |
| child_id | UUID | FK→lots; IDX | N | - | Reference to lots in this network. |
| quantity | NUMERIC(18,6) | - | N | - | Quantity. Record source precision and unit. |
| event_ref | TEXT | IDX | N | - | Event ref. |


#### 10.2.41 inspections

Inspections for grading and quantity acceptance. Module: M11 Grading and quantity acceptance. Kind: doc. Status transitions: Appendix H.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version, doc_no and status. |
| lot_id | UUID | FK→lots; IDX | N | - | Reference to lots in this network. |
| order_id | UUID | FK→orders; IDX | N | - | Reference to orders in this network. |
| inspector_id | UUID | FK→users; IDX | N | - | Reference to users in this network. |
| scheme_rev | TEXT | - | N | - | Scheme rev. |
| inspected_at | TIMESTAMPTZ | IDX | N | - | Inspected at. UTC instant. |
| evidence_ref | TEXT | IDX | Y | - | Evidence ref. |
| submitted_at | TIMESTAMPTZ | IDX | Y | - | Submitted at. UTC instant. |


#### 10.2.42 findings

Findings for grading and quantity acceptance. Module: M11 Grading and quantity acceptance. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| inspection_id | UUID | FK→inspections; IDX | N | - | Reference to inspections in this network. |
| criterion | TEXT | - | N | - | Criterion. |
| observed | TEXT | - | N | - | Observed. |
| unit | TEXT | - | Y | - | Unit. |
| photo_ref | TEXT | IDX | Y | - | Photo ref. |
| outcome | TEXT | - | N | - | Outcome. |


#### 10.2.43 decisions

Decisions for grading and quantity acceptance. Module: M11 Grading and quantity acceptance. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| inspection_id | UUID | FK→inspections; IDX | N | - | Reference to inspections in this network. |
| accepted | NUMERIC(18,6) | - | N | - | Accepted. Record source precision and unit. |
| rejected | NUMERIC(18,6) | - | N | - | Rejected. Record source precision and unit. |
| pending | NUMERIC(18,6) | - | N | - | Pending. Record source precision and unit. |
| reason | TEXT | - | N | - | Reason. |
| decided_at | TIMESTAMPTZ | IDX | N | - | Decided at. UTC instant. |
| revision | INTEGER | - | N | - | Revision. |


#### 10.2.44 disputes

Disputes for grading and quantity acceptance. Module: M11 Grading and quantity acceptance. Kind: doc. Status transitions: Appendix H.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version, doc_no and status. |
| decision_id | UUID | FK→decisions; IDX | N | - | Reference to decisions in this network. |
| opened_by | UUID | FK→users; IDX | N | - | Reference to users in this network. |
| evidence | JSONB | - | N | - | Evidence. |
| owner_id | UUID | FK→users; IDX | N | - | Reference to users in this network. |
| remedy | TEXT | - | Y | - | Remedy. |
| hold_amount | NUMERIC(18,4) | - | N | - | Hold amount. In document currency. |
| resolution_ref | TEXT | IDX | Y | - | Resolution ref. |


#### 10.2.45 shipments

Shipments for collection and delivery. Module: M12 Collection and delivery. Kind: doc. Status transitions: Appendix H.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version, doc_no and status. |
| order_id | UUID | FK→orders; IDX | N | - | Reference to orders in this network. |
| schedule_id | UUID | FK→schedules; IDX | Y | - | Reference to schedules in this network. |
| mode | TEXT | - | N | - | Mode. |
| origin_ref | TEXT | IDX | N | - | Origin ref. |
| destination_ref | TEXT | IDX | N | - | Destination ref. |
| carrier_id | UUID | FK→users; IDX | Y | - | Reference to users in this network. |
| fee | NUMERIC(18,4) | - | N | - | Fee. In document currency. |
| currency | TEXT | - | N | - | Currency. |
| operation_key | TEXT | - | N | - | Operation key. |


#### 10.2.46 cargo

Cargo for collection and delivery. Module: M12 Collection and delivery. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| shipment_id | UUID | FK→shipments; IDX | N | - | Reference to shipments in this network. |
| lot_id | UUID | FK→lots; IDX | N | - | Reference to lots in this network. |
| quantity | NUMERIC(18,6) | - | N | - | Quantity. Record source precision and unit. |
| package_count | INTEGER | - | N | - | Package count. |
| seal_ref | TEXT | IDX | Y | - | Seal ref. |


#### 10.2.47 handoffs

Handoffs for collection and delivery. Module: M12 Collection and delivery. Kind: ledger.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "ledger": UUID id, tenant_id, created_at, created_by, organization scope as applicable; immutable event. |
| shipment_id | UUID | FK→shipments; IDX | N | - | Reference to shipments in this network. |
| actor_id | UUID | FK→users; IDX | N | - | Reference to users in this network. |
| previous_holder | TEXT | - | N | - | Previous holder. |
| next_holder | TEXT | - | N | - | Next holder. |
| at_time | TIMESTAMPTZ | - | N | - | At time. UTC instant. |
| event_key | TEXT | - | N | - | Event key. |


#### 10.2.48 proofs

Proofs for collection and delivery. Module: M12 Collection and delivery. Kind: ledger.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "ledger": UUID id, tenant_id, created_at, created_by, organization scope as applicable; immutable event. |
| shipment_id | UUID | FK→shipments; IDX | N | - | Reference to shipments in this network. |
| recipient_ref | TEXT | IDX | N | - | Recipient ref. |
| proof_ref | TEXT | IDX | N | - | Proof ref. |
| result | TEXT | - | N | - | Result. |
| captured_at | TIMESTAMPTZ | IDX | N | - | Captured at. UTC instant. |
| reason | TEXT | - | Y | - | Reason. |


#### 10.2.49 intents

Intents for deposits and final settlement. Module: M13 Deposits and final settlement. Kind: doc. Status transitions: Appendix H.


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


#### 10.2.50 payments

Payments for deposits and final settlement. Module: M13 Deposits and final settlement. Kind: ledger.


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


#### 10.2.51 invoices

Invoices for deposits and final settlement. Module: M13 Deposits and final settlement. Kind: doc. Status transitions: Appendix H.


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


#### 10.2.52 refunds

Refunds for deposits and final settlement. Module: M13 Deposits and final settlement. Kind: doc. Status transitions: Appendix H.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version, doc_no and status. |
| payment_id | UUID | FK→payments; IDX | N | - | Reference to payments in this network. |
| reason | TEXT | - | N | - | Reason. |
| amount | NUMERIC(18,4) | - | N | - | Amount. In document currency. |
| approved_by | UUID | FK→users; IDX | Y | - | Reference to users in this network. |
| payout_ref | TEXT | IDX | Y | - | Payout ref. |
| requested_by | UUID | FK→users; IDX | N | - | Reference to users in this network. |


#### 10.2.53 reviews

Reviews for reputation and case management. Module: M14 Reputation and case management. Kind: master.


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


#### 10.2.54 scores

Scores for reputation and case management. Module: M14 Reputation and case management. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| organization_id | UUID | FK→organizations; IDX | N | - | Reference to organizations in this network. |
| eligible_count | INTEGER | - | N | - | Eligible count. |
| sum_points | INTEGER | - | N | - | Sum points. |
| average | NUMERIC(18,8) | - | Y | - | Average. Store exact rate at event time. |
| cutoff | TIMESTAMPTZ | - | N | - | Cutoff. UTC instant. |


#### 10.2.55 complaints

Complaints for reputation and case management. Module: M14 Reputation and case management. Kind: doc. Status transitions: Appendix H.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version, doc_no and status. |
| reporter_id | UUID | FK→users; IDX | N | - | Reference to users in this network. |
| target_ref | TEXT | IDX | N | - | Target ref. |
| category | TEXT | - | N | - | Category. |
| evidence_ref | TEXT | IDX | Y | - | Evidence ref. |
| owner_id | UUID | FK→users; IDX | N | - | Reference to users in this network. |


#### 10.2.56 appeals

Appeals for reputation and case management. Module: M14 Reputation and case management. Kind: doc. Status transitions: Appendix H.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "doc": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version, doc_no and status. |
| complaint_id | UUID | FK→complaints; IDX | N | - | Reference to complaints in this network. |
| requester_id | UUID | FK→users; IDX | N | - | Reference to users in this network. |
| reason | TEXT | - | N | - | Reason. |
| reviewer_id | UUID | FK→users; IDX | Y | - | Reference to users in this network. |
| outcome | TEXT | - | Y | - | Outcome. |


#### 10.2.57 subscriptions

Subscriptions for harvest alerts and telegram. Module: M15 Harvest alerts and Telegram. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| user_id | UUID | FK→users; IDX | N | - | Reference to users in this network. |
| channel | TEXT | - | N | - | Channel. |
| destination_ref | TEXT | IDX | N | - | Destination ref. |
| locale | TEXT | - | N | - | Locale. |
| consent_at | TIMESTAMPTZ | IDX | N | - | Consent at. UTC instant. |
| disabled_at | TIMESTAMPTZ | IDX | Y | - | Disabled at. UTC instant. |


#### 10.2.58 notifications

Notifications for harvest alerts and telegram. Module: M15 Harvest alerts and Telegram. Kind: master.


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


#### 10.2.59 deliveries

Deliveries for harvest alerts and telegram. Module: M15 Harvest alerts and Telegram. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| notification_id | UUID | FK→notifications; IDX | N | - | Reference to notifications in this network. |
| channel | TEXT | - | N | - | Channel. |
| attempts | INTEGER | - | N | - | Attempts. |
| next_at | TIMESTAMPTZ | IDX | Y | - | Next at. UTC instant. |
| provider_ref | TEXT | IDX | Y | - | Provider ref. |
| outcome | TEXT | - | N | - | Outcome. |


#### 10.2.60 chat_links

Chat links for harvest alerts and telegram. Module: M15 Harvest alerts and Telegram. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| order_id | UUID | FK→orders; IDX | N | - | Reference to orders in this network. |
| user_id | UUID | FK→users; IDX | N | - | Reference to users in this network. |
| purpose | TEXT | - | N | - | Purpose. |
| token_hash | TEXT | - | N | - | Token hash. |
| expires_at | TIMESTAMPTZ | IDX | N | - | Expires at. UTC instant. |


#### 10.2.61 reports

Reports for analytics and governance. Module: M16 Analytics and governance. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| owner_id | UUID | FK→users; IDX | N | - | Reference to users in this network. |
| report_code | TEXT | IDX | N | - | Report code. |
| filters | JSONB | - | N | - | Filters. |
| cutoff | TIMESTAMPTZ | - | N | - | Cutoff. UTC instant. |
| output_ref | TEXT | IDX | Y | - | Output ref. |


#### 10.2.62 audits

Audits for analytics and governance. Module: M16 Analytics and governance. Kind: ledger.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "ledger": UUID id, tenant_id, created_at, created_by, organization scope as applicable; immutable event. |
| actor_id | UUID | FK→users; IDX | N | - | Reference to users in this network. |
| action | TEXT | - | N | - | Action. |
| object_ref | TEXT | IDX | N | - | Object ref. |
| outcome | TEXT | - | N | - | Outcome. |
| at_time | TIMESTAMPTZ | - | N | - | At time. UTC instant. |
| correlation_ref | TEXT | IDX | N | - | Correlation ref. |
| reason | TEXT | - | Y | - | Reason. |


#### 10.2.63 events

Events for analytics and governance. Module: M16 Analytics and governance. Kind: ledger.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "ledger": UUID id, tenant_id, created_at, created_by, organization scope as applicable; immutable event. |
| source | TEXT | - | N | - | Source. |
| event_ref | TEXT | IDX | N | - | Event ref. |
| digest | TEXT | - | N | - | Digest. |
| received_at | TIMESTAMPTZ | IDX | N | - | Received at. UTC instant. |
| result | TEXT | - | N | - | Result. |
| transaction_ref | TEXT | IDX | Y | - | Transaction ref. |


#### 10.2.64 exports

Exports for analytics and governance. Module: M16 Analytics and governance. Kind: master.


| Column Name | Data Type | Key / Index | Nullable | Default | Description and Constraints |
|---|---|---|---|---|---|
| (standard columns) | per Section 10.1 | PK / FK / RLS | N | — | Kind "master": UUID id, tenant_id, created_at, created_by, organization scope as applicable; updated_at, updated_by, row_version. |
| report_id | UUID | FK→reports; IDX | N | - | Reference to reports in this network. |
| format | TEXT | - | N | - | Format. |
| checksum | TEXT | - | N | - | Checksum. |
| artifact_ref | TEXT | IDX | N | - | Artifact ref. |
| expires_at | TIMESTAMPTZ | IDX | N | - | Expires at. UTC instant. |


### 10.3 Integrity rules and indexes

Create unique keys on pool source and season, forecast revision per source, acceptance per signer and revision, payment partner and transaction reference, and caller plus operation key. Index listings by visibility, crop, province and window start. Index holds by state and expiry, lots by season and parent, and outstanding remittances by seller and due date.


### 10.3.1 Reconciliation

A nightly job shall reconstruct active claims from holds and commitments, compare the result to each pool and freeze mismatches. Reconstruct lot balance from signed movements. Compare verified receipts less refunds with applied and unapplied amounts by currency. Store each exception with its source IDs for independent review.


### 10.4 Transaction boundaries

Lock pool rows in ascending ID order, expire eligible holds and recheck the current revision inside one transaction. Write claim, audit and outgoing event together. Convert a hold by moving its quantity between categories in that transaction. Reject concurrent stale writes. Retry deadlocks up to three times with the original key. Never hold a database lock while calling external services.


# 11. Entity Relationship Diagram (ERD)

The ERDs are generated from the foreign keys of the data dictionary, so cardinalities always match Section 10.2: ||--o{ mandatory parent with zero or more children; |o--o{ optional parent; ||--|{ header with one or more lines. Standard ownership references (tenant, organization, created_by) are omitted from the drawings for legibility. The first diagram is a conceptual overview of core entities; the following diagrams cover each functional area.


### 11.1 Conceptual Overview

Conceptual ERD of core entities


### 11.2 Marketplace access

ERD — Marketplace access


### 11.3 Farms and cooperative mandates

ERD — Farms and cooperative mandates


### 11.4 Crop seasons and field updates

ERD — Crop seasons and field updates


### 11.5 Harvest forecasting and capacity

ERD — Harvest forecasting and capacity


### 11.6 Produce listings and discovery

ERD — Produce listings and discovery


### 11.7 Buyer demand and market prices

ERD — Buyer demand and market prices


### 11.8 Offers and competitive bidding

ERD — Offers and competitive bidding


### 11.9 Advance reservations and orders

ERD — Advance reservations and orders


### 11.10 Farm purchase agreements

ERD — Farm purchase agreements


### 11.11 Harvest lots and traceability

ERD — Harvest lots and traceability


### 11.12 Grading and quantity acceptance

ERD — Grading and quantity acceptance


### 11.13 Collection and delivery

ERD — Collection and delivery


### 11.14 Deposits and final settlement

ERD — Deposits and final settlement


### 11.15 Reputation and case management

ERD — Reputation and case management


### 11.16 Harvest alerts and Telegram

ERD — Harvest alerts and Telegram


### 11.17 Analytics and governance

ERD — Analytics and governance

Tables in this area without foreign-key relationships to other tables of the area (they relate only through standard ownership columns such as tenant_id or created_by): events.


# 12. System Architecture

Three-tier architecture with modular monolith backend


### 12.1 Presentation

Use Next.js, TypeScript, Tailwind CSS and shadcn/ui for responsive screens. Keep tokens out of shareable links. Render public listing previews server-side and fetch authorized details only after identity verification.


### 12.2 Application services

Use a modular FastAPI application with Pydantic request contracts and SQLAlchemy 2 units of work. Shared policies shall enforce identity, permissions and operation keys before each command. The trading service owns claim changes and finance owns receipt application.


### 12.3 Persistence and messaging

Use PostgreSQL row-level security with transaction-local user context. Use Redis for throttling and short-lived cached reads. Use private S3-compatible storage for evidence. Workers shall process a transactional outbox with unique consumer receipts. A cache loss shall leave balances and reservations unchanged.


### 12.4 Interrupted operation

Cache timestamped public catalog data. Allow offline draft field observations with local UUIDs. On reconnect compare the server version, present conflicts and submit each confirmed draft once. Require live acknowledgement for offers, reservations, payment, weighing corrections and custody changes. Show pending status after a timeout and look up the operation before retrying.


### 12.5 Hosting

Propose managed cloud hosting for a shared marketplace. A dedicated installation may run on premises with the same security controls and a reachable callback gateway. Separate staging credentials and storage. A standalone installation has no automatic access to the public marketplace.

Docker deployment architecture

Authentication flow. The sequence below shows login, MFA and token use; see the identity and access requirements in Section 7 and Section 19.

Authentication and token sequence

A marketplace trade has a seller, buyer and shared trade reference. Lock the originating supply pool before reserving, converting, amending or releasing quantity. Persist the revision, deadline, actor and event key with each transition.

Posting


# 13. System Workflows

This section specifies 18 end-to-end business workflows. Each workflow lists actors, preconditions, trigger, main and alternative flows, exceptions, document statuses, approval gates, database changes, accounting impact, related functional requirements, audit requirements and acceptance criteria. Diagrams are provided for the critical workflows; document state machines are in Appendix H.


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


# 14. User Interface Requirements

The localized application uses Next.js, TypeScript, Tailwind CSS and shadcn/ui. Every screen in this section maps to authorized backend endpoints (Section 14.4); controls for actions the user is not permitted to perform are hidden, and the backend enforces the same permissions.


### 14.1 Navigation and scanning

Show My crops and Upcoming harvests first for growers. Buyers start at Find produce with saved searches and Requests. Display estimated, reserved, ready and accepted quantities separately with units. Place acknowledgements and binding acceptance on separate screens with distinct Khmer labels. A QR scan opens a permission-checked preview before any action.

- Marketplace access > Users: Marketplace access > Users (UI-IAM-01)

- Marketplace access > Organizations: Marketplace access > Organizations (UI-IAM-02)

- Marketplace access > Memberships: Marketplace access > Memberships (UI-IAM-03)

- Marketplace access > Verifications: Marketplace access > Verifications (UI-IAM-04)

- Farms and cooperative mandates > Farms: Farms and cooperative mandates > Farms (UI-FAR-01)

- Farms and cooperative mandates > Plots: Farms and cooperative mandates > Plots (UI-FAR-02)

- Farms and cooperative mandates > Locations: Farms and cooperative mandates > Locations (UI-FAR-03)

- Farms and cooperative mandates > Mandates: Farms and cooperative mandates > Mandates (UI-FAR-04)

- Crop seasons and field updates > Crops: Crop seasons and field updates > Crops (UI-CRP-01)

- Crop seasons and field updates > Seasons: Crop seasons and field updates > Seasons (UI-CRP-02)

- Crop seasons and field updates > Observations: Crop seasons and field updates > Observations (UI-CRP-03)

- Crop seasons and field updates > Milestones: Crop seasons and field updates > Milestones (UI-CRP-04)

- Harvest forecasting and capacity > Forecasts: Harvest forecasting and capacity > Forecasts (UI-HVT-01)

- Harvest forecasting and capacity > Supply pools: Harvest forecasting and capacity > Supply pools (UI-HVT-02)

- Harvest forecasting and capacity > Shortfalls: Harvest forecasting and capacity > Shortfalls (UI-HVT-03)

- Harvest forecasting and capacity > Readiness: Harvest forecasting and capacity > Readiness (UI-HVT-04)

- Produce listings and discovery > Listings: Produce listings and discovery > Listings (UI-MKT-01)

- Produce listings and discovery > Listing media: Produce listings and discovery > Listing media (UI-MKT-02)

- Produce listings and discovery > Searches: Produce listings and discovery > Searches (UI-MKT-03)

- Produce listings and discovery > Watchlists: Produce listings and discovery > Watchlists (UI-MKT-04)

- Buyer demand and market prices > Requests: Buyer demand and market prices > Requests (UI-SRC-01)

- Buyer demand and market prices > Matches: Buyer demand and market prices > Matches (UI-SRC-02)

- Buyer demand and market prices > Price samples: Buyer demand and market prices > Price samples (UI-SRC-03)

- Buyer demand and market prices > Price bulletins: Buyer demand and market prices > Price bulletins (UI-SRC-04)

- Offers and competitive bidding > Offers: Offers and competitive bidding > Offers (UI-NEG-01)

- Offers and competitive bidding > Counters: Offers and competitive bidding > Counters (UI-NEG-02)

- Offers and competitive bidding > Auctions: Offers and competitive bidding > Auctions (UI-NEG-03)

- Offers and competitive bidding > Bids: Offers and competitive bidding > Bids (UI-NEG-04)

- Advance reservations and orders > Reservations: Advance reservations and orders > Reservations (UI-RES-01)

- Advance reservations and orders > Orders: Advance reservations and orders > Orders (UI-RES-02)

- Advance reservations and orders > Order lines: Advance reservations and orders > Order lines (UI-RES-03)

- Advance reservations and orders > Allocations: Advance reservations and orders > Allocations (UI-RES-04)

- Farm purchase agreements > Agreements: Farm purchase agreements > Agreements (UI-AGR-01)

- Farm purchase agreements > Acceptances: Farm purchase agreements > Acceptances (UI-AGR-02)

- Farm purchase agreements > Amendments: Farm purchase agreements > Amendments (UI-AGR-03)

- Farm purchase agreements > Schedules: Farm purchase agreements > Schedules (UI-AGR-04)

- Harvest lots and traceability > Lots: Harvest lots and traceability > Lots (UI-LOT-01)

- Harvest lots and traceability > Weighings: Harvest lots and traceability > Weighings (UI-LOT-02)

- Harvest lots and traceability > Movements: Harvest lots and traceability > Movements (UI-LOT-03)

- Harvest lots and traceability > Lot links: Harvest lots and traceability > Lot links (UI-LOT-04)

- Grading and quantity acceptance > Inspections: Grading and quantity acceptance > Inspections (UI-QLT-01)

- Grading and quantity acceptance > Findings: Grading and quantity acceptance > Findings (UI-QLT-02)

- Grading and quantity acceptance > Decisions: Grading and quantity acceptance > Decisions (UI-QLT-03)

- Grading and quantity acceptance > Disputes: Grading and quantity acceptance > Disputes (UI-QLT-04)

- Collection and delivery > Shipments: Collection and delivery > Shipments (UI-LOG-01)

- Collection and delivery > Cargo: Collection and delivery > Cargo (UI-LOG-02)

- Collection and delivery > Handoffs: Collection and delivery > Handoffs (UI-LOG-03)

- Collection and delivery > Proofs: Collection and delivery > Proofs (UI-LOG-04)

- Deposits and final settlement > Intents: Deposits and final settlement > Intents (UI-PAY-01)

- Deposits and final settlement > Payments: Deposits and final settlement > Payments (UI-PAY-02)

- Deposits and final settlement > Invoices: Deposits and final settlement > Invoices (UI-PAY-03)

- Deposits and final settlement > Refunds: Deposits and final settlement > Refunds (UI-PAY-04)

- Reputation and case management > Reviews: Reputation and case management > Reviews (UI-RAT-01)

- Reputation and case management > Scores: Reputation and case management > Scores (UI-RAT-02)

- Reputation and case management > Complaints: Reputation and case management > Complaints (UI-RAT-03)

- Reputation and case management > Appeals: Reputation and case management > Appeals (UI-RAT-04)

- Harvest alerts and Telegram > Subscriptions: Harvest alerts and Telegram > Subscriptions (UI-ALT-01)

- Harvest alerts and Telegram > Notifications: Harvest alerts and Telegram > Notifications (UI-ALT-02)

- Harvest alerts and Telegram > Deliveries: Harvest alerts and Telegram > Deliveries (UI-ALT-03)

- Harvest alerts and Telegram > Chat links: Harvest alerts and Telegram > Chat links (UI-ALT-04)

- Analytics and governance > Reports: Analytics and governance > Reports (UI-GOV-01)

- Analytics and governance > Audits: Analytics and governance > Audits (UI-GOV-02)

- Analytics and governance > Events: Analytics and governance > Events (UI-GOV-03)

- Analytics and governance > Exports: Analytics and governance > Exports (UI-GOV-04)

- Harvest forecasting and capacity > Harvest calendar: Harvest forecasting and capacity > Harvest calendar (UI-HVT-05)

- Produce listings and discovery > Buyer discovery: Produce listings and discovery > Buyer discovery (UI-MKT-05)

- Advance reservations and orders > Commitment review: Advance reservations and orders > Commitment review (UI-RES-05)

- Farm purchase agreements > Agreement history: Farm purchase agreements > Agreement history (UI-AGR-05)

- Harvest lots and traceability > Trace a consignment: Harvest lots and traceability > Trace a consignment (UI-LOT-05)

- Deposits and final settlement > Trade reconciliation: Deposits and final settlement > Trade reconciliation (UI-PAY-05)

Application navigation map (top-level sidebar groups)

Representative wireframes. The wireframes below are low-fidelity layouts for key screens; final visual design follows the component library and ICT BMC branding.

Wireframe — Register a farm (UI-FAR-01)

Wireframe — Mango growing season (UI-CRP-02)

Wireframe — Harvest forecast (UI-HVT-01)

Wireframe — Mango offer L17 (UI-MKT-01)

Wireframe — Harvest watch (UI-MKT-04)

Wireframe — Market comparison (UI-SRC-04)

Wireframe — Negotiate quantity (UI-NEG-01)

Wireframe — Reserve advance supply (UI-RES-01)

Wireframe — Purchase agreement H17 (UI-AGR-01)

Wireframe — Review a shortfall (UI-HVT-03)

Wireframe — Receive harvest lot (UI-LOT-02)

Wireframe — Grade and accept (UI-QLT-03)

Wireframe — Confirm delivery (UI-LOG-01)

Wireframe — Final account (UI-PAY-03)

Wireframe — Harvest inbox (UI-ALT-02)


### 14.2 Module-by-Module UI Specifications


#### 14.2.1 M01 Marketplace access


| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-IAM-01 | Marketplace access > Users | /iam/users | Verify a phone or linked Telegram identity before permitting trade. | List and record detail. Show phone hash, telegram ref, locale, active, verified at, otp verifier. | Filter, Inspect, register, disable | iam.users: API-IAM-001–005 |
| UI-IAM-02 | Marketplace access > Organizations | /iam/organizations | Distinguish household farmers, cooperatives, individuals and business buyers. | List and record detail. Show kind, name km, name en, region, active, base currency. | Filter, Inspect, activate, suspend | iam.organizations: API-IAM-006–012 |
| UI-IAM-03 | Marketplace access > Memberships | /iam/memberships | Scope staff duties to the organization currently selected. | List and record detail. Show user id, organization id, role code, starts at, ends at. | Filter, Inspect, assign, revoke | iam.memberships: API-IAM-013–019 |
| UI-IAM-04 | Marketplace access > Verifications | /iam/verifications | Keep identity evidence private throughout review. | List and record detail. Show organization id, evidence ref, review by, reason, expires on. | Filter, Inspect, submit, decide | iam.verifications: API-IAM-020–026 |


#### 14.2.2 M02 Farms and cooperative mandates


| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-FAR-01 | Farms and cooperative mandates > Farms | /far/farms | Register each producing farm under a verified seller. | List and record detail. Show organization id, display name, province, district, commune, public area. | Filter, Inspect, register, publish | far.farms: API-FAR-001–005 |
| UI-FAR-02 | Farms and cooperative mandates > Plots | /far/plots | Maintain plot areas and unique local block codes. | List and record detail. Show farm id, plot code, area ha, land ref, active. | Filter, Inspect, register, retire | far.plots: API-FAR-006–010 |
| UI-FAR-03 | Farms and cooperative mandates > Locations | /far/locations | Validate farmer-supplied pickup coordinates and landmark. | List and record detail. Show farm id, latitude, longitude, instructions, permitted from, consent ref. | Filter, Inspect, verify, share | far.locations: API-FAR-011–017 |
| UI-FAR-04 | Farms and cooperative mandates > Mandates | /far/mandates | Constrain cooperative selling to signed scope and quantities. | List and record detail. Show farm id, agent id, crop scope, starts on, ends on, limits. | Filter, Inspect, approve, revoke | far.mandates: API-FAR-018–024 |


#### 14.2.3 M03 Crop seasons and field updates


| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-CRP-01 | Crop seasons and field updates > Crops | /crp/crops | Maintain bilingual product and variety definitions with base units. | List and record detail. Show name km, name en, variety, base unit, grade scheme. | Filter, Inspect, publish, retire | crp.crops: API-CRP-001–007 |
| UI-CRP-02 | Crop seasons and field updates > Seasons | /crp/seasons | Link each growing season to one source plot and variety. | List and record detail. Show plot id, crop id, planted on, area ha, owner id. | Filter, Inspect, open, close | crp.seasons: API-CRP-008–012 |
| UI-CRP-03 | Crop seasons and field updates > Observations | /crp/observations | Record dated field progress with optional photo evidence. | List and record detail. Show season id, stage, observed on, note, photo ref, actor id. | Filter, Inspect, record, correct | crp.observations: API-CRP-013–016 |
| UI-CRP-04 | Crop seasons and field updates > Milestones | /crp/milestones | Schedule grower reminders for forecast review and picking readiness. | List and record detail. Show season id, kind, target on, owner id, completed at. | Filter, Inspect, schedule, complete | crp.milestones: API-CRP-017–023 |


#### 14.2.4 M04 Harvest forecasting and capacity


| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-HVT-01 | Harvest forecasting and capacity > Forecasts | /hvt/forecasts | Publish a farmer-confirmed expected quantity and harvest window. | List and record detail. Show season id, revision, start on, end on, estimate, reserve rate. | Filter, Inspect, publish, revise | hvt.forecasts: API-HVT-001–007 |
| UI-HVT-02 | Harvest forecasting and capacity > Supply pools | /hvt/supply-pools | Calculate shared availability across direct and cooperative listings. | List and record detail. Show season id, forecast id, phase, cap, held, committed. | Filter, Inspect, calculate, freeze | hvt.supply_pools: API-HVT-008–014 |
| UI-HVT-03 | Harvest forecasting and capacity > Shortfalls | /hvt/shortfalls | Flag affected agreements without reducing promised quantities unilaterally. | List and record detail. Show pool id, agreement id, deficit, proposal, decision, due at. | Filter, Inspect, open, resolve | hvt.shortfalls: API-HVT-015–019 |
| UI-HVT-04 | Harvest forecasting and capacity > Readiness | /hvt/readiness | Require a farmer action before announcing harvest readiness. | List and record detail. Show forecast id, evidence ref, available on, confirmed by, confirmed at. | Filter, Inspect, confirm, withdraw | hvt.readiness: API-HVT-020–026 |
| UI-HVT-05 | Harvest forecasting and capacity > Harvest calendar | /hvt/workspace | Harvest calendar across linked records. | Branch, authorized staff, record reference, crop and trade context, current state and authorized actions. | Review source, confirm action and reconcile result | hvt.forecasts: API-HVT-001–007; hvt.readiness: API-HVT-020–026; hvt.supply_pools: API-HVT-008–014 |


#### 14.2.5 M05 Produce listings and discovery


| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-MKT-01 | Produce listings and discovery > Listings | /mkt/listings | Publish quantity, minimum, grade, asking price and harvest window. | List and record detail. Show pool id, seller id, mandate id, headline, mode, minimum. | Filter, Inspect, publish, pause | mkt.listings: API-MKT-001–007 |
| UI-MKT-02 | Produce listings and discovery > Listing media | /mkt/listing-media | Label each approved image with its observation date. | List and record detail. Show listing id, object ref, checksum, caption, taken on, visibility. | Filter, Inspect, upload, remove | mkt.listing_media: API-MKT-008–012 |
| UI-MKT-03 | Produce listings and discovery > Searches | /mkt/searches | Filter by crop, province, quantity, harvest dates, price, grade and fulfillment mode. | List and record detail. Show buyer id, filters, sort order, result count, searched at. | Filter, Inspect, run, refine | mkt.searches: API-MKT-013–017 |
| UI-MKT-04 | Produce listings and discovery > Watchlists | /mkt/watchlists | Save buyer criteria for harvest and price alerts. | List and record detail. Show user id, crop id, area, earliest, latest, min qty. | Filter, Inspect, subscribe, unsubscribe | mkt.watchlists: API-MKT-018–024 |
| UI-MKT-05 | Produce listings and discovery > Buyer discovery | /mkt/workspace | Buyer discovery across linked records. | Branch, authorized staff, record reference, crop and trade context, current state and authorized actions. | Review source, confirm action and reconcile result | mkt.listings: API-MKT-001–007; mkt.searches: API-MKT-013–017; mkt.watchlists: API-MKT-018–024; src.price_bulletins: API-SRC-020–024 |


#### 14.2.6 M06 Buyer demand and market prices


| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-SRC-01 | Buyer demand and market prices > Requests | /src/requests | Allow a buyer to publish demand by quantity, grade and required date. | List and record detail. Show buyer id, crop id, grade, quantity, required on, location. | Filter, Inspect, publish, close | src.requests: API-SRC-001–007 |
| UI-SRC-02 | Buyer demand and market prices > Matches | /src/matches | Explain each listing match by product, coverage and timing. | List and record detail. Show request id, listing id, reasons, score, matched at. | Filter, Inspect, generate, dismiss | src.matches: API-SRC-008–012 |
| UI-SRC-03 | Buyer demand and market prices > Price samples | /src/price-samples | Record dated market observations with source and comparable unit. | List and record detail. Show crop id, area, market, grade, unit, currency. | Filter, Inspect, submit, approve | src.price_samples: API-SRC-013–019 |
| UI-SRC-04 | Buyer demand and market prices > Price bulletins | /src/price-bulletins | Calculate the median only over approved comparable observations. | List and record detail. Show crop id, area, grade, currency, unit, period on. | Filter, Inspect, generate, publish | src.price_bulletins: API-SRC-020–024 |


#### 14.2.7 M07 Offers and competitive bidding


| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-NEG-01 | Offers and competitive bidding > Offers | /neg/offers | Validate proposed price, minimum quantity and expiry. | List and record detail. Show listing id, buyer id, request id, quantity, price, currency. | Filter, Inspect, submit, accept, decline | neg.offers: API-NEG-001–008 |
| UI-NEG-02 | Offers and competitive bidding > Counters | /neg/counters | Preserve each counteroffer as a new immutable revision. | List and record detail. Show offer id, revision, proposer id, quantity, price, due on. | Filter, Inspect, submit, accept | neg.counters: API-NEG-009–015 |
| UI-NEG-03 | Offers and competitive bidding > Auctions | /neg/auctions | Declare a fixed auction closing instant and ranking policy before opening. | List and record detail. Show listing id, opens at, closes at, minimum rate, increment, tie rule. | Filter, Inspect, open, close | neg.auctions: API-NEG-016–020 |
| UI-NEG-04 | Offers and competitive bidding > Bids | /neg/bids | Keep competing bidder identities and private offers confidential. | List and record detail. Show auction id, buyer id, amount, quantity, submitted at, sequence. | Filter, Inspect, submit, award | neg.bids: API-NEG-021–027 |


#### 14.2.8 M08 Advance reservations and orders


| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-RES-01 | Advance reservations and orders > Reservations | /res/reservations | Reserve inventory atomically under the shared crop pool. | List and record detail. Show listing id, pool id, buyer id, quantity, expires at, operation key. | Filter, Inspect, reserve, release, confirm | res.reservations: API-RES-001–008 |
| UI-RES-02 | Advance reservations and orders > Orders | /res/orders | Create one order from an active hold and frozen terms. | List and record detail. Show reservation id, buyer id, seller id, kind, total, currency. | Filter, Inspect, place, cancel, complete | res.orders: API-RES-009–016 |
| UI-RES-03 | Advance reservations and orders > Order lines | /res/order-lines | Price lines using accepted base units and currency. | List and record detail. Show order id, listing id, qty, unit, unit price, grade. | Filter, Inspect, calculate, adjust | res.order_lines: API-RES-017–023 |
| UI-RES-04 | Advance reservations and orders > Allocations | /res/allocations | Match forward commitments to measured lots before selling surplus. | List and record detail. Show reservation id, lot id, quantity, committed at, released at, operation key. | Filter, Inspect, assign, release | res.allocations: API-RES-024–030 |
| UI-RES-05 | Advance reservations and orders > Commitment review | /res/workspace | Commitment review across linked records. | Branch, authorized staff, record reference, crop and trade context, current state and authorized actions. | Review source, confirm action and reconcile result | res.reservations: API-RES-001–008; res.orders: API-RES-009–016; res.allocations: API-RES-024–030 |


#### 14.2.9 M09 Farm purchase agreements


| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-AGR-01 | Farm purchase agreements > Agreements | /agr/agreements | Freeze variety, grade, unit, tolerance, price, location and remedy terms for review. | List and record detail. Show order id, revision, terms, digest, deposit rate, currency. | Filter, Inspect, submit, activate, cancel | agr.agreements: API-AGR-001–008 |
| UI-AGR-02 | Farm purchase agreements > Acceptances | /agr/acceptances | Preserve actor, party, revision, language and time of acceptance. | List and record detail. Show agreement id, actor id, party id, digest, method, accepted at. | Filter, Inspect, record, withdraw | agr.acceptances: API-AGR-009–012 |
| UI-AGR-03 | Farm purchase agreements > Amendments | /agr/amendments | Identify changed fields and effects on delivery and money. | List and record detail. Show agreement id, prior hash, new terms, reason, proposed at, decision at. | Filter, Inspect, submit, approve, decline | agr.amendments: API-AGR-013–020 |
| UI-AGR-04 | Farm purchase agreements > Schedules | /agr/schedules | Allow a signed agreement to be fulfilled in installments. | List and record detail. Show agreement id, window start, window end, qty, destination, grade. | Filter, Inspect, schedule, revise | agr.schedules: API-AGR-021–027 |
| UI-AGR-05 | Farm purchase agreements > Agreement history | /agr/workspace | Agreement history across linked records. | Branch, authorized staff, record reference, crop and trade context, current state and authorized actions. | Review source, confirm action and reconcile result | agr.agreements: API-AGR-001–008; agr.acceptances: API-AGR-009–012; agr.amendments: API-AGR-013–020 |


#### 14.2.10 M10 Harvest lots and traceability


| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-LOT-01 | Harvest lots and traceability > Lots | /lot/lots | Assign unique lot codes to actual picked produce. | List and record detail. Show season id, harvest on, grade, lot code, measured, usable. | Filter, Inspect, register, release | lot.lots: API-LOT-001–005 |
| UI-LOT-02 | Harvest lots and traceability > Weighings | /lot/weighings | Subtract tare in a common base unit and reject nonpositive net. | List and record detail. Show lot id, gross, tare, net, unit, device ref. | Filter, Inspect, record, correct | lot.weighings: API-LOT-006–009 |
| UI-LOT-03 | Harvest lots and traceability > Movements | /lot/movements | Maintain an immutable physical quantity ledger per lot. | List and record detail. Show lot id, delta, reason, location, event key, at time. | Filter, Inspect, record, reverse | lot.movements: API-LOT-010–013 |
| UI-LOT-04 | Harvest lots and traceability > Lot links | /lot/lot-links | Conserve mass when splitting a lot into tagged consignments. | List and record detail. Show parent id, child id, quantity, event ref. | Filter, Inspect, split, trace | lot.lot_links: API-LOT-014–020 |
| UI-LOT-05 | Harvest lots and traceability > Trace a consignment | /lot/workspace | Trace a consignment across linked records. | Branch, authorized staff, record reference, crop and trade context, current state and authorized actions. | Review source, confirm action and reconcile result | lot.lots: API-LOT-001–005; lot.lot_links: API-LOT-014–020; lot.movements: API-LOT-010–013 |


#### 14.2.11 M11 Grading and quantity acceptance


| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-QLT-01 | Grading and quantity acceptance > Inspections | /qlt/inspections | Use the contract grade scheme and named inspector on each inspection. | List and record detail. Show lot id, order id, inspector id, scheme rev, inspected at, evidence ref. | Filter, Inspect, open, submit | qlt.inspections: API-QLT-001–005 |
| UI-QLT-02 | Grading and quantity acceptance > Findings | /qlt/findings | Record measured or observed findings per agreed criterion. | List and record detail. Show inspection id, criterion, observed, unit, photo ref, outcome. | Filter, Inspect, record, correct | qlt.findings: API-QLT-006–010 |
| UI-QLT-03 | Grading and quantity acceptance > Decisions | /qlt/decisions | Require accepted, rejected and pending quantities to reconcile to presented net. | List and record detail. Show inspection id, accepted, rejected, pending, reason, decided at. | Filter, Inspect, submit, finalize | qlt.decisions: API-QLT-011–017 |
| UI-QLT-04 | Grading and quantity acceptance > Disputes | /qlt/disputes | Track objections and isolate disputed goods and money. | List and record detail. Show decision id, opened by, evidence, owner id, remedy, hold amount. | Filter, Inspect, open, resolve | qlt.disputes: API-QLT-018–022 |


#### 14.2.12 M12 Collection and delivery


| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-LOG-01 | Collection and delivery > Shipments | /log/shipments | Support buyer pickup, farmer delivery and third-party transport. | List and record detail. Show order id, schedule id, mode, origin ref, destination ref, carrier id. | Filter, Inspect, plan, dispatch | log.shipments: API-LOG-001–007 |
| UI-LOG-02 | Collection and delivery > Cargo | /log/cargo | Validate scanned lot and quantity against the shipment manifest. | List and record detail. Show shipment id, lot id, quantity, package count, seal ref. | Filter, Inspect, scan, remove | log.cargo: API-LOG-008–012 |
| UI-LOG-03 | Collection and delivery > Handoffs | /log/handoffs | Record named custody changes at pickup and arrival. | List and record detail. Show shipment id, actor id, previous holder, next holder, at time, event key. | Filter, Inspect, record, confirm | log.handoffs: API-LOG-013–016 |
| UI-LOG-04 | Collection and delivery > Proofs | /log/proofs | Capture delivery proof or a documented failed attempt. | List and record detail. Show shipment id, recipient ref, proof ref, result, captured at, reason. | Filter, Inspect, record, verify | log.proofs: API-LOG-017–020 |


#### 14.2.13 M13 Deposits and final settlement


| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-PAY-01 | Deposits and final settlement > Intents | /pay/intents | Generate a dynamic KHQR request for the exact approved deposit or balance. | List and record detail. Show order id, purpose, provider, receiver ref, amount, currency. | Filter, Inspect, generate, reconcile | pay.intents: API-PAY-001–005 |
| UI-PAY-02 | Deposits and final settlement > Payments | /pay/payments | Apply only verified transfers or authorized cash receipts. | List and record detail. Show intent id, order id, method, amount, currency, transfer ref. | Filter, Inspect, record, verify | pay.payments: API-PAY-006–009 |
| UI-PAY-03 | Deposits and final settlement > Invoices | /pay/invoices | Invoice accepted quantities plus agreed fees less available deposit. | List and record detail. Show order id, accepted qty, merchandise, freight, tax, deposit. | Filter, Inspect, issue, adjust | pay.invoices: API-PAY-010–016 |
| UI-PAY-04 | Deposits and final settlement > Refunds | /pay/refunds | Limit refunds to independently approved remaining balances. | List and record detail. Show payment id, reason, amount, approved by, payout ref, requested by. | Filter, Inspect, approve, reconcile | pay.refunds: API-PAY-017–023 |
| UI-PAY-05 | Deposits and final settlement > Trade reconciliation | /pay/workspace | Trade reconciliation across linked records. | Branch, authorized staff, record reference, crop and trade context, current state and authorized actions. | Review source, confirm action and reconcile result | pay.intents: API-PAY-001–005; pay.payments: API-PAY-006–009; pay.invoices: API-PAY-010–016; pay.refunds: API-PAY-017–023 |


#### 14.2.14 M14 Reputation and case management


| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-RAT-01 | Reputation and case management > Reviews | /rat/reviews | Allow reciprocal reviews only after a completed trade. | List and record detail. Show order id, author id, target id, stars, text, submitted at. | Filter, Inspect, submit, moderate | rat.reviews: API-RAT-001–007 |
| UI-RAT-02 | Reputation and case management > Scores | /rat/scores | Compute ratings only from eligible reviews. | List and record detail. Show organization id, eligible count, sum points, average, cutoff. | Filter, Inspect, calculate, refresh | rat.scores: API-RAT-008–014 |
| UI-RAT-03 | Reputation and case management > Complaints | /rat/complaints | Accept reports of false availability, identity abuse or misleading prices. | List and record detail. Show reporter id, target ref, category, evidence ref, owner id. | Filter, Inspect, open, close | rat.complaints: API-RAT-015–019 |
| UI-RAT-04 | Reputation and case management > Appeals | /rat/appeals | Accept an appeal against a marketplace restriction. | List and record detail. Show complaint id, requester id, reason, reviewer id, outcome. | Filter, Inspect, submit, decide | rat.appeals: API-RAT-020–026 |


#### 14.2.15 M15 Harvest alerts and Telegram


| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-ALT-01 | Harvest alerts and Telegram > Subscriptions | /alt/subscriptions | Link an authorized Telegram chat or in-app inbox by explicit consent. | List and record detail. Show user id, channel, destination ref, locale, consent at, disabled at. | Filter, Inspect, subscribe, revoke | alt.subscriptions: API-ALT-001–007 |
| UI-ALT-02 | Harvest alerts and Telegram > Notifications | /alt/notifications | Notify eligible buyers of a harvest window, date change or farmer readiness. | List and record detail. Show user id, subscription id, event type, source ref, revision, payload ref. | Filter, Inspect, generate, acknowledge | alt.notifications: API-ALT-008–012 |
| UI-ALT-03 | Harvest alerts and Telegram > Deliveries | /alt/deliveries | Use durable retries for transient notification failures. | List and record detail. Show notification id, channel, attempts, next at, provider ref, outcome. | Filter, Inspect, dispatch, retry | alt.deliveries: API-ALT-013–019 |
| UI-ALT-04 | Harvest alerts and Telegram > Chat links | /alt/chat-links | Issue short-lived action links scoped to a trade participant. | List and record detail. Show order id, user id, purpose, token hash, expires at. | Filter, Inspect, issue, revoke | alt.chat_links: API-ALT-020–026 |


#### 14.2.16 M16 Analytics and governance


| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-GOV-01 | Analytics and governance > Reports | /gov/reports | Distinguish forecast, committed, measured, accepted and paid quantities in reports. | List and record detail. Show owner id, report code, filters, cutoff, output ref. | Filter, Inspect, run, export | gov.reports: API-GOV-001–005 |
| UI-GOV-02 | Analytics and governance > Audits | /gov/audits | Record each restricted approval and override without storing raw credentials. | List and record detail. Show actor id, action, object ref, outcome, at time, correlation ref. | Filter, Inspect, record, export | gov.audits: API-GOV-006–009 |
| UI-GOV-03 | Analytics and governance > Events | /gov/events | Authenticate and deduplicate partner events before changing trade state. | List and record detail. Show source, event ref, digest, received at, result, transaction ref. | Filter, Inspect, ingest, replay | gov.events: API-GOV-010–013 |
| UI-GOV-04 | Analytics and governance > Exports | /gov/exports | Produce private Khmer-compatible CSV and PDF exports with reproducible cutoffs. | List and record detail. Show report id, format, checksum, artifact ref, expires at. | Filter, Inspect, generate, revoke | gov.exports: API-GOV-014–018 |


#### 14.2.17 Authentication


| Screen ID | Sidebar Screen | URL Route | Page Purpose | Layout, Table Columns and Forms | Search, Filters and Actions | API Mapping |
|---|---|---|---|---|---|---|
| UI-AUT-01 | Login | /login | Authenticate staff and select an authorized branch. | Login, verification challenge, branch and terminal. | Sign in, verify, sign out | iam.auth: API-IAM-027–030 |


### 14.3 Screen Inventory and Application Sitemap

The application has 71 screens. Routes are prefixed by the locale (/en, /km). Detail routes follow /<list route>/[id] and creation routes /<list route>/new.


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

14.3 Screen Inventory and Application Sitemap


| Screen ID | Module | Sidebar path | Route |
|---|---|---|---|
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

14.3 Screen Inventory and Application Sitemap


| Screen ID | Module | Sidebar path | Route |
|---|---|---|---|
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

14.3 Screen Inventory and Application Sitemap


| Screen ID | Module | Sidebar path | Route |
|---|---|---|---|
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

14.3 Screen Inventory and Application Sitemap


| Screen ID | Module | Sidebar path | Route |
|---|---|---|---|
| UI-GOV-03 | M16 Analytics and governance | Analytics and governance > Events | /gov/events |
| UI-GOV-04 | M16 Analytics and governance | Analytics and governance > Exports | /gov/exports |
| UI-AUT-01 | M01 Marketplace access | Login | /login |
| UI-HVT-05 | M04 Harvest forecasting and capacity | Harvest forecasting and capacity > Harvest calendar | /hvt/workspace |
| UI-MKT-05 | M05 Produce listings and discovery | Produce listings and discovery > Buyer discovery | /mkt/workspace |
| UI-RES-05 | M08 Advance reservations and orders | Advance reservations and orders > Commitment review | /res/workspace |
| UI-AGR-05 | M09 Farm purchase agreements | Farm purchase agreements > Agreement history | /agr/workspace |
| UI-LOT-05 | M10 Harvest lots and traceability | Harvest lots and traceability > Trace a consignment | /lot/workspace |
| UI-PAY-05 | M13 Deposits and final settlement | Deposits and final settlement > Trade reconciliation | /pay/workspace |


### 14.4 UI and API Mapping

Every functional requirement that has a user interface is mapped to its screens; requirements without a screen are backend-only behaviours (listed in Appendix N). Each screen action invokes the endpoints listed for that screen in Section 14.2, and each endpoint carries the permission code shown in Section 15.


| Screen ID | Functional requirements implemented | Endpoints (count) |
|---|---|---|
| UI-IAM-01 | FR-001, FR-002 | 5 |
| UI-IAM-02 | FR-003, FR-004 | 7 |
| UI-IAM-03 | FR-005, FR-006 | 7 |
| UI-IAM-04 | FR-007, FR-008 | 7 |

14.4 UI and API Mapping


| Screen ID | Functional requirements implemented | Endpoints (count) |
|---|---|---|
| UI-FAR-01 | FR-009, FR-010 | 5 |
| UI-FAR-02 | FR-011, FR-012 | 5 |
| UI-FAR-03 | FR-013, FR-014 | 7 |
| UI-FAR-04 | FR-015, FR-016 | 7 |
| UI-CRP-01 | FR-017, FR-018 | 7 |
| UI-CRP-02 | FR-019, FR-020 | 5 |
| UI-CRP-03 | FR-021, FR-022 | 4 |
| UI-CRP-04 | FR-023, FR-024 | 7 |
| UI-HVT-01 | FR-025, FR-026, FR-034 | 7 |
| UI-HVT-02 | FR-027, FR-028, FR-033 | 7 |
| UI-HVT-03 | FR-029, FR-030 | 5 |
| UI-HVT-04 | FR-031, FR-032 | 7 |
| UI-MKT-01 | FR-035, FR-036, FR-043 | 7 |
| UI-MKT-02 | FR-037, FR-038 | 5 |
| UI-MKT-03 | FR-039, FR-040 | 5 |
| UI-MKT-04 | FR-041, FR-042 | 7 |
| UI-SRC-01 | FR-044, FR-045 | 7 |

14.4 UI and API Mapping


| Screen ID | Functional requirements implemented | Endpoints (count) |
|---|---|---|
| UI-SRC-02 | FR-046, FR-047 | 5 |
| UI-SRC-03 | FR-048, FR-049 | 7 |
| UI-SRC-04 | FR-050, FR-051 | 5 |
| UI-NEG-01 | FR-052, FR-053 | 8 |
| UI-NEG-02 | FR-054, FR-055 | 7 |
| UI-NEG-03 | FR-056, FR-057 | 5 |
| UI-NEG-04 | FR-058, FR-059, FR-060 | 7 |
| UI-RES-01 | FR-061, FR-062, FR-069 | 8 |
| UI-RES-02 | FR-063, FR-064 | 8 |
| UI-RES-03 | FR-065, FR-066 | 7 |
| UI-RES-04 | FR-067, FR-068 | 7 |
| UI-AGR-01 | FR-070, FR-071 | 8 |
| UI-AGR-02 | FR-072, FR-073 | 4 |
| UI-AGR-03 | FR-074, FR-075, FR-078 | 8 |
| UI-AGR-04 | FR-076, FR-077 | 7 |
| UI-LOT-01 | FR-079, FR-080 | 5 |
| UI-LOT-02 | FR-081, FR-082 | 4 |

14.4 UI and API Mapping


| Screen ID | Functional requirements implemented | Endpoints (count) |
|---|---|---|
| UI-LOT-03 | FR-083, FR-084 | 4 |
| UI-LOT-04 | FR-085, FR-086, FR-087 | 7 |
| UI-QLT-01 | FR-088, FR-089 | 5 |
| UI-QLT-02 | FR-090, FR-091 | 5 |
| UI-QLT-03 | FR-092, FR-093 | 7 |
| UI-QLT-04 | FR-094, FR-095 | 5 |
| UI-LOG-01 | FR-096, FR-097 | 7 |
| UI-LOG-02 | FR-098, FR-099 | 5 |
| UI-LOG-03 | FR-100, FR-101 | 4 |
| UI-LOG-04 | FR-102, FR-103 | 4 |
| UI-PAY-01 | FR-104, FR-105 | 5 |
| UI-PAY-02 | FR-106, FR-107 | 4 |
| UI-PAY-03 | FR-108, FR-109, FR-112 | 7 |
| UI-PAY-04 | FR-110, FR-111 | 7 |
| UI-RAT-01 | FR-113, FR-114 | 7 |
| UI-RAT-02 | FR-115, FR-116 | 7 |
| UI-RAT-03 | FR-117, FR-118 | 5 |

14.4 UI and API Mapping


| Screen ID | Functional requirements implemented | Endpoints (count) |
|---|---|---|
| UI-RAT-04 | FR-119, FR-120 | 7 |
| UI-ALT-01 | FR-121, FR-122 | 7 |
| UI-ALT-02 | FR-123, FR-124, FR-129 | 5 |
| UI-ALT-03 | FR-125, FR-126 | 7 |
| UI-ALT-04 | FR-127, FR-128 | 7 |
| UI-GOV-01 | FR-130, FR-131 | 5 |
| UI-GOV-02 | FR-132, FR-133 | 4 |
| UI-GOV-03 | FR-134, FR-135 | 4 |
| UI-GOV-04 | FR-136, FR-137 | 5 |
| UI-AUT-01 | — | 4 |
| UI-HVT-05 | FR-025, FR-026, FR-027, FR-028, FR-031, FR-032, FR-033, FR-034 | 21 |
| UI-MKT-05 | FR-035, FR-036, FR-039, FR-040, FR-041, FR-042, FR-043, FR-050, FR-051 | 24 |
| UI-RES-05 | FR-061, FR-062, FR-063, FR-064, FR-067, FR-068, FR-069 | 23 |
| UI-AGR-05 | FR-070, FR-071, FR-072, FR-073, FR-074, FR-075, FR-078 | 20 |
| UI-LOT-05 | FR-079, FR-080, FR-083, FR-084, FR-085, FR-086, FR-087 | 16 |
| UI-PAY-05 | FR-104, FR-105, FR-106, FR-107, FR-108, FR-109, FR-110, FR-111, FR-112 | 23 |


# 15. API Specifications


### 15.1 Contract conventions

Expose versioned HTTPS REST with JSON, UUIDs, ISO dates, RFC 3339 instants and decimal strings. Require a short-lived bearer token and validated organization context for private calls. Provider callbacks use independent authentication. Require Idempotency-Key on every mutation and If-Match for edits. Replay identical commands with their original result. Reject changed bodies under a reused key. Retain financial deduplication keys for the full record lifetime. List pages use opaque cursors, default 20 and maximum 100.


### 15.1.1 Scan contract

Resolve an opaque label to the permitted lot, current custodian, shipment and permitted next actions. Reject voided, unknown and foreign labels without revealing owner details. A repeated pickup scan for the same cargo returns its existing receipt.


### 15.2 M01 Marketplace access Endpoints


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

15.2 M01 Marketplace access Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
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

15.2 M01 Marketplace access Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-IAM-023 | PATCH | /api/v1/verifications/{id} | Update verifications (draft/editable fields only). | iam.verifications:U | VerificationUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-IAM-024 | POST | /api/v1/verifications/{id}/submit | Submit action on verifications. | iam.verifications:M | SubmitRequest (source ID, version where applicable, parameters) → 200 VerificationRead; 409 INVALID_STATE / STALE_VERSION, 422. Idempotency-Key. |
| API-IAM-025 | POST | /api/v1/verifications/{id}/decide | Decide action on verifications. | iam.verifications:M | DecideRequest (source ID, version where applicable, parameters) → 200 VerificationRead; 409 INVALID_STATE, 422. |
| API-IAM-026 | GET | /api/v1/verifications/{id}/history | Read-only view "history" of verifications. | iam.verifications:V | Query parameters → 200 HistoryResponse. |
| API-IAM-027 | POST | /api/v1/auth/login | Login action on staff session. | Public (credential challenge) | LoginRequest (source ID, version where applicable, parameters) → 200 AuthRead; 409 INVALID_STATE, 422. |
| API-IAM-028 | POST | /api/v1/auth/challenge | Challenge action on staff session. | Public (credential challenge) | ChallengeRequest (source ID, version where applicable, parameters) → 200 AuthRead; 409 INVALID_STATE, 422. |
| API-IAM-029 | POST | /api/v1/auth/refresh | Refresh action on staff session. | Public (credential challenge) | RefreshRequest (source ID, version where applicable, parameters) → 200 AuthRead; 409 INVALID_STATE, 422. |
| API-IAM-030 | POST | /api/v1/auth/logout | Logout action on staff session. | Authenticated user (own data) | LogoutRequest (source ID, version where applicable, parameters) → 200 AuthRead; 409 INVALID_STATE, 422. |


### 15.3 M02 Farms and cooperative mandates Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-FAR-001 | GET | /api/v1/farms | List farms (paged, filtered, sorted, scoped). | far.farms:V | Query: page, page_size, sort, filter, q → 200 Page[FarmListItem]; 401/403/422. |
| API-FAR-002 | GET | /api/v1/farms/{id} | Get one farms with lines and links. | far.farms:V | → 200 FarmRead; 404. |
| API-FAR-003 | POST | /api/v1/farms/{id}/publish | Publish action on farms. | far.farms:M | PublishRequest (source ID, version where applicable, parameters) → 200 FarmRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-FAR-004 | POST | /api/v1/farms/register | Register action on farms. | far.farms:M | RegisterRequest (source ID, version where applicable, parameters) → 200 FarmRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-FAR-005 | GET | /api/v1/farms/{id}/history | Read-only view "history" of farms. | far.farms:V | Query parameters → 200 HistoryResponse. |
| API-FAR-006 | GET | /api/v1/plots | List plots (paged, filtered, sorted, scoped). | far.plots:V | Query: page, page_size, sort, filter, q → 200 Page[PlotListItem]; 401/403/422. |
| API-FAR-007 | GET | /api/v1/plots/{id} | Get one plots with lines and links. | far.plots:V | → 200 PlotRead; 404. |
| API-FAR-008 | POST | /api/v1/plots/{id}/retire | Retire action on plots. | far.plots:M | RetireRequest (source ID, version where applicable, parameters) → 200 PlotRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-FAR-009 | POST | /api/v1/plots/register | Register action on plots. | far.plots:M | RegisterRequest (source ID, version where applicable, parameters) → 200 PlotRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-FAR-010 | GET | /api/v1/plots/{id}/history | Read-only view "history" of plots. | far.plots:V | Query parameters → 200 HistoryResponse. |
| API-FAR-011 | GET | /api/v1/locations | List locations (paged, filtered, sorted, scoped). | far.locations:V | Query: page, page_size, sort, filter, q → 200 Page[LocationListItem]; 401/403/422. |
| API-FAR-012 | POST | /api/v1/locations | Create locations (draft for documents). | far.locations:C | LocationCreate → 201 LocationRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-FAR-013 | GET | /api/v1/locations/{id} | Get one locations with lines and links. | far.locations:V | → 200 LocationRead; 404. |

15.3 M02 Farms and cooperative mandates Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-FAR-014 | PATCH | /api/v1/locations/{id} | Update locations (draft/editable fields only). | far.locations:U | LocationUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-FAR-015 | POST | /api/v1/locations/{id}/verify | Verify action on locations. | far.locations:M | VerifyRequest (source ID, version where applicable, parameters) → 200 LocationRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-FAR-016 | POST | /api/v1/locations/{id}/share | Share action on locations. | far.locations:M | ShareRequest (source ID, version where applicable, parameters) → 200 LocationRead; 409 INVALID_STATE, 422. |
| API-FAR-017 | GET | /api/v1/locations/{id}/history | Read-only view "history" of locations. | far.locations:V | Query parameters → 200 HistoryResponse. |
| API-FAR-018 | GET | /api/v1/mandates | List mandates (paged, filtered, sorted, scoped). | far.mandates:V | Query: page, page_size, sort, filter, q → 200 Page[MandateListItem]; 401/403/422. |
| API-FAR-019 | POST | /api/v1/mandates | Create mandates (draft for documents). | far.mandates:C | MandateCreate → 201 MandateRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-FAR-020 | GET | /api/v1/mandates/{id} | Get one mandates with lines and links. | far.mandates:V | → 200 MandateRead; 404. |
| API-FAR-021 | PATCH | /api/v1/mandates/{id} | Update mandates (draft/editable fields only). | far.mandates:U | MandateUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-FAR-022 | POST | /api/v1/mandates/{id}/approve | Check approval limit and separation of duties before recording the decision. | far.mandates:M | ApproveRequest (source ID, version where applicable, parameters) → 200 MandateRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-FAR-023 | POST | /api/v1/mandates/{id}/revoke | Revoke action on mandates. | far.mandates:M | RevokeRequest (source ID, version where applicable, reason) → 200 MandateRead; 409 INVALID_STATE, 422. |
| API-FAR-024 | GET | /api/v1/mandates/{id}/history | Read-only view "history" of mandates. | far.mandates:V | Query parameters → 200 HistoryResponse. |


### 15.4 M03 Crop seasons and field updates Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-CRP-001 | GET | /api/v1/crops | List crops (paged, filtered, sorted, scoped). | crp.crops:V | Query: page, page_size, sort, filter, q → 200 Page[CropListItem]; 401/403/422. |
| API-CRP-002 | POST | /api/v1/crops | Create crops (draft for documents). | crp.crops:C | CropCreate → 201 CropRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-CRP-003 | GET | /api/v1/crops/{id} | Get one crops with lines and links. | crp.crops:V | → 200 CropRead; 404. |
| API-CRP-004 | PATCH | /api/v1/crops/{id} | Update crops (draft/editable fields only). | crp.crops:U | CropUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-CRP-005 | POST | /api/v1/crops/{id}/publish | Publish action on crops. | crp.crops:M | PublishRequest (source ID, version where applicable, parameters) → 200 CropRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-CRP-006 | POST | /api/v1/crops/{id}/retire | Retire action on crops. | crp.crops:M | RetireRequest (source ID, version where applicable, parameters) → 200 CropRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-CRP-007 | GET | /api/v1/crops/{id}/history | Read-only view "history" of crops. | crp.crops:V | Query parameters → 200 HistoryResponse. |
| API-CRP-008 | GET | /api/v1/seasons | List seasons (paged, filtered, sorted, scoped). | crp.seasons:V | Query: page, page_size, sort, filter, q → 200 Page[SeasonListItem]; 401/403/422. |
| API-CRP-009 | GET | /api/v1/seasons/{id} | Get one seasons with lines and links. | crp.seasons:V | → 200 SeasonRead; 404. |
| API-CRP-010 | POST | /api/v1/seasons/{id}/close | Close action on seasons. | crp.seasons:M | CloseRequest (source ID, version where applicable, parameters) → 200 SeasonRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-CRP-011 | POST | /api/v1/seasons/open | Open action on seasons. | crp.seasons:M | OpenRequest (source ID, version where applicable, parameters) → 200 SeasonRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-CRP-012 | GET | /api/v1/seasons/{id}/history | Read-only view "history" of seasons. | crp.seasons:V | Query parameters → 200 HistoryResponse. |

15.4 M03 Crop seasons and field updates Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-CRP-013 | GET | /api/v1/observations | List observations (paged, filtered, sorted, scoped). | crp.observations:V | Query: page, page_size, sort, filter, q → 200 Page[ObservationListItem]; 401/403/422. |
| API-CRP-014 | GET | /api/v1/observations/{id} | Get one observations with lines and links. | crp.observations:V | → 200 ObservationRead; 404. |
| API-CRP-015 | POST | /api/v1/observations/{id}/correct | Correct action on observations. | crp.observations:M | CorrectRequest (source ID, version where applicable, parameters) → 200 ObservationRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-CRP-016 | POST | /api/v1/observations/record | Record action on observations. | crp.observations:M | RecordRequest (source ID, version where applicable, parameters) → 200 ObservationRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-CRP-017 | GET | /api/v1/milestones | List milestones (paged, filtered, sorted, scoped). | crp.milestones:V | Query: page, page_size, sort, filter, q → 200 Page[MilestoneListItem]; 401/403/422. |
| API-CRP-018 | POST | /api/v1/milestones | Create milestones (draft for documents). | crp.milestones:C | MilestoneCreate → 201 MilestoneRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-CRP-019 | GET | /api/v1/milestones/{id} | Get one milestones with lines and links. | crp.milestones:V | → 200 MilestoneRead; 404. |
| API-CRP-020 | PATCH | /api/v1/milestones/{id} | Update milestones (draft/editable fields only). | crp.milestones:U | MilestoneUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-CRP-021 | POST | /api/v1/milestones/{id}/schedule | Schedule action on milestones. | crp.milestones:M | ScheduleRequest (source ID, version where applicable, parameters) → 200 MilestoneRead; 409 INVALID_STATE, 422. |
| API-CRP-022 | POST | /api/v1/milestones/{id}/complete | Complete action on milestones. | crp.milestones:M | CompleteRequest (source ID, version where applicable, parameters) → 200 MilestoneRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-CRP-023 | GET | /api/v1/milestones/{id}/history | Read-only view "history" of milestones. | crp.milestones:V | Query parameters → 200 HistoryResponse. |


### 15.5 M04 Harvest forecasting and capacity Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-HVT-001 | GET | /api/v1/forecasts | List forecasts (paged, filtered, sorted, scoped). | hvt.forecasts:V | Query: page, page_size, sort, filter, q → 200 Page[ForecastListItem]; 401/403/422. |
| API-HVT-002 | POST | /api/v1/forecasts | Create forecasts (draft for documents). | hvt.forecasts:C | ForecastCreate → 201 ForecastRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-HVT-003 | GET | /api/v1/forecasts/{id} | Get one forecasts with lines and links. | hvt.forecasts:V | → 200 ForecastRead; 404. |
| API-HVT-004 | PATCH | /api/v1/forecasts/{id} | Update forecasts (draft/editable fields only). | hvt.forecasts:U | ForecastUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-HVT-005 | POST | /api/v1/forecasts/{id}/publish | Publish action on forecasts. | hvt.forecasts:M | PublishRequest (source ID, version where applicable, parameters) → 200 ForecastRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-HVT-006 | POST | /api/v1/forecasts/{id}/revise | Revise action on forecasts. | hvt.forecasts:M | ReviseRequest (source ID, version where applicable, parameters) → 200 ForecastRead; 409 INVALID_STATE, 422. |
| API-HVT-007 | GET | /api/v1/forecasts/{id}/history | Read-only view "history" of forecasts. | hvt.forecasts:V | Query parameters → 200 HistoryResponse. |
| API-HVT-008 | GET | /api/v1/supply-pools | List supply pools (paged, filtered, sorted, scoped). | hvt.supply_pools:V | Query: page, page_size, sort, filter, q → 200 Page[SupplyPoolListItem]; 401/403/422. |
| API-HVT-009 | POST | /api/v1/supply-pools | Create supply pools (draft for documents). | hvt.supply_pools:C | SupplyPoolCreate → 201 SupplyPoolRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-HVT-010 | GET | /api/v1/supply-pools/{id} | Get one supply pools with lines and links. | hvt.supply_pools:V | → 200 SupplyPoolRead; 404. |
| API-HVT-011 | PATCH | /api/v1/supply-pools/{id} | Update supply pools (draft/editable fields only). | hvt.supply_pools:U | SupplyPoolUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |

15.5 M04 Harvest forecasting and capacity Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-HVT-012 | POST | /api/v1/supply-pools/{id}/calculate | Compute all applicable amounts from versioned inputs on the server. | hvt.supply_pools:M | CalculateRequest (source ID, version where applicable, parameters) → 200 SupplyPoolRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-HVT-013 | POST | /api/v1/supply-pools/{id}/freeze | Freeze action on supply pools. | hvt.supply_pools:M | FreezeRequest (source ID, version where applicable, parameters) → 200 SupplyPoolRead; 409 INVALID_STATE, 422. |
| API-HVT-014 | GET | /api/v1/supply-pools/{id}/history | Read-only view "history" of supply pools. | hvt.supply_pools:V | Query parameters → 200 HistoryResponse. |
| API-HVT-015 | GET | /api/v1/shortfalls | List shortfalls (paged, filtered, sorted, scoped). | hvt.shortfalls:V | Query: page, page_size, sort, filter, q → 200 Page[ShortfallListItem]; 401/403/422. |
| API-HVT-016 | GET | /api/v1/shortfalls/{id} | Get one shortfalls with lines and links. | hvt.shortfalls:V | → 200 ShortfallRead; 404. |
| API-HVT-017 | POST | /api/v1/shortfalls/{id}/resolve | Resolve action on shortfalls. | hvt.shortfalls:M | ResolveRequest (source ID, version where applicable, parameters) → 200 ShortfallRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-HVT-018 | POST | /api/v1/shortfalls/open | Open action on shortfalls. | hvt.shortfalls:M | OpenRequest (source ID, version where applicable, parameters) → 200 ShortfallRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-HVT-019 | GET | /api/v1/shortfalls/{id}/history | Read-only view "history" of shortfalls. | hvt.shortfalls:V | Query parameters → 200 HistoryResponse. |
| API-HVT-020 | GET | /api/v1/readiness | List readiness (paged, filtered, sorted, scoped). | hvt.readiness:V | Query: page, page_size, sort, filter, q → 200 Page[ReadinesListItem]; 401/403/422. |
| API-HVT-021 | POST | /api/v1/readiness | Create readiness (draft for documents). | hvt.readiness:C | ReadinesCreate → 201 ReadinesRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-HVT-022 | GET | /api/v1/readiness/{id} | Get one readiness with lines and links. | hvt.readiness:V | → 200 ReadinesRead; 404. |

15.5 M04 Harvest forecasting and capacity Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-HVT-023 | PATCH | /api/v1/readiness/{id} | Update readiness (draft/editable fields only). | hvt.readiness:U | ReadinesUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-HVT-024 | POST | /api/v1/readiness/{id}/confirm | Confirm action on readiness. | hvt.readiness:M | ConfirmRequest (source ID, version where applicable, parameters) → 200 ReadinesRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-HVT-025 | POST | /api/v1/readiness/{id}/withdraw | Withdraw action on readiness. | hvt.readiness:M | WithdrawRequest (source ID, version where applicable, parameters) → 200 ReadinesRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-HVT-026 | GET | /api/v1/readiness/{id}/history | Read-only view "history" of readiness. | hvt.readiness:V | Query parameters → 200 HistoryResponse. |


### 15.6 M05 Produce listings and discovery Endpoints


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

15.6 M05 Produce listings and discovery Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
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

15.6 M05 Produce listings and discovery Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-MKT-024 | GET | /api/v1/watchlists/{id}/history | Read-only view "history" of watchlists. | mkt.watchlists:V | Query parameters → 200 HistoryResponse. |


### 15.7 M06 Buyer demand and market prices Endpoints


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

15.7 M06 Buyer demand and market prices Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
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

15.7 M06 Buyer demand and market prices Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-SRC-023 | POST | /api/v1/price-bulletins/generate | Generate action on price bulletins. | src.price_bulletins:M | GenerateRequest (source ID, version where applicable, parameters) → 200 PriceBulletinRead / 202 job; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-SRC-024 | GET | /api/v1/price-bulletins/{id}/history | Read-only view "history" of price bulletins. | src.price_bulletins:V | Query parameters → 200 HistoryResponse. |


### 15.8 M07 Offers and competitive bidding Endpoints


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

15.8 M07 Offers and competitive bidding Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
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

15.8 M07 Offers and competitive bidding Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-NEG-025 | POST | /api/v1/bids/{id}/submit | Submit action on bids. | neg.bids:M | SubmitRequest (source ID, version where applicable, parameters) → 200 BidRead; 409 INVALID_STATE / STALE_VERSION, 422. Idempotency-Key. |
| API-NEG-026 | POST | /api/v1/bids/{id}/award | Award action on bids. | neg.bids:M | AwardRequest (source ID, version where applicable, parameters) → 200 BidRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-NEG-027 | GET | /api/v1/bids/{id}/history | Read-only view "history" of bids. | neg.bids:V | Query parameters → 200 HistoryResponse. |


### 15.9 M08 Advance reservations and orders Endpoints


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

15.9 M08 Advance reservations and orders Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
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

15.9 M08 Advance reservations and orders Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-RES-023 | GET | /api/v1/order-lines/{id}/history | Read-only view "history" of order lines. | res.order_lines:V | Query parameters → 200 HistoryResponse. |
| API-RES-024 | GET | /api/v1/allocations | List allocations (paged, filtered, sorted, scoped). | res.allocations:V | Query: page, page_size, sort, filter, q → 200 Page[AllocationListItem]; 401/403/422. |
| API-RES-025 | POST | /api/v1/allocations | Create allocations (draft for documents). | res.allocations:C | AllocationCreate → 201 AllocationRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-RES-026 | GET | /api/v1/allocations/{id} | Get one allocations with lines and links. | res.allocations:V | → 200 AllocationRead; 404. |
| API-RES-027 | PATCH | /api/v1/allocations/{id} | Update allocations (draft/editable fields only). | res.allocations:U | AllocationUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-RES-028 | POST | /api/v1/allocations/{id}/assign | Assign action on allocations. | res.allocations:M | AssignRequest (source ID, version where applicable, parameters) → 200 AllocationRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-RES-029 | POST | /api/v1/allocations/{id}/release | Verify release gates and record the final disposition once. | res.allocations:M | ReleaseRequest (source ID, version where applicable, parameters) → 200 AllocationRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-RES-030 | GET | /api/v1/allocations/{id}/history | Read-only view "history" of allocations. | res.allocations:V | Query parameters → 200 HistoryResponse. |


### 15.10 M09 Farm purchase agreements Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-AGR-001 | GET | /api/v1/agreements | List agreements (paged, filtered, sorted, scoped). | agr.agreements:V | Query: page, page_size, sort, filter, q → 200 Page[AgreementListItem]; 401/403/422. |
| API-AGR-002 | POST | /api/v1/agreements | Create agreements (draft for documents). | agr.agreements:C | AgreementCreate → 201 AgreementRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-AGR-003 | GET | /api/v1/agreements/{id} | Get one agreements with lines and links. | agr.agreements:V | → 200 AgreementRead; 404. |
| API-AGR-004 | PATCH | /api/v1/agreements/{id} | Update agreements (draft/editable fields only). | agr.agreements:U | AgreementUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-AGR-005 | POST | /api/v1/agreements/{id}/submit | Submit action on agreements. | agr.agreements:M | SubmitRequest (source ID, version where applicable, parameters) → 200 AgreementRead; 409 INVALID_STATE / STALE_VERSION, 422. Idempotency-Key. |
| API-AGR-006 | POST | /api/v1/agreements/{id}/activate | Activate action on agreements. | agr.agreements:M | ActivateRequest (source ID, version where applicable, parameters) → 200 AgreementRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-AGR-007 | POST | /api/v1/agreements/{id}/cancel | Cancel action on agreements. | agr.agreements:M | CancelRequest (source ID, version where applicable, reason) → 200 AgreementRead; 409 INVALID_STATE, 422. |
| API-AGR-008 | GET | /api/v1/agreements/{id}/history | Read-only view "history" of agreements. | agr.agreements:V | Query parameters → 200 HistoryResponse. |
| API-AGR-009 | GET | /api/v1/acceptances | List acceptances (paged, filtered, sorted, scoped). | agr.acceptances:V | Query: page, page_size, sort, filter, q → 200 Page[AcceptanceListItem]; 401/403/422. |
| API-AGR-010 | GET | /api/v1/acceptances/{id} | Get one acceptances with lines and links. | agr.acceptances:V | → 200 AcceptanceRead; 404. |

15.10 M09 Farm purchase agreements Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-AGR-011 | POST | /api/v1/acceptances/{id}/withdraw | Withdraw action on acceptances. | agr.acceptances:M | WithdrawRequest (source ID, version where applicable, parameters) → 200 AcceptanceRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-AGR-012 | POST | /api/v1/acceptances/record | Record action on acceptances. | agr.acceptances:M | RecordRequest (source ID, version where applicable, parameters) → 200 AcceptanceRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-AGR-013 | GET | /api/v1/amendments | List amendments (paged, filtered, sorted, scoped). | agr.amendments:V | Query: page, page_size, sort, filter, q → 200 Page[AmendmentListItem]; 401/403/422. |
| API-AGR-014 | POST | /api/v1/amendments | Create amendments (draft for documents). | agr.amendments:C | AmendmentCreate → 201 AmendmentRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-AGR-015 | GET | /api/v1/amendments/{id} | Get one amendments with lines and links. | agr.amendments:V | → 200 AmendmentRead; 404. |
| API-AGR-016 | PATCH | /api/v1/amendments/{id} | Update amendments (draft/editable fields only). | agr.amendments:U | AmendmentUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-AGR-017 | POST | /api/v1/amendments/{id}/submit | Submit action on amendments. | agr.amendments:M | SubmitRequest (source ID, version where applicable, parameters) → 200 AmendmentRead; 409 INVALID_STATE / STALE_VERSION, 422. Idempotency-Key. |
| API-AGR-018 | POST | /api/v1/amendments/{id}/approve | Check approval limit and separation of duties before recording the decision. | agr.amendments:M | ApproveRequest (source ID, version where applicable, parameters) → 200 AmendmentRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-AGR-019 | POST | /api/v1/amendments/{id}/decline | Decline action on amendments. | agr.amendments:M | DeclineRequest (source ID, version where applicable, parameters) → 200 AmendmentRead; 409 INVALID_STATE, 422. |
| API-AGR-020 | GET | /api/v1/amendments/{id}/history | Read-only view "history" of amendments. | agr.amendments:V | Query parameters → 200 HistoryResponse. |

15.10 M09 Farm purchase agreements Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-AGR-021 | GET | /api/v1/schedules | List schedules (paged, filtered, sorted, scoped). | agr.schedules:V | Query: page, page_size, sort, filter, q → 200 Page[ScheduleListItem]; 401/403/422. |
| API-AGR-022 | POST | /api/v1/schedules | Create schedules (draft for documents). | agr.schedules:C | ScheduleCreate → 201 ScheduleRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-AGR-023 | GET | /api/v1/schedules/{id} | Get one schedules with lines and links. | agr.schedules:V | → 200 ScheduleRead; 404. |
| API-AGR-024 | PATCH | /api/v1/schedules/{id} | Update schedules (draft/editable fields only). | agr.schedules:U | ScheduleUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-AGR-025 | POST | /api/v1/schedules/{id}/schedule | Schedule action on schedules. | agr.schedules:M | ScheduleRequest (source ID, version where applicable, parameters) → 200 ScheduleRead; 409 INVALID_STATE, 422. |
| API-AGR-026 | POST | /api/v1/schedules/{id}/revise | Revise action on schedules. | agr.schedules:M | ReviseRequest (source ID, version where applicable, parameters) → 200 ScheduleRead; 409 INVALID_STATE, 422. |
| API-AGR-027 | GET | /api/v1/schedules/{id}/history | Read-only view "history" of schedules. | agr.schedules:V | Query parameters → 200 HistoryResponse. |


### 15.11 M10 Harvest lots and traceability Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-LOT-001 | GET | /api/v1/lots | List lots (paged, filtered, sorted, scoped). | lot.lots:V | Query: page, page_size, sort, filter, q → 200 Page[LotListItem]; 401/403/422. |
| API-LOT-002 | GET | /api/v1/lots/{id} | Get one lots with lines and links. | lot.lots:V | → 200 LotRead; 404. |
| API-LOT-003 | POST | /api/v1/lots/{id}/release | Verify release gates and record the final disposition once. | lot.lots:M | ReleaseRequest (source ID, version where applicable, parameters) → 200 LotRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-LOT-004 | POST | /api/v1/lots/register | Register action on lots. | lot.lots:M | RegisterRequest (source ID, version where applicable, parameters) → 200 LotRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-LOT-005 | GET | /api/v1/lots/{id}/history | Read-only view "history" of lots. | lot.lots:V | Query parameters → 200 HistoryResponse. |
| API-LOT-006 | GET | /api/v1/weighings | List weighings (paged, filtered, sorted, scoped). | lot.weighings:V | Query: page, page_size, sort, filter, q → 200 Page[WeighingListItem]; 401/403/422. |
| API-LOT-007 | GET | /api/v1/weighings/{id} | Get one weighings with lines and links. | lot.weighings:V | → 200 WeighingRead; 404. |
| API-LOT-008 | POST | /api/v1/weighings/{id}/correct | Correct action on weighings. | lot.weighings:M | CorrectRequest (source ID, version where applicable, parameters) → 200 WeighingRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-LOT-009 | POST | /api/v1/weighings/record | Record action on weighings. | lot.weighings:M | RecordRequest (source ID, version where applicable, parameters) → 200 WeighingRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-LOT-010 | GET | /api/v1/movements | List movements (paged, filtered, sorted, scoped). | lot.movements:V | Query: page, page_size, sort, filter, q → 200 Page[MovementListItem]; 401/403/422. |
| API-LOT-011 | GET | /api/v1/movements/{id} | Get one movements with lines and links. | lot.movements:V | → 200 MovementRead; 404. |
| API-LOT-012 | POST | /api/v1/movements/{id}/reverse | Append a compensating event with the original reference and reason. | lot.movements:M | ReverseRequest (source ID, version where applicable, reason) → 200 MovementRead; 409 INVALID_STATE, 422. Idempotency-Key. |

15.11 M10 Harvest lots and traceability Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-LOT-013 | POST | /api/v1/movements/record | Record action on movements. | lot.movements:M | RecordRequest (source ID, version where applicable, parameters) → 200 MovementRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-LOT-014 | GET | /api/v1/lot-links | List lot links (paged, filtered, sorted, scoped). | lot.lot_links:V | Query: page, page_size, sort, filter, q → 200 Page[LotLinkListItem]; 401/403/422. |
| API-LOT-015 | POST | /api/v1/lot-links | Create lot links (draft for documents). | lot.lot_links:C | LotLinkCreate → 201 LotLinkRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-LOT-016 | GET | /api/v1/lot-links/{id} | Get one lot links with lines and links. | lot.lot_links:V | → 200 LotLinkRead; 404. |
| API-LOT-017 | PATCH | /api/v1/lot-links/{id} | Update lot links (draft/editable fields only). | lot.lot_links:U | LotLinkUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-LOT-018 | POST | /api/v1/lot-links/{id}/split | Split action on lot links. | lot.lot_links:M | SplitRequest (source ID, version where applicable, parameters) → 200 LotLinkRead; 409 INVALID_STATE, 422. |
| API-LOT-019 | POST | /api/v1/lot-links/{id}/trace | Trace action on lot links. | lot.lot_links:M | TraceRequest (source ID, version where applicable, parameters) → 200 LotLinkRead; 409 INVALID_STATE, 422. |
| API-LOT-020 | GET | /api/v1/lot-links/{id}/history | Read-only view "history" of lot links. | lot.lot_links:V | Query parameters → 200 HistoryResponse. |


### 15.12 M11 Grading and quantity acceptance Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-QLT-001 | GET | /api/v1/inspections | List inspections (paged, filtered, sorted, scoped). | qlt.inspections:V | Query: page, page_size, sort, filter, q → 200 Page[InspectionListItem]; 401/403/422. |
| API-QLT-002 | GET | /api/v1/inspections/{id} | Get one inspections with lines and links. | qlt.inspections:V | → 200 InspectionRead; 404. |
| API-QLT-003 | POST | /api/v1/inspections/{id}/submit | Submit action on inspections. | qlt.inspections:M | SubmitRequest (source ID, version where applicable, parameters) → 200 InspectionRead; 409 INVALID_STATE / STALE_VERSION, 422. Idempotency-Key. |
| API-QLT-004 | POST | /api/v1/inspections/open | Open action on inspections. | qlt.inspections:M | OpenRequest (source ID, version where applicable, parameters) → 200 InspectionRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-QLT-005 | GET | /api/v1/inspections/{id}/history | Read-only view "history" of inspections. | qlt.inspections:V | Query parameters → 200 HistoryResponse. |
| API-QLT-006 | GET | /api/v1/findings | List findings (paged, filtered, sorted, scoped). | qlt.findings:V | Query: page, page_size, sort, filter, q → 200 Page[FindingListItem]; 401/403/422. |
| API-QLT-007 | GET | /api/v1/findings/{id} | Get one findings with lines and links. | qlt.findings:V | → 200 FindingRead; 404. |
| API-QLT-008 | POST | /api/v1/findings/{id}/correct | Correct action on findings. | qlt.findings:M | CorrectRequest (source ID, version where applicable, parameters) → 200 FindingRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-QLT-009 | POST | /api/v1/findings/record | Record action on findings. | qlt.findings:M | RecordRequest (source ID, version where applicable, parameters) → 200 FindingRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-QLT-010 | GET | /api/v1/findings/{id}/history | Read-only view "history" of findings. | qlt.findings:V | Query parameters → 200 HistoryResponse. |
| API-QLT-011 | GET | /api/v1/decisions | List decisions (paged, filtered, sorted, scoped). | qlt.decisions:V | Query: page, page_size, sort, filter, q → 200 Page[DecisionListItem]; 401/403/422. |

15.12 M11 Grading and quantity acceptance Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-QLT-012 | POST | /api/v1/decisions | Create decisions (draft for documents). | qlt.decisions:C | DecisionCreate → 201 DecisionRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-QLT-013 | GET | /api/v1/decisions/{id} | Get one decisions with lines and links. | qlt.decisions:V | → 200 DecisionRead; 404. |
| API-QLT-014 | PATCH | /api/v1/decisions/{id} | Update decisions (draft/editable fields only). | qlt.decisions:U | DecisionUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-QLT-015 | POST | /api/v1/decisions/{id}/submit | Submit action on decisions. | qlt.decisions:M | SubmitRequest (source ID, version where applicable, parameters) → 200 DecisionRead; 409 INVALID_STATE / STALE_VERSION, 422. Idempotency-Key. |
| API-QLT-016 | POST | /api/v1/decisions/{id}/finalize | Finalize action on decisions. | qlt.decisions:M | FinalizeRequest (source ID, version where applicable, parameters) → 200 DecisionRead; 409 INVALID_STATE, 422. |
| API-QLT-017 | GET | /api/v1/decisions/{id}/history | Read-only view "history" of decisions. | qlt.decisions:V | Query parameters → 200 HistoryResponse. |
| API-QLT-018 | GET | /api/v1/disputes | List disputes (paged, filtered, sorted, scoped). | qlt.disputes:V | Query: page, page_size, sort, filter, q → 200 Page[DisputeListItem]; 401/403/422. |
| API-QLT-019 | GET | /api/v1/disputes/{id} | Get one disputes with lines and links. | qlt.disputes:V | → 200 DisputeRead; 404. |
| API-QLT-020 | POST | /api/v1/disputes/{id}/resolve | Resolve action on disputes. | qlt.disputes:M | ResolveRequest (source ID, version where applicable, parameters) → 200 DisputeRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-QLT-021 | POST | /api/v1/disputes/open | Open action on disputes. | qlt.disputes:M | OpenRequest (source ID, version where applicable, parameters) → 200 DisputeRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-QLT-022 | GET | /api/v1/disputes/{id}/history | Read-only view "history" of disputes. | qlt.disputes:V | Query parameters → 200 HistoryResponse. |


### 15.13 M12 Collection and delivery Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-LOG-001 | GET | /api/v1/shipments | List shipments (paged, filtered, sorted, scoped). | log.shipments:V | Query: page, page_size, sort, filter, q → 200 Page[ShipmentListItem]; 401/403/422. |
| API-LOG-002 | POST | /api/v1/shipments | Create shipments (draft for documents). | log.shipments:C | ShipmentCreate → 201 ShipmentRead; 409 DUPLICATE_*, 422. Idempotency-Key. |
| API-LOG-003 | GET | /api/v1/shipments/{id} | Get one shipments with lines and links. | log.shipments:V | → 200 ShipmentRead; 404. |
| API-LOG-004 | PATCH | /api/v1/shipments/{id} | Update shipments (draft/editable fields only). | log.shipments:U | ShipmentUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-LOG-005 | POST | /api/v1/shipments/{id}/plan | Plan action on shipments. | log.shipments:M | PlanRequest (source ID, version where applicable, parameters) → 200 ShipmentRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-LOG-006 | POST | /api/v1/shipments/{id}/dispatch | Dispatch action on shipments. | log.shipments:M | DispatchRequest (source ID, version where applicable, parameters) → 200 ShipmentRead; 409 INVALID_STATE / APPROVAL_REQUIRED, 422. Idempotency-Key. |
| API-LOG-007 | GET | /api/v1/shipments/{id}/history | Read-only view "history" of shipments. | log.shipments:V | Query parameters → 200 HistoryResponse. |
| API-LOG-008 | GET | /api/v1/cargo | List cargo (paged, filtered, sorted, scoped). | log.cargo:V | Query: page, page_size, sort, filter, q → 200 Page[CargoListItem]; 401/403/422. |
| API-LOG-009 | GET | /api/v1/cargo/{id} | Get one cargo with lines and links. | log.cargo:V | → 200 CargoRead; 404. |
| API-LOG-010 | POST | /api/v1/cargo/{id}/remove | Remove action on cargo. | log.cargo:M | RemoveRequest (source ID, version where applicable, parameters) → 200 CargoRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-LOG-011 | POST | /api/v1/cargo/scan | Scan action on cargo. | log.cargo:M | ScanRequest (source ID, version where applicable, parameters) → 200 CargoRead; 409 INVALID_STATE, 422. Idempotency-Key. |

15.13 M12 Collection and delivery Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-LOG-012 | GET | /api/v1/cargo/{id}/history | Read-only view "history" of cargo. | log.cargo:V | Query parameters → 200 HistoryResponse. |
| API-LOG-013 | GET | /api/v1/handoffs | List handoffs (paged, filtered, sorted, scoped). | log.handoffs:V | Query: page, page_size, sort, filter, q → 200 Page[HandoffListItem]; 401/403/422. |
| API-LOG-014 | GET | /api/v1/handoffs/{id} | Get one handoffs with lines and links. | log.handoffs:V | → 200 HandoffRead; 404. |
| API-LOG-015 | POST | /api/v1/handoffs/{id}/confirm | Confirm action on handoffs. | log.handoffs:M | ConfirmRequest (source ID, version where applicable, parameters) → 200 HandoffRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-LOG-016 | POST | /api/v1/handoffs/record | Record action on handoffs. | log.handoffs:M | RecordRequest (source ID, version where applicable, parameters) → 200 HandoffRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-LOG-017 | GET | /api/v1/proofs | List proofs (paged, filtered, sorted, scoped). | log.proofs:V | Query: page, page_size, sort, filter, q → 200 Page[ProofListItem]; 401/403/422. |
| API-LOG-018 | GET | /api/v1/proofs/{id} | Get one proofs with lines and links. | log.proofs:V | → 200 ProofRead; 404. |
| API-LOG-019 | POST | /api/v1/proofs/{id}/verify | Verify action on proofs. | log.proofs:M | VerifyRequest (source ID, version where applicable, parameters) → 200 ProofRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-LOG-020 | POST | /api/v1/proofs/record | Record action on proofs. | log.proofs:M | RecordRequest (source ID, version where applicable, parameters) → 200 ProofRead; 409 INVALID_STATE, 422. Idempotency-Key. |


### 15.14 M13 Deposits and final settlement Endpoints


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

15.14 M13 Deposits and final settlement Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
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


### 15.15 M14 Reputation and case management Endpoints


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

15.15 M14 Reputation and case management Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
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

15.15 M14 Reputation and case management Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-RAT-024 | POST | /api/v1/appeals/{id}/submit | Submit action on appeals. | rat.appeals:M | SubmitRequest (source ID, version where applicable, parameters) → 200 AppealRead; 409 INVALID_STATE / STALE_VERSION, 422. Idempotency-Key. |
| API-RAT-025 | POST | /api/v1/appeals/{id}/decide | Decide action on appeals. | rat.appeals:M | DecideRequest (source ID, version where applicable, parameters) → 200 AppealRead; 409 INVALID_STATE, 422. |
| API-RAT-026 | GET | /api/v1/appeals/{id}/history | Read-only view "history" of appeals. | rat.appeals:V | Query parameters → 200 HistoryResponse. |


### 15.16 M15 Harvest alerts and Telegram Endpoints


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

15.16 M15 Harvest alerts and Telegram Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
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

15.16 M15 Harvest alerts and Telegram Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-ALT-022 | GET | /api/v1/chat-links/{id} | Get one chat links with lines and links. | alt.chat_links:V | → 200 ChatLinkRead; 404. |
| API-ALT-023 | PATCH | /api/v1/chat-links/{id} | Update chat links (draft/editable fields only). | alt.chat_links:U | ChatLinkUpdate + row_version → 200; 409 STALE_VERSION/INVALID_STATE, 422. Idempotency-Key. |
| API-ALT-024 | POST | /api/v1/chat-links/{id}/issue | Issue action on chat links. | alt.chat_links:M | IssueRequest (source ID, version where applicable, parameters) → 200 ChatLinkRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-ALT-025 | POST | /api/v1/chat-links/{id}/revoke | Revoke action on chat links. | alt.chat_links:M | RevokeRequest (source ID, version where applicable, reason) → 200 ChatLinkRead; 409 INVALID_STATE, 422. |
| API-ALT-026 | GET | /api/v1/chat-links/{id}/history | Read-only view "history" of chat links. | alt.chat_links:V | Query parameters → 200 HistoryResponse. |


### 15.17 M16 Analytics and governance Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-GOV-001 | GET | /api/v1/reports | List reports (paged, filtered, sorted, scoped). | gov.reports:V | Query: page, page_size, sort, filter, q → 200 Page[ReportListItem]; 401/403/422. |
| API-GOV-002 | GET | /api/v1/reports/{id} | Get one reports with lines and links. | gov.reports:V | → 200 ReportRead; 404. |
| API-GOV-003 | POST | /api/v1/reports/{id}/export | Export action on reports. | gov.reports:M | ExportRequest (source ID, version where applicable, parameters) → 200 ReportRead / 202 job; 409 INVALID_STATE, 422. |
| API-GOV-004 | POST | /api/v1/reports/run | Run action on reports. | gov.reports:M | RunRequest (source ID, version where applicable, parameters) → 200 ReportRead / 202 job; 409 INVALID_STATE, 422. |
| API-GOV-005 | GET | /api/v1/reports/{id}/history | Read-only view "history" of reports. | gov.reports:V | Query parameters → 200 HistoryResponse. |
| API-GOV-006 | GET | /api/v1/audits | List audits (paged, filtered, sorted, scoped). | gov.audits:V | Query: page, page_size, sort, filter, q → 200 Page[AuditListItem]; 401/403/422. |
| API-GOV-007 | GET | /api/v1/audits/{id} | Get one audits with lines and links. | gov.audits:V | → 200 AuditRead; 404. |
| API-GOV-008 | POST | /api/v1/audits/{id}/export | Export action on audits. | gov.audits:M | ExportRequest (source ID, version where applicable, parameters) → 200 AuditRead / 202 job; 409 INVALID_STATE, 422. |
| API-GOV-009 | POST | /api/v1/audits/record | Record action on audits. | gov.audits:M | RecordRequest (source ID, version where applicable, parameters) → 200 AuditRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-GOV-010 | GET | /api/v1/events | List events (paged, filtered, sorted, scoped). | gov.events:V | Query: page, page_size, sort, filter, q → 200 Page[EventListItem]; 401/403/422. |
| API-GOV-011 | GET | /api/v1/events/{id} | Get one events with lines and links. | gov.events:V | → 200 EventRead; 404. |
| API-GOV-012 | POST | /api/v1/events/{id}/replay | Replay action on events. | gov.events:M | ReplayRequest (source ID, version where applicable, parameters) → 200 EventRead; 409 INVALID_STATE, 422. |

15.17 M16 Analytics and governance Endpoints


| API ID | Method | Endpoint URL | Description | Permission | Request / Response and Status Codes |
|---|---|---|---|---|---|
| API-GOV-013 | POST | /api/v1/events/ingest | Authenticate and deduplicate the provider event before assigning a settlement. | gov.events:M | IngestRequest (source ID, version where applicable, parameters) → 200 EventRead; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-GOV-014 | GET | /api/v1/exports | List exports (paged, filtered, sorted, scoped). | gov.exports:V | Query: page, page_size, sort, filter, q → 200 Page[ExportListItem]; 401/403/422. |
| API-GOV-015 | GET | /api/v1/exports/{id} | Get one exports with lines and links. | gov.exports:V | → 200 ExportRead; 404. |
| API-GOV-016 | POST | /api/v1/exports/{id}/revoke | Revoke action on exports. | gov.exports:M | RevokeRequest (source ID, version where applicable, reason) → 200 ExportRead; 409 INVALID_STATE, 422. |
| API-GOV-017 | POST | /api/v1/exports/generate | Generate action on exports. | gov.exports:M | GenerateRequest (source ID, version where applicable, parameters) → 200 ExportRead / 202 job; 409 INVALID_STATE, 422. Idempotency-Key. |
| API-GOV-018 | GET | /api/v1/exports/{id}/history | Read-only view "history" of exports. | gov.exports:V | Query parameters → 200 HistoryResponse. |


### 15.18 Forward purchase example

The following aliases stand for UUIDs. Each successful write returns the resource ID, state, revision and correlation ID. Submit the returned revision with the next edit.


| Action | Request data | Expected result |
|---|---|---|
| Publish forecast | S17, 10000 kg, 2027-01-15 through 2027-01-20, buffer 0.10 | Published revision 1 with 9000 kg capacity |
| Reserve against listing | L17, revision 1, quantity 2000 kg, operation KF17A | H17 held, 7000 kg free and expiry returned |
| Retry KF17A | Same body and buyer | Same H17 and original expiry |
| Change KF17A | Quantity 2500 kg | HTTP 409 IDEMPOTENCY_CONFLICT |
| Convert H17 | Buyer, seller, quote and hold IDs | O17 placed, hold converted once |

15.18 Forward purchase example


| Action | Request data | Expected result |
|---|---|---|
| Record acceptance | Agreement ID, revision, document digest, signer | Second distinct authorized signer completes signatures |
| Generate deposit | O17, USD 200.00, merchant account | Pending intent with expiry and unique reference |
| Receive partner event | Verified event and transaction references | Apply USD 200.00 once after exact matching |
| Finalize receipt | SH17, accepted 1700 kg, rejected 100 kg | Issue eligible balance USD 680.00 including freight |


# 16. Role and Permission Matrix

Module grants set upper limits. Organization, mandate, ownership, approval limits and resource rules in Section 16 further restrict commands.


### 16.1 Roles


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


### 16.2 Role-by-Module Permission Matrix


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

Permission catalogue. The backend defines 198 permission codes (one per resource and action letter used by an endpoint). Examples: agr.acceptances:M, agr.acceptances:V, agr.agreements:C, agr.agreements:M, agr.agreements:U, agr.agreements:V. The full list is generated from the API inventory (Appendix D) and seeded by migration.


### 16.3 Effective permissions

Module rights are ceilings. Deny by default and intersect role, organization, ownership, mandate dates, assignment, record state and action policy. Buyers may read published supply, acknowledge updates and submit their own claims. Only the grower or mandated agent may revise yield. Only an offer recipient can accept it. A carrier sees assigned stops while active. A mandate ending mid-trade returns control to the farmer and preserves existing commitments.


### 16.4 Independent approval

Only assigned reviewers may approve identity or market samples. The submitter shall never approve their own evidence, refund, settlement exception, dispute or appeal. Require both parties to accept a changed agreement. Platform administrators cannot sign for either party. Inspectors record findings independently of payment staff.


### 16.5 Machine accounts

Limit service accounts to named queues and event types. Prohibit interactive login, signing, bidding and discretionary refunds. Audit each replay with original event and operator. Apply the same ownership tests to exports and signed file URLs.


# 17. Data Validation Rules


| Condition | Required behavior |
|---|---|
| Estimate or date invalid | Reject negative yield, reserve outside 0 to 100 percent or inverted window. Zero yield freezes supply. |
| Buyer requests stock | Check positive quantity, minimum, step, grade, available balance and collection window at commit. |
| Competing claim | Return current revision and remaining capacity. Require explicit resubmission for a smaller order. |
| Delayed harvest | Show prior and revised dates. Preserve signed terms until counterparties approve an amendment. |
| Inspection incomplete | Require accepted plus rejected plus pending to equal delivered net weight. Block final settlement while pending is positive. |
| Duplicate payment | Acknowledge verified replay without another credit. Route cross-order references to finance review. |
| Cancellation | Release only unconsumed claims. Create a linked refund review for any unused advance. |


# 18. Error Handling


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

Return code, correlation ID, localized message key, retryability and field errors. Suppress secrets, stack traces and other buyers' data.


# 19. Security Requirements

The security lead shall collect positive and negative test evidence in staging. Use synthetic identity and payment data. Treat exact locations, payment references, identity records, contracts and contact details as restricted data.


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

19. Security Requirements


| SEC ID | Category | Attribute | Measurable Requirement Specification |
|---|---|---|---|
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


# 20. Reporting Requirements

Apply the caller's current scope at execution and download. State the local period, filters, currency, units and last refresh. Keep estimates separate from actuals. Show unavailable ratios when their denominator is zero. Exclude reversed entries from net measures while preserving adjustment drill-down.


### 20.1 Report Catalogue


| Report ID | Report Title | Domain | Mandatory Parameters | Output Columns and Aggregations |
|---|---|---|---|---|
| RPT-01 | Verified growers | Farms and cooperative mandates | Authorized branches, local date interval and cutoff | province, crop, farms, sellers |
| RPT-02 | Season area | Crop seasons and field updates | Authorized branches, local date interval and cutoff | district, crop, area ha, period |
| RPT-03 | Harvest calendar | Harvest forecasting and capacity | Authorized branches, local date interval and cutoff | province, variety, window, expected kg, status |
| RPT-04 | Forecast accuracy | Harvest forecasting and capacity | Authorized branches, local date interval and cutoff | season, baseline, actual, absolute error percent |
| RPT-05 | Advance availability | Harvest forecasting and capacity | Authorized branches, local date interval and cutoff | pool, cap, held, committed, free |
| RPT-06 | Shortfall exposure | Harvest forecasting and capacity | Authorized branches, local date interval and cutoff | farm, order, deficit, owner, age |
| RPT-07 | Listing performance | Produce listings and discovery | Authorized branches, local date interval and cutoff | region, listing count, reserved count, conversion |
| RPT-08 | Unfilled demand | Buyer demand and market prices | Authorized branches, local date interval and cutoff | crop, grade, required date, remaining quantity |
| RPT-09 | Market price bulletin | Buyer demand and market prices | Authorized branches, local date interval and cutoff | market, grade, date, unit, currency, median, count |
| RPT-10 | Bid audit | Offers and competitive bidding | Authorized branches, local date interval and cutoff | auction, bid count, winning price, decision |
| RPT-11 | Expiring holds | Advance reservations and orders | Authorized branches, local date interval and cutoff | reference, quantity, expiry, owner |
| RPT-12 | Agreement progress | Farm purchase agreements | Authorized branches, local date interval and cutoff | order, original, current, next date |
| RPT-13 | Lot mass balance | Harvest lots and traceability | Authorized branches, local date interval and cutoff | lot, origin, available, allocated, disputed, released |
| RPT-14 | Acceptance yield | Grading and quantity acceptance | Authorized branches, local date interval and cutoff | grade, accepted, rejected, yield |
| RPT-15 | Quality disputes | Grading and quantity acceptance | Authorized branches, local date interval and cutoff | case, amount, currency, status, age |

20.1 Report Catalogue


| Report ID | Report Title | Domain | Mandatory Parameters | Output Columns and Aggregations |
|---|---|---|---|---|
| RPT-16 | Delivery punctuality | Collection and delivery | Authorized branches, local date interval and cutoff | carrier, area, late, on time, failed |
| RPT-17 | Deposit aging | Deposits and final settlement | Authorized branches, local date interval and cutoff | seller, trade, amount, days |
| RPT-18 | Settlement exception queue | Deposits and final settlement | Authorized branches, local date interval and cutoff | provider, intent, state, mismatch, age |
| RPT-19 | Realized producer sales | Deposits and final settlement | Authorized branches, local date interval and cutoff | farm, period, currency, produce, outstanding |
| RPT-20 | Reputation health | Reputation and case management | Authorized branches, local date interval and cutoff | seller, score, sample size, cutoff |
| RPT-21 | Alert reach | Harvest alerts and Telegram | Authorized branches, local date interval and cutoff | event type, channel, attempted, acknowledged |
| RPT-22 | Marketplace supply and demand | Analytics and governance | Authorized branches, local date interval and cutoff | region, crop, period, projected, available, requested |


### 20.2 Report Logic, Sources, Permissions and Currency Treatment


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

20.2 Report Logic, Sources, Permissions and Currency Treatment


| Report ID | Formulas and logic | Source tables | Permission | Grouping and totals | Currency treatment |
|---|---|---|---|---|---|
| RPT-10 | Reconstruct ranking at close using eligible bid value and tie rules. Restrict identities to authorized review. | auctions, bids | neg.auctions:V | By organization and listed dimensions | Separate monetary columns by currency; display quantities in their base units. |
| RPT-11 | List active holds with positive seconds remaining up to the selected threshold. | reservations, supply_pools | res.reservations:V | By organization and listed dimensions | Separate monetary columns by currency; display quantities in their base units. |
| RPT-12 | Show original terms, approved changes and currently due installments, excluding superseded copies from totals. | agreements, amendments, schedules | agr.agreements:V | By organization and listed dimensions | Separate monetary columns by currency; display quantities in their base units. |
| RPT-13 | Sum signed stock movements and reconcile splits, custody and return locations with measured net. | lots, movements, lot_links | lot.lots:V | By organization and listed dimensions | Separate monetary columns by currency; display quantities in their base units. |
| RPT-14 | Divide accepted quantity by presented mass for finalized decisions only. Do not average unweighted percentages. | decisions, inspections | qlt.decisions:V | By organization and listed dimensions | Separate monetary columns by currency; display quantities in their base units. |
| RPT-15 | Show open quantities and held value by review owner. Mask evidence from unauthorized parties. | disputes, decisions | qlt.disputes:V | By organization and listed dimensions | Separate monetary columns by currency; display quantities in their base units. |
| RPT-16 | Count verified arrivals by end of contracted window divided by completed arrivals. List failed attempts separately. | shipments, schedules, proofs | log.shipments:V | By organization and listed dimensions | Separate monetary columns by currency; display quantities in their base units. |
| RPT-17 | Confirmed advances less applied and refunded amounts by currency. Age open balances from confirmation. | payments, orders, invoices | pay.payments:V | By organization and listed dimensions | Separate monetary columns by currency; display quantities in their base units. |
| RPT-18 | Match verified transfers to intended receiver, amount, currency and unique reference. Flag uncertain payouts separately. | intents, payments, refunds | pay.intents:V | By organization and listed dimensions | Separate monetary columns by currency; display quantities in their base units. |

20.2 Report Logic, Sources, Permissions and Currency Treatment


| Report ID | Formulas and logic | Source tables | Permission | Grouping and totals | Currency treatment |
|---|---|---|---|---|---|
| RPT-19 | Sum accepted net merchandise excluding pass-through freight, tax and unapplied advances. Record paid and outstanding separately. | invoices, payments, orders | pay.invoices:V | By organization and listed dimensions | Separate monetary columns by currency; display quantities in their base units. |
| RPT-20 | Count eligible reviews and show average plus sample size. Exclude moderated entries. | reviews, scores | rat.reviews:V | By organization and listed dimensions | Separate monetary columns by currency; display quantities in their base units. |
| RPT-21 | Divide explicitly acknowledged logical alerts by eligible logical alerts. Report transport outcomes separately. | notifications, deliveries | alt.notifications:V | By organization and listed dimensions | Separate monetary columns by currency; display quantities in their base units. |
| RPT-22 | Compare distinct forecast pools with open compatible demand per province and crop week. Keep measured and projected quantities separate. | reports, supply_pools, requests | gov.reports:V | By organization and listed dimensions | Separate monetary columns by currency; display quantities in their base units. |


# 21. Integration Requirements


### 21.1 Payment adapter

Use an approved Bakong KHQR partner such as ABA PayWay subject to onboarding. Generate an exact-amount intent with merchant, currency, transaction reference and expiry. Authenticate callbacks against the partner contract using the original payload, validate freshness and check the merchant, reference, amount, currency and final status. Confirm uncertain results by authenticated inquiry. Screenshots cannot authorize release.

Persist authenticated events before acknowledgement. Deduplicate event and transaction IDs. Expired or mismatched receipts go to an unapplied queue. Never recreate an expired hold from a late payment. Reconcile each business day against provider records. Direct funds to the contracted seller. KampuFarm provides no escrow service.


### 21.2 Telegram and mobile alerts

Validate signed Mini App launch data server-side, reject replay or data older than five minutes and bind the verified user by a single-use link. Require opt-in for saved crop alerts. Send a planning reminder seven days before the earliest forecast date and an independent ready notice only upon grower confirmation. Cancel superseded reminders. Show the crop, coarse location, period, units, listing status and a secure link. Acknowledging an alert records receipt only.

Retry transient failures after one, five and thirty minutes subject to partner limits. Store unresolved messages in the in-app inbox. Suppress revoked destinations and deduplicate per recipient, event, revision and channel. Never expose private trade terms in public groups.


### 21.3 Maps and dispatch

Use Google Maps for optional pin selection. Permit manual commune and landmark entry when unavailable. Publish commune-level locations. Release precise coordinates to assigned parties only after authorization and consent. Snapshot the agreed zone fee. Overlapping or missing zones require a quoted fee accepted before dispatch.


### 21.4 Partner acceptance

Require a sandbox demonstration of successful, duplicated, delayed, rejected and interrupted calls, credential rotation and outage recovery. Document exact provider endpoints, timeout budgets and callback verification details in the deployment register before enabling live credentials.


# 22. Acceptance Criteria

Use the linked requirements and representative fixtures. Record observed values, actor, time and evidence reference. A denied action passes only if business data remains unchanged and the denial is logged without restricted payloads.


### 22.1 Functional Acceptance Criteria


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
| AC-009 | Register each producing farm under a verified seller | FR-009; BR-FAR-01 | An approved producer can publish two farms with separate identities. |
| AC-010 | Expose only the approved public location | FR-010; BR-FAR-01 | Searching for mangoes returns a commune without the exact farm pin. |
| AC-011 | Maintain plot areas and unique local block codes | FR-011; BR-FAR-02 | The same farm cannot register plot P01 twice. |
| AC-012 | Retain historical crop links after plot retirement | FR-012; BR-FAR-02 | A retired plot cannot start a new season but prior deliveries remain traceable. |
| AC-013 | Validate farmer-supplied pickup coordinates and landmark | FR-013 | An invalid latitude is rejected before dispatch. |
| AC-014 | Reveal precise collection directions only to authorized parties | FR-014 | An unselected bidder cannot retrieve the pickup pin. |
| AC-015 | Constrain cooperative selling to signed scope and quantities | FR-015; BR-FAR-04 | A mango-only mandate cannot publish a rice offer. |

22.1 Functional Acceptance Criteria


| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-016 | Stop new commitments immediately upon revocation | FR-016; BR-FAR-04 | Existing signed agreements remain assigned for resolution. |
| AC-017 | Maintain bilingual product and variety definitions with base units | FR-017; BR-CRP-01 | Two mango varieties retain separate catalog IDs. |
| AC-018 | Preserve historical specifications when a variety is retired | FR-018; BR-CRP-01 | A prior sale retains its original grade labels. |
| AC-019 | Link each growing season to one source plot and variety | FR-019; BR-CRP-02 | An area of 3 ha fails against a 2 ha plot. |
| AC-020 | Block closure until harvest quantities and open commitments reconcile | FR-020; BR-CRP-02 | One unresolved promise prevents normal closure. |
| AC-021 | Record dated field progress with optional photo evidence | FR-021 | A flowering update records observation and submission time separately. |
| AC-022 | Append corrections with the original observation reference | FR-022 | A revised growth stage keeps the earlier entry. |
| AC-023 | Schedule grower reminders for forecast review and picking readiness | FR-023 | A review due 8 January appears in the responsible grower's agenda. |
| AC-024 | Stop repeated reminders when the task is complete | FR-024 | Completing the review suppresses the next pending reminder. |
| AC-025 | Publish a farmer-confirmed expected quantity and harvest window | FR-025; BR-HVT-01 | 10,000 kg at a 10% reserve exposes at most 9,000 kg for advance commitments. |
| AC-026 | Retain prior forecasts and identify changed delivery windows | FR-026; BR-HVT-01 | Moving 15 January to 22 January produces one dated revision notice. |
| AC-027 | Calculate shared availability across direct and cooperative listings | FR-027; BR-HVT-02 | 9,000 kg capacity less 2,000 kg committed leaves 7,000 kg available. |
| AC-028 | Freeze new commitments when revised capacity is insufficient | FR-028; BR-HVT-02 | A cap of 1,800 kg against 2,000 kg promised displays zero available and 200 kg at risk. |
| AC-029 | Flag affected agreements without reducing promised quantities unilaterally | FR-029 | A 200 kg deficit creates a review without changing the signed 2,000 kg. |
| AC-030 | Require buyer consent to reduced quantities or revised dates | FR-030 | An unsigned proposal cannot replace the accepted schedule. |
| AC-031 | Require a farmer action before announcing harvest readiness | FR-031; BR-HVT-04 | Reaching the forecast date alone creates no ready alert. |
| AC-032 | Notify affected buyers when readiness is withdrawn | FR-032; BR-HVT-04 | A withdrawal removes the ready badge and queues a correction. |
| AC-033 | Replace forecast capacity with final measured supply when picking closes | FR-033 | A 9000 kg forecast cap followed by 1800 kg final net yield gives 1800 kg total capacity. |

22.1 Functional Acceptance Criteria


| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-034 | Cancel obsolete reminders and publish one revision notice to each affected subscriber | FR-034 | A moved window cancels the prior pending reminder. |
| AC-035 | Publish quantity, minimum, grade, asking price and harvest window | FR-035; BR-MKT-01 | A buyer sees USD 0.50 per kg, minimum 500 kg and expected 15 January for L17. |
| AC-036 | Pause new orders without deleting confirmed commitments | FR-036; BR-MKT-01 | A paused listing cannot accept new holds. |
| AC-037 | Label each approved image with its observation date | FR-037; BR-MKT-02 | A December field photograph is not labeled as January harvested stock. |
| AC-038 | Remove rejected media from public delivery | FR-038; BR-MKT-02 | A revoked asset cannot be fetched through an old public reference. |
| AC-039 | Filter by crop, province, quantity, harvest dates, price, grade and fulfillment mode | FR-039 | A January mango search excludes February-only crops and rice. |
| AC-040 | Separate growing, harvest-ready and physically available supply | FR-040 | A ready-only search excludes unconfirmed estimates. |
| AC-041 | Save buyer criteria for harvest and price alerts | FR-041 | An eligible Banteay Meanchey offer matches a 500 kg mango watch. |
| AC-042 | Disable queued optional alerts when the buyer unsubscribes | FR-042 | The next optional dispatch is suppressed. |
| AC-043 | Hide exhausted supply from available results while preserving existing order access | FR-043 | A held final unit removes the listing from available results until release. |
| AC-044 | Allow a buyer to publish demand by quantity, grade and required date | FR-044; BR-SRC-01 | A wholesaler can request 2,000 kg for 15 January. |
| AC-045 | Close filled requests to new proposals | FR-045; BR-SRC-01 | A closed request rejects a further response. |
| AC-046 | Explain each listing match by product, coverage and timing | FR-046; BR-SRC-02 | A listing covering only half the requested quantity is marked partial. |
| AC-047 | Suppress dismissed recommendations without blocking direct search | FR-047; BR-SRC-02 | A dismissed farm remains accessible by explicit lookup. |
| AC-048 | Record dated market observations with source and comparable unit | FR-048 | A quote per crate without verified conversion is excluded from per-kg figures. |
| AC-049 | Require moderator review before including contributed prices | FR-049 | An unreviewed value cannot enter the published benchmark. |
| AC-050 | Calculate the median only over approved comparable observations | FR-050; BR-SRC-04 | USD 0.45, 0.50 and 0.60 per kg produce USD 0.50 per kg. |
| AC-051 | Show insufficient evidence or stale status explicitly | FR-051; BR-SRC-04 | Two observations below the proposed minimum of three show no benchmark. |

22.1 Functional Acceptance Criteria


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
| AC-061 | Reserve inventory atomically under the shared crop pool | FR-061; BR-RES-01 | Two requests for the final 500 kg yield only one successful hold. |
| AC-062 | Release an unconfirmed hold exactly once at timeout | FR-062; BR-RES-01 | A second expiry worker changes available quantity by zero. |
| AC-063 | Create one order from an active hold and frozen terms | FR-063; BR-RES-02 | Replaying O17 returns one order for 2,000 kg at USD 0.50. |
| AC-064 | Apply cancellation terms by order state and evidence | FR-064; BR-RES-02 | A paid order requires a reviewed deposit disposition before final cancellation. |
| AC-065 | Price lines using accepted base units and currency | FR-065 | 2,000 kg at USD 0.50 gives USD 1,000 provisional value. |
| AC-066 | Separate quantity amendments from the original purchase | FR-066 | An approved 1,800 kg revision keeps the original 2,000 kg record. |
| AC-067 | Match forward commitments to measured lots before selling surplus | FR-067; BR-RES-04 | A protected 1,800 kg obligation takes precedence over new spot stock. |
| AC-068 | Prevent a physical lot being assigned beyond its usable balance | FR-068; BR-RES-04 | A second allocation exceeding available kilograms is rejected. |
| AC-069 | Reject a simultaneous competing claim on the same remaining kilograms | FR-069 | Two claims for the last 500 kg across two channels create one hold. |

22.1 Functional Acceptance Criteria


| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-070 | Freeze variety, grade, unit, tolerance, price, location and remedy terms for review | FR-070; BR-AGR-01 | The contract records USD 1,000 expected value and USD 200 deposit at 20%. |
| AC-071 | Require both parties to accept the same digest before activation | FR-071; BR-AGR-01 | Acceptance of different versions leaves the agreement pending. |
| AC-072 | Preserve actor, party, revision, language and time of acceptance | FR-072; BR-AGR-02 | Two actions from one party cannot replace the other party's consent. |
| AC-073 | Route post-activation withdrawal to formal cancellation review | FR-073; BR-AGR-02 | An attempted withdrawal leaves the active record intact. |
| AC-074 | Identify changed fields and effects on delivery and money | FR-074; BR-AGR-03 | A 200 kg reduction displays a USD 100 provisional decrease. |
| AC-075 | Apply revisions only after both authorized parties agree | FR-075; BR-AGR-03 | One approval leaves the original quantity effective. |
| AC-076 | Allow a signed agreement to be fulfilled in installments | FR-076 | Two deliveries of 1,000 kg cover 2,000 kg without duplicate commitments. |
| AC-077 | Block installment totals exceeding the latest approved quantity | FR-077 | A third 100 kg installment fails unless the contract is revised. |
| AC-078 | Retain the original obligation until both parties accept the identical revision | FR-078 | One signature leaves the original 2000 kg unchanged. |
| AC-079 | Assign unique lot codes to actual picked produce | FR-079; BR-LOT-01 | Two lots picked on the same day retain separate QR references. |
| AC-080 | Release measured usable supply only after reconciliation | FR-080; BR-LOT-01 | Unallocated kilograms from active forward obligations cannot reappear as spot supply. |
| AC-081 | Subtract tare in a common base unit and reject nonpositive net | FR-081; BR-LOT-02 | 1,850 kg gross less 50 kg tare yields 1,800 kg net. |
| AC-082 | Correct readings through a linked revision | FR-082; BR-LOT-02 | Changing tare creates a new reading with the original retained. |
| AC-083 | Maintain an immutable physical quantity ledger per lot | FR-083 | 1,800 kg received and 1,700 kg accepted leave 100 kg in disputed custody until disposition. |
| AC-084 | Reject duplicate stock effects on retry | FR-084 | Replaying dispatch does not subtract the load twice. |
| AC-085 | Conserve mass when splitting a lot into tagged consignments | FR-085 | 1,200 kg and 600 kg consume exactly 1,800 kg from the source. |
| AC-086 | Trace a consumer package to its farm and source season | FR-086 | An authorized lookup follows child, parent, season and farm without revealing private contacts. |
| AC-087 | Prevent child lot quantities exceeding the unallocated parent weight | FR-087 | Splitting 1800 kg into 1000 and 850 kg fails atomically. |

22.1 Functional Acceptance Criteria


| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-088 | Use the contract grade scheme and named inspector on each inspection | FR-088; BR-QLT-01 | A later change to a grade template cannot alter the agreed standard. |
| AC-089 | Capture observation evidence before issuing a decision | FR-089; BR-QLT-01 | A required but missing finding blocks sign-off. |
| AC-090 | Record measured or observed findings per agreed criterion | FR-090; BR-QLT-02 | A size objection refers to its specific contract criterion. |
| AC-091 | Retain both versions of a corrected observation | FR-091; BR-QLT-02 | Reviewers can distinguish the original finding and the correction. |
| AC-092 | Require accepted, rejected and pending quantities to reconcile to presented net | FR-092; BR-QLT-03 | 1,700 kg accepted plus 100 kg rejected reconciles to 1,800 kg. |
| AC-093 | Prevent final billing of unresolved quantities | FR-093; BR-QLT-03 | 100 kg pending contributes zero final payable quantity. |
| AC-094 | Track objections and isolate disputed goods and money | FR-094 | A 100 kg grade dispute at USD 0.50 places USD 50 under review. |
| AC-095 | Require a documented independent resolution before releasing held amounts | FR-095 | A declined 100 kg portion retains a return or disposal record. |
| AC-096 | Support buyer pickup, farmer delivery and third-party transport | FR-096; BR-LOG-01 | Pickup has zero automatically added freight in the pilot. |
| AC-097 | Dispatch only allocated lots with a confirmed collection window | FR-097; BR-LOG-01 | An unmapped shipment cannot leave the farm. |
| AC-098 | Validate scanned lot and quantity against the shipment manifest | FR-098; BR-LOG-02 | Scanning a lot from a different seller fails. |
| AC-099 | Prevent one allocation from being loaded twice | FR-099; BR-LOG-02 | A repeated scan adds zero kilograms. |
| AC-100 | Record named custody changes at pickup and arrival | FR-100 | An unconfirmed arrival leaves the carrier responsible. |
| AC-101 | Confirm receipt separately from quality acceptance | FR-101 | A signed arrival does not automatically accept all produce. |
| AC-102 | Capture delivery proof or a documented failed attempt | FR-102 | An unavailable receiver leaves the shipment pending redelivery. |
| AC-103 | Verify recipient authority before final delivery status | FR-103 | A forwarded pickup reference alone cannot release cargo. |
| AC-104 | Generate a dynamic KHQR request for the exact approved deposit or balance | FR-104; BR-PAY-01 | The initial H17 deposit request is USD 200, separate from final settlement. |
| AC-105 | Reconcile an expired intent before creating a new payable attempt | FR-105; BR-PAY-01 | A late verified transfer enters review without restoring sold capacity. |

22.1 Functional Acceptance Criteria


| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-106 | Apply only verified transfers or authorized cash receipts | FR-106; BR-PAY-02 | A screenshot cannot confirm a deposit. |
| AC-107 | Deduplicate by provider, receiver and transfer reference | FR-107; BR-PAY-02 | Two matching notifications post one USD 200 receipt. |
| AC-108 | Invoice accepted quantities plus agreed fees less available deposit | FR-108; BR-PAY-03 | 1,700 kg at USD 0.50 plus USD 30 freight less USD 200 yields USD 680 due. |
| AC-109 | Preserve issued documents through linked adjustments | FR-109; BR-PAY-03 | A completed invoice cannot be overwritten. |
| AC-110 | Limit refunds to independently approved remaining balances | FR-110; BR-PAY-04 | A USD 201 refund on a USD 200 deposit fails. |
| AC-111 | Reconcile uncertain payouts before retrying | FR-111; BR-PAY-04 | Duplicate payout confirmation leaves one refund. |
| AC-112 | Apply advances only once to accepted quantities and agreed charges | FR-112 | USD 850 plus USD 30 less USD 200 produces USD 680 receivable. |
| AC-113 | Allow reciprocal reviews only after a completed trade | FR-113; BR-RAT-01 | One buyer can rate a completed order once from one to five stars. |
| AC-114 | Keep removed review evidence outside the public profile | FR-114; BR-RAT-01 | A hidden review ceases to affect the displayed score. |
| AC-115 | Compute ratings only from eligible reviews | FR-115; BR-RAT-02 | Scores 5, 4 and 3 produce 4.00 from three ratings. |
| AC-116 | Distinguish an unrated account from a zero score | FR-116; BR-RAT-02 | A new seller shows no ratings yet. |
| AC-117 | Accept reports of false availability, identity abuse or misleading prices | FR-117 | A report receives a private case number and named reviewer. |
| AC-118 | Record action and outcome before closing a report | FR-118 | An empty decision cannot close a case. |
| AC-119 | Accept an appeal against a marketplace restriction | FR-119 | The affected party can see the decision and permitted review channel. |
| AC-120 | Require a reviewer independent from the initial decision | FR-120 | The original case owner cannot decide the appeal. |
| AC-121 | Link an authorized Telegram chat or in-app inbox by explicit consent | FR-121; BR-ALT-01 | Linking a buyer account never binds a different person's chat. |
| AC-122 | Stop optional sends after withdrawal | FR-122; BR-ALT-01 | Queued harvest promotions are suppressed on revocation. |
| AC-123 | Notify eligible buyers of a harvest window, date change or farmer readiness | FR-123; BR-ALT-02 | A seven-day reminder and a ready event have different identities. |

22.1 Functional Acceptance Criteria


| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-124 | Record acknowledgment separately from message delivery | FR-124; BR-ALT-02 | Telegram acceptance alone never acknowledges a buyer's decision. |
| AC-125 | Use durable retries for transient notification failures | FR-125; BR-ALT-03 | An outage preserves the buyer inbox and does not cancel the order. |
| AC-126 | Suppress stale sends when a newer revision supersedes the message | FR-126; BR-ALT-03 | An old 15 January reminder is suppressed after a verified move to 22 January. |
| AC-127 | Issue short-lived action links scoped to a trade participant | FR-127 | An unrelated account cannot open private contract terms. |
| AC-128 | Recheck duties on every chat-initiated command | FR-128 | A revoked cooperative agent cannot accept an old offer from Telegram. |
| AC-129 | Separate message receipt from signature and reservation | FR-129 | An acknowledged notice creates neither a hold nor a signature. |
| AC-130 | Distinguish forecast, committed, measured, accepted and paid quantities in reports | FR-130; BR-GOV-01 | The reference trade shows 2,000 kg original, 1,800 kg measured and 1,700 kg accepted. |
| AC-131 | Limit exports to authorized organizations and fields | FR-131; BR-GOV-01 | A public demand report excludes exact farm pins and private buyer contacts. |
| AC-132 | Record each restricted approval and override without storing raw credentials | FR-132; BR-GOV-02 | A capacity correction records actor, justification and previous reference. |
| AC-133 | Prevent operational deletion of financial evidence | FR-133; BR-GOV-02 | An administrator cannot erase posted transfer records. |
| AC-134 | Authenticate and deduplicate partner events before changing trade state | FR-134 | An unverified bank event creates no receipt. |
| AC-135 | Detect payload conflicts under the same event key | FR-135 | A reused event with a different amount opens an exception. |
| AC-136 | Produce private Khmer-compatible CSV and PDF exports with reproducible cutoffs | FR-136 | Exported totals match the saved report for the selected business date. |
| AC-137 | Recheck authority and expiry on retrieval | FR-137 | A revoked export cannot be downloaded with its previous link. |


### 22.2 Non-Functional and Security Acceptance Criteria


| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
| AC-NFR-01 | Performance: Concurrent users | NFR-01 | Proposed pilot with 500 buyers, 150 growers and 50 operational sessions for 30 minutes. Unexpected server errors below 0.5%. Verified by: Load test (k6/Locust) on the reference dataset; results recorded per endpoint. |

22.2 Non-Functional and Security Acceptance Criteria


| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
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

22.2 Non-Functional and Security Acceptance Criteria


| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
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

22.2 Non-Functional and Security Acceptance Criteria


| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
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

22.2 Non-Functional and Security Acceptance Criteria


| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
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

22.2 Non-Functional and Security Acceptance Criteria


| AC ID | Capability | Traces To | Measurable Acceptance Criterion |
|---|---|---|---|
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


# 23. Test Scenarios (Given-When-Then)

Run the scenarios with isolated fixtures unless a sequence is explicitly identified. Verify user-visible state, stored quantities, journal totals and duplicate-event behavior. These are planned tests. Execution evidence belongs to the release record.

In addition to the scenarios below, every acceptance criterion in Section 22 is executed as an acceptance test case with ID AT-NNN equal to its AC number (e.g. AT-045 verifies AC-045 and FR-045); the traceability matrix lists both.


### 23.1 Marketplace access

TS-001 — Verify a phone or linked Telegram identity before permitting trade (Positive; traces: FR-001; BR-IAM-01)

GIVEN the platform administrator is assigned to BM01 and the relevant users records are in scope,

WHEN the user attempts to verify a phone or linked Telegram identity before permitting trade,

THEN Two retries for the same verified subject return one account.

TS-002 — Distinguish household farmers, cooperatives, individuals and business buyers (Positive; traces: FR-003; BR-IAM-02)

GIVEN the platform administrator is assigned to BM01 and the relevant organizations records are in scope,

WHEN the user attempts to distinguish household farmers, cooperatives, individuals and business buyers,

THEN An individual buyer can create a personal order without a company account.

TS-003 — Scope staff duties to the organization currently selected (Negative; traces: FR-005; no rule)

GIVEN the platform administrator is assigned to BM01 and the relevant memberships records are in scope,

WHEN the user attempts to scope staff duties to the organization currently selected,

THEN A company employee cannot approve another buyer's orders.

TS-004 — Keep identity evidence private throughout review (Positive; traces: FR-007; no rule)

GIVEN the platform administrator is assigned to BM01 and the relevant verifications records are in scope,

WHEN the user attempts to keep identity evidence private throughout review,

THEN A public farm profile never contains the uploaded document.


### 23.2 Farms and cooperative mandates

TS-005 — Register each producing farm under a verified seller (Positive; traces: FR-009; BR-FAR-01)

GIVEN the farmer is assigned to BM01 and the relevant farms records are in scope,

WHEN the user attempts to register each producing farm under a verified seller,

THEN An approved producer can publish two farms with separate identities.

TS-006 — Maintain plot areas and unique local block codes (Negative; traces: FR-011; BR-FAR-02)

GIVEN the farmer is assigned to BM01 and the relevant plots records are in scope,

WHEN the user attempts to maintain plot areas and unique local block codes,

THEN The same farm cannot register plot P01 twice.

TS-007 — Validate farmer-supplied pickup coordinates and landmark (Negative; traces: FR-013; no rule)

GIVEN the farmer is assigned to BM01 and the relevant locations records are in scope,

WHEN the user attempts to validate farmer-supplied pickup coordinates and landmark,

THEN An invalid latitude is rejected before dispatch.

TS-008 — Constrain cooperative selling to signed scope and quantities (Negative; traces: FR-015; BR-FAR-04)

GIVEN the farmer is assigned to BM01 and the relevant mandates records are in scope,

WHEN the user attempts to constrain cooperative selling to signed scope and quantities,

THEN A mango-only mandate cannot publish a rice offer.


### 23.3 Crop seasons and field updates

TS-009 — Maintain bilingual product and variety definitions with base units (Positive; traces: FR-017; BR-CRP-01)

GIVEN the farmer is assigned to BM01 and the relevant crops records are in scope,

WHEN the user attempts to maintain bilingual product and variety definitions with base units,

THEN Two mango varieties retain separate catalog IDs.

TS-010 — Link each growing season to one source plot and variety (Negative; traces: FR-019; BR-CRP-02)

GIVEN the farmer is assigned to BM01 and the relevant seasons records are in scope,

WHEN the user attempts to link each growing season to one source plot and variety,

THEN An area of 3 ha fails against a 2 ha plot.

TS-011 — Record dated field progress with optional photo evidence (Positive; traces: FR-021; no rule)

GIVEN the farmer is assigned to BM01 and the relevant observations records are in scope,

WHEN the user attempts to record dated field progress with optional photo evidence,

THEN A flowering update records observation and submission time separately.

TS-012 — Schedule grower reminders for forecast review and picking readiness (Positive; traces: FR-023; no rule)

GIVEN the farmer is assigned to BM01 and the relevant milestones records are in scope,

WHEN the user attempts to schedule grower reminders for forecast review and picking readiness,

THEN A review due 8 January appears in the responsible grower's agenda.


### 23.4 Harvest forecasting and capacity

TS-013 — Publish a farmer-confirmed expected quantity and harvest window (Positive; traces: FR-025; BR-HVT-01)

GIVEN the farmer is assigned to BM01 and the relevant forecasts records are in scope,

WHEN the user attempts to publish a farmer-confirmed expected quantity and harvest window,

THEN 10,000 kg at a 10% reserve exposes at most 9,000 kg for advance commitments.

TS-014 — Calculate shared availability across direct and cooperative listings (Positive; traces: FR-027, FR-033; BR-HVT-02)

GIVEN the farmer is assigned to BM01 and the relevant supply pools records are in scope,

WHEN the user attempts to calculate shared availability across direct and cooperative listings,

THEN 9,000 kg capacity less 2,000 kg committed leaves 7,000 kg available.

TS-015 — Flag affected agreements without reducing promised quantities unilaterally (Positive; traces: FR-029; no rule)

GIVEN the farmer is assigned to BM01 and the relevant shortfalls records are in scope,

WHEN the user attempts to flag affected agreements without reducing promised quantities unilaterally,

THEN A 200 kg deficit creates a review without changing the signed 2,000 kg.

TS-016 — Require a farmer action before announcing harvest readiness (Positive; traces: FR-031; BR-HVT-04)

GIVEN the farmer is assigned to BM01 and the relevant readiness records are in scope,

WHEN the user attempts to require a farmer action before announcing harvest readiness,

THEN Reaching the forecast date alone creates no ready alert.


### 23.5 Produce listings and discovery

TS-017 — Publish quantity, minimum, grade, asking price and harvest window (Calculation; traces: FR-035, FR-043; BR-MKT-01)

GIVEN the farmer is assigned to BM01 and the relevant listings records are in scope,

WHEN the user attempts to publish quantity, minimum, grade, asking price and harvest window,

THEN A buyer sees USD 0.50 per kg, minimum 500 kg and expected 15 January for L17.

TS-018 — Label each approved image with its observation date (Positive; traces: FR-037; BR-MKT-02)

GIVEN the farmer is assigned to BM01 and the relevant listing media records are in scope,

WHEN the user attempts to label each approved image with its observation date,

THEN A December field photograph is not labeled as January harvested stock.

TS-019 — Filter by crop, province, quantity, harvest dates, price, grade and fulfillment mode (Positive; traces: FR-039; no rule)

GIVEN the farmer is assigned to BM01 and the relevant searches records are in scope,

WHEN the user attempts to filter by crop, province, quantity, harvest dates, price, grade and fulfillment mode,

THEN A January mango search excludes February-only crops and rice.

TS-020 — Save buyer criteria for harvest and price alerts (Positive; traces: FR-041; no rule)

GIVEN the farmer is assigned to BM01 and the relevant watchlists records are in scope,

WHEN the user attempts to save buyer criteria for harvest and price alerts,

THEN An eligible Banteay Meanchey offer matches a 500 kg mango watch.


### 23.6 Buyer demand and market prices

TS-021 — Allow a buyer to publish demand by quantity, grade and required date (Positive; traces: FR-044; BR-SRC-01)

GIVEN the buyer is assigned to BM01 and the relevant requests records are in scope,

WHEN the user attempts to allow a buyer to publish demand by quantity, grade and required date,

THEN A wholesaler can request 2,000 kg for 15 January.

TS-022 — Explain each listing match by product, coverage and timing (Positive; traces: FR-046; BR-SRC-02)

GIVEN the buyer is assigned to BM01 and the relevant matches records are in scope,

WHEN the user attempts to explain each listing match by product, coverage and timing,

THEN A listing covering only half the requested quantity is marked partial.

TS-023 — Record dated market observations with source and comparable unit (Positive; traces: FR-048; no rule)

GIVEN the buyer is assigned to BM01 and the relevant price samples records are in scope,

WHEN the user attempts to record dated market observations with source and comparable unit,

THEN A quote per crate without verified conversion is excluded from per-kg figures.

TS-024 — Calculate the median only over approved comparable observations (Calculation; traces: FR-050; BR-SRC-04)

GIVEN the buyer is assigned to BM01 and the relevant price bulletins records are in scope,

WHEN the user attempts to calculate the median only over approved comparable observations,

THEN USD 0.45, 0.50 and 0.60 per kg produce USD 0.50 per kg.


### 23.7 Offers and competitive bidding

TS-025 — Validate proposed price, minimum quantity and expiry (Negative; traces: FR-052; BR-NEG-01)

GIVEN the buyer is assigned to BM01 and the relevant offers records are in scope,

WHEN the user attempts to validate proposed price, minimum quantity and expiry,

THEN A 400 kg offer fails a 500 kg minimum.

TS-026 — Preserve each counteroffer as a new immutable revision (Calculation; traces: FR-054; BR-NEG-02)

GIVEN the buyer is assigned to BM01 and the relevant counters records are in scope,

WHEN the user attempts to preserve each counteroffer as a new immutable revision,

THEN A USD 0.48 counter keeps the initial USD 0.45 offer visible to both parties.

TS-027 — Declare a fixed auction closing instant and ranking policy before opening (Positive; traces: FR-056; no rule)

GIVEN the buyer is assigned to BM01 and the relevant auctions records are in scope,

WHEN the user attempts to declare a fixed auction closing instant and ranking policy before opening,

THEN Bids submitted exactly at the closing instant are refused.

TS-028 — Keep competing bidder identities and private offers confidential (Negative; traces: FR-058; BR-NEG-04)

GIVEN the buyer is assigned to BM01 and the relevant bids records are in scope,

WHEN the user attempts to keep competing bidder identities and private offers confidential,

THEN A bidder cannot view another company's confidential bid.


### 23.8 Advance reservations and orders

TS-029 — Reserve inventory atomically under the shared crop pool (Positive; traces: FR-061, FR-069; BR-RES-01)

GIVEN the buyer is assigned to BM01 and the relevant reservations records are in scope,

WHEN the user attempts to reserve inventory atomically under the shared crop pool,

THEN Two requests for the final 500 kg yield only one successful hold.

TS-030 — Create one order from an active hold and frozen terms (Calculation; traces: FR-063; BR-RES-02)

GIVEN the buyer is assigned to BM01 and the relevant orders records are in scope,

WHEN the user attempts to create one order from an active hold and frozen terms,

THEN Replaying O17 returns one order for 2,000 kg at USD 0.50.

TS-031 — Price lines using accepted base units and currency (Calculation; traces: FR-065; no rule)

GIVEN the buyer is assigned to BM01 and the relevant order lines records are in scope,

WHEN the user attempts to price lines using accepted base units and currency,

THEN 2,000 kg at USD 0.50 gives USD 1,000 provisional value.

TS-032 — Match forward commitments to measured lots before selling surplus (Positive; traces: FR-067; BR-RES-04)

GIVEN the buyer is assigned to BM01 and the relevant allocations records are in scope,

WHEN the user attempts to match forward commitments to measured lots before selling surplus,

THEN A protected 1,800 kg obligation takes precedence over new spot stock.


### 23.9 Farm purchase agreements

TS-033 — Freeze variety, grade, unit, tolerance, price, location and remedy terms for review (Calculation; traces: FR-070; BR-AGR-01)

GIVEN the farmer is assigned to BM01 and the relevant agreements records are in scope,

WHEN the user attempts to freeze variety, grade, unit, tolerance, price, location and remedy terms for review,

THEN The contract records USD 1,000 expected value and USD 200 deposit at 20%.

TS-034 — Preserve actor, party, revision, language and time of acceptance (Negative; traces: FR-072; BR-AGR-02)

GIVEN the farmer is assigned to BM01 and the relevant acceptances records are in scope,

WHEN the user attempts to preserve actor, party, revision, language and time of acceptance,

THEN Two actions from one party cannot replace the other party's consent.

TS-035 — Identify changed fields and effects on delivery and money (Calculation; traces: FR-074; BR-AGR-03)

GIVEN the farmer is assigned to BM01 and the relevant amendments records are in scope,

WHEN the user attempts to identify changed fields and effects on delivery and money,

THEN A 200 kg reduction displays a USD 100 provisional decrease.

TS-036 — Allow a signed agreement to be fulfilled in installments (Positive; traces: FR-076; no rule)

GIVEN the farmer is assigned to BM01 and the relevant schedules records are in scope,

WHEN the user attempts to allow a signed agreement to be fulfilled in installments,

THEN Two deliveries of 1,000 kg cover 2,000 kg without duplicate commitments.


### 23.10 Harvest lots and traceability

TS-037 — Assign unique lot codes to actual picked produce (Positive; traces: FR-079; BR-LOT-01)

GIVEN the farmer is assigned to BM01 and the relevant lots records are in scope,

WHEN the user attempts to assign unique lot codes to actual picked produce,

THEN Two lots picked on the same day retain separate QR references.

TS-038 — Subtract tare in a common base unit and reject nonpositive net (Positive; traces: FR-081; BR-LOT-02)

GIVEN the farmer is assigned to BM01 and the relevant weighings records are in scope,

WHEN the user attempts to subtract tare in a common base unit and reject nonpositive net,

THEN 1,850 kg gross less 50 kg tare yields 1,800 kg net.

TS-039 — Maintain an immutable physical quantity ledger per lot (Positive; traces: FR-083; no rule)

GIVEN the farmer is assigned to BM01 and the relevant movements records are in scope,

WHEN the user attempts to maintain an immutable physical quantity ledger per lot,

THEN 1,800 kg received and 1,700 kg accepted leave 100 kg in disputed custody until disposition.

TS-040 — Conserve mass when splitting a lot into tagged consignments (Positive; traces: FR-085, FR-087; no rule)

GIVEN the farmer is assigned to BM01 and the relevant lot links records are in scope,

WHEN the user attempts to conserve mass when splitting a lot into tagged consignments,

THEN 1,200 kg and 600 kg consume exactly 1,800 kg from the source.


### 23.11 Grading and quantity acceptance

TS-041 — Use the contract grade scheme and named inspector on each inspection (Negative; traces: FR-088; BR-QLT-01)

GIVEN the quality inspector is assigned to BM01 and the relevant inspections records are in scope,

WHEN the user attempts to use the contract grade scheme and named inspector on each inspection,

THEN A later change to a grade template cannot alter the agreed standard.

TS-042 — Record measured or observed findings per agreed criterion (Positive; traces: FR-090; BR-QLT-02)

GIVEN the quality inspector is assigned to BM01 and the relevant findings records are in scope,

WHEN the user attempts to record measured or observed findings per agreed criterion,

THEN A size objection refers to its specific contract criterion.

TS-043 — Require accepted, rejected and pending quantities to reconcile to presented net (Negative; traces: FR-092; BR-QLT-03)

GIVEN the quality inspector is assigned to BM01 and the relevant decisions records are in scope,

WHEN the user attempts to require accepted, rejected and pending quantities to reconcile to presented net,

THEN 1,700 kg accepted plus 100 kg rejected reconciles to 1,800 kg.

TS-044 — Track objections and isolate disputed goods and money (Calculation; traces: FR-094; no rule)

GIVEN the quality inspector is assigned to BM01 and the relevant disputes records are in scope,

WHEN the user attempts to track objections and isolate disputed goods and money,

THEN A 100 kg grade dispute at USD 0.50 places USD 50 under review.


### 23.12 Collection and delivery

TS-045 — Support buyer pickup, farmer delivery and third-party transport (Negative; traces: FR-096; BR-LOG-01)

GIVEN the dispatcher is assigned to BM01 and the relevant shipments records are in scope,

WHEN the user attempts to support buyer pickup, farmer delivery and third-party transport,

THEN Pickup has zero automatically added freight in the pilot.

TS-046 — Validate scanned lot and quantity against the shipment manifest (Negative; traces: FR-098; BR-LOG-02)

GIVEN the dispatcher is assigned to BM01 and the relevant cargo records are in scope,

WHEN the user attempts to validate scanned lot and quantity against the shipment manifest,

THEN Scanning a lot from a different seller fails.

TS-047 — Record named custody changes at pickup and arrival (Positive; traces: FR-100; no rule)

GIVEN the dispatcher is assigned to BM01 and the relevant handoffs records are in scope,

WHEN the user attempts to record named custody changes at pickup and arrival,

THEN An unconfirmed arrival leaves the carrier responsible.

TS-048 — Capture delivery proof or a documented failed attempt (Positive; traces: FR-102; no rule)

GIVEN the dispatcher is assigned to BM01 and the relevant proofs records are in scope,

WHEN the user attempts to capture delivery proof or a documented failed attempt,

THEN An unavailable receiver leaves the shipment pending redelivery.


### 23.13 Deposits and final settlement

TS-049 — Generate a dynamic KHQR request for the exact approved deposit or balance (Calculation; traces: FR-104; BR-PAY-01)

GIVEN the finance officer is assigned to BM01 and the relevant intents records are in scope,

WHEN the user attempts to generate a dynamic KHQR request for the exact approved deposit or balance,

THEN The initial H17 deposit request is USD 200, separate from final settlement.

TS-050 — Apply only verified transfers or authorized cash receipts (Negative; traces: FR-106; BR-PAY-02)

GIVEN the finance officer is assigned to BM01 and the relevant payments records are in scope,

WHEN the user attempts to apply only verified transfers or authorized cash receipts,

THEN A screenshot cannot confirm a deposit.

TS-051 — Invoice accepted quantities plus agreed fees less available deposit (Calculation; traces: FR-108, FR-112; BR-PAY-03)

GIVEN the finance officer is assigned to BM01 and the relevant invoices records are in scope,

WHEN the user attempts to invoice accepted quantities plus agreed fees less available deposit,

THEN 1,700 kg at USD 0.50 plus USD 30 freight less USD 200 yields USD 680 due.

TS-052 — Limit refunds to independently approved remaining balances (Calculation; traces: FR-110; BR-PAY-04)

GIVEN the finance officer is assigned to BM01 and the relevant refunds records are in scope,

WHEN the user attempts to limit refunds to independently approved remaining balances,

THEN A USD 201 refund on a USD 200 deposit fails.


### 23.14 Reputation and case management

TS-053 — Allow reciprocal reviews only after a completed trade (Positive; traces: FR-113; BR-RAT-01)

GIVEN the marketplace moderator is assigned to BM01 and the relevant reviews records are in scope,

WHEN the user attempts to allow reciprocal reviews only after a completed trade,

THEN One buyer can rate a completed order once from one to five stars.

TS-054 — Compute ratings only from eligible reviews (Positive; traces: FR-115; BR-RAT-02)

GIVEN the marketplace moderator is assigned to BM01 and the relevant scores records are in scope,

WHEN the user attempts to compute ratings only from eligible reviews,

THEN Scores 5, 4 and 3 produce 4.00 from three ratings.

TS-055 — Accept reports of false availability, identity abuse or misleading prices (Positive; traces: FR-117; no rule)

GIVEN the marketplace moderator is assigned to BM01 and the relevant complaints records are in scope,

WHEN the user attempts to accept reports of false availability, identity abuse or misleading prices,

THEN A report receives a private case number and named reviewer.

TS-056 — Accept an appeal against a marketplace restriction (Positive; traces: FR-119; no rule)

GIVEN the marketplace moderator is assigned to BM01 and the relevant appeals records are in scope,

WHEN the user attempts to accept an appeal against a marketplace restriction,

THEN The affected party can see the decision and permitted review channel.


### 23.15 Harvest alerts and Telegram

TS-057 — Link an authorized Telegram chat or in-app inbox by explicit consent (Positive; traces: FR-121; BR-ALT-01)

GIVEN the buyer is assigned to BM01 and the relevant subscriptions records are in scope,

WHEN the user attempts to link an authorized Telegram chat or in-app inbox by explicit consent,

THEN Linking a buyer account never binds a different person's chat.

TS-058 — Notify eligible buyers of a harvest window, date change or farmer readiness (Positive; traces: FR-123; BR-ALT-02)

GIVEN the buyer is assigned to BM01 and the relevant notifications records are in scope,

WHEN the user attempts to notify eligible buyers of a harvest window, date change or farmer readiness,

THEN A seven-day reminder and a ready event have different identities.

TS-059 — Use durable retries for transient notification failures (Positive; traces: FR-125; BR-ALT-03)

GIVEN the buyer is assigned to BM01 and the relevant deliveries records are in scope,

WHEN the user attempts to use durable retries for transient notification failures,

THEN An outage preserves the buyer inbox and does not cancel the order.

TS-060 — Issue short-lived action links scoped to a trade participant (Negative; traces: FR-127; no rule)

GIVEN the buyer is assigned to BM01 and the relevant chat links records are in scope,

WHEN the user attempts to issue short-lived action links scoped to a trade participant,

THEN An unrelated account cannot open private contract terms.


### 23.16 Analytics and governance

TS-061 — Distinguish forecast, committed, measured, accepted and paid quantities in reports (Positive; traces: FR-130; BR-GOV-01)

GIVEN the marketplace auditor is assigned to BM01 and the relevant reports records are in scope,

WHEN the user attempts to distinguish forecast, committed, measured, accepted and paid quantities in reports,

THEN The reference trade shows 2,000 kg original, 1,800 kg measured and 1,700 kg accepted.

TS-062 — Record each restricted approval and override without storing raw credentials (Positive; traces: FR-132; BR-GOV-02)

GIVEN the marketplace auditor is assigned to BM01 and the relevant audits records are in scope,

WHEN the user attempts to record each restricted approval and override without storing raw credentials,

THEN A capacity correction records actor, justification and previous reference.

TS-063 — Authenticate and deduplicate partner events before changing trade state (Positive; traces: FR-134; no rule)

GIVEN the marketplace auditor is assigned to BM01 and the relevant events records are in scope,

WHEN the user attempts to authenticate and deduplicate partner events before changing trade state,

THEN An unverified bank event creates no receipt.

TS-064 — Produce private Khmer-compatible CSV and PDF exports with reproducible cutoffs (Positive; traces: FR-136; no rule)

GIVEN the marketplace auditor is assigned to BM01 and the relevant exports records are in scope,

WHEN the user attempts to produce private Khmer-compatible CSV and PDF exports with reproducible cutoffs,

THEN Exported totals match the saved report for the selected business date.


### 23.17 Cross-module acceptance

TS-065 — Cooperative double listing (Concurrency; traces: FR-027, FR-033, FR-061, FR-069; no rule)

GIVEN the direct and delegated listings share 500 kg remaining,

WHEN both buyers reserve 500 kg simultaneously,

THEN one succeeds and availability becomes zero.

TS-066 — Minimum boundary (Edge; traces: FR-035, FR-043, FR-061, FR-069; no rule)

GIVEN minimum 500 kg and step 50 kg,

WHEN a buyer requests 525 kg,

THEN the quantity fails the step rule.

TS-067 — Revoked mandate (Security; traces: FR-015, FR-052; no rule)

GIVEN a cooperative mandate expires before acceptance,

WHEN the agent submits an old action link,

THEN no new hold or agreement is created.

TS-068 — Private location (Privacy; traces: FR-009, FR-013; no rule)

GIVEN a farm is publicly searchable,

WHEN an unrelated buyer requests collection coordinates,

THEN only the approved area is returned.

TS-069 — Delayed harvest (Recovery; traces: FR-025, FR-123; no rule)

GIVEN 15 January was the projected date,

WHEN a revised forecast moves it to 22 January,

THEN the older pending reminder is suppressed and one change event is queued.

TS-070 — No auto readiness (Negative; traces: FR-025, FR-031; no rule)

GIVEN the first forecast date has passed,

WHEN the grower makes no confirmation,

THEN the system requests an update and leaves readiness unconfirmed.

TS-071 — Benchmark isolation (Calculation; traces: FR-048, FR-050; no rule)

GIVEN three comparable prices and one crate quote lack a shared conversion for the crate,

WHEN the daily report runs,

THEN only USD 0.45, 0.50 and 0.60 per kg enter the USD 0.50 median.

TS-072 — Bid closing boundary (Edge; traces: FR-056, FR-058; no rule)

GIVEN an auction closes at 14:00,

WHEN the server receives a bid at exactly 14:00,

THEN the bid is excluded from award ranking.

TS-073 — Stale counter (Negative; traces: FR-052, FR-054; no rule)

GIVEN a new counter supersedes the first one,

WHEN the first counter is accepted from a stale device,

THEN the latest terms are shown without a reservation.

TS-074 — Lowered capacity (Calculation; traces: FR-025, FR-029; no rule)

GIVEN 2,000 kg committed and the revised cap is 1,800 kg,

WHEN the farmer publishes a revision,

THEN 200 kg is marked at risk and ATP is zero.

TS-075 — Amendment refused (Negative; traces: FR-070, FR-074; no rule)

GIVEN the buyer refuses 1,800 kg,

WHEN the grower requests the original to be replaced,

THEN 2,000 kg remains the effective promise pending resolution.

TS-076 — Late deposit (Recovery; traces: FR-061, FR-069, FR-104, FR-106; no rule)

GIVEN the hold expired and was reassigned,

WHEN the earlier deposit verifies,

THEN funds enter a case and the new reservation remains.

TS-077 — Duplicate deposit (Concurrency; traces: FR-106, FR-134; no rule)

GIVEN USD 200 already confirmed,

WHEN the partner retries its event,

THEN no second advance is recorded.

TS-078 — Forecast conversion (Calculation; traces: FR-027, FR-033, FR-067, FR-079; no rule)

GIVEN 1,800 kg is harvested against a revised 1,800 kg promise,

WHEN stock switches to physical supply,

THEN new spot availability is zero.

TS-079 — Split mass (Calculation; traces: FR-079, FR-085, FR-087; no rule)

GIVEN the parent is 1,800 kg,

WHEN 1,200 kg and 600 kg are assigned to children,

THEN the parent offers no remaining free mass.

TS-080 — Duplicate lot receipt (Recovery; traces: FR-079, FR-083; no rule)

GIVEN a scale confirmation response was lost,

WHEN the operator retries with the same key,

THEN one lot and one physical receipt remain.

TS-081 — Invalid tare (Negative; traces: FR-079, FR-081; no rule)

GIVEN gross weight is 50 kg,

WHEN tare is recorded as 50 kg,

THEN no positive usable supply posts.

TS-082 — Grade mismatch (Negative; traces: FR-088, FR-092; no rule)

GIVEN 1,800 kg was presented,

WHEN 1,700 kg accepted and 50 rejected with no pending quantity are entered,

THEN the 50 kg gap must be explained.

TS-083 — Disputed freight (Negative; traces: FR-096, FR-108, FR-112; no rule)

GIVEN the agreed freight is USD 30,

WHEN an unapproved USD 50 charge is proposed,

THEN invoice remains blocked until corrected or amended.

TS-084 — Partial acceptance (Calculation; traces: FR-092, FR-108, FR-112; no rule)

GIVEN 1,700 kg accepted at USD 0.50 with USD 30 freight and USD 200 deposit,

WHEN the final amount is calculated,

THEN the balance is USD 680.

TS-085 — Alternative KHR tender (Calculation; traces: FR-106, FR-108, FR-112; no rule)

GIVEN USD 680 due and agreed rate 4000 KHR per USD,

WHEN KHR 2720000 is verified,

THEN USD 680 is allocated once with the rate snapshot.

TS-086 — Excess deposit (Calculation; traces: FR-108, FR-110, FR-112; no rule)

GIVEN an independent agreement has USD 150 final charges and USD 200 advance,

WHEN settlement runs,

THEN USD 50 becomes refundable and no negative due is displayed.

TS-087 — Lost driver device (Security; traces: FR-013, FR-096; no rule)

GIVEN a route has a replacement driver,

WHEN the former driver reloads the destination,

THEN the address is denied and the request audited.

TS-088 — Receipt versus grading (Edge; traces: FR-092, FR-102; no rule)

GIVEN one shipment arrives with recipient evidence,

WHEN no grade decision exists,

THEN arrival does not create an automatic payable quantity.

TS-089 — Refund uncertainty (Recovery; traces: FR-110, FR-134; no rule)

GIVEN the payout response timed out,

WHEN a later matching callback arrives twice,

THEN one refund finalizes.

TS-090 — Competing review (Negative; traces: FR-063, FR-113; no rule)

GIVEN an order is completed,

WHEN a nonparticipant submits a rating,

THEN the score is unchanged.

TS-091 — Buyer acknowledgment (Positive; traces: FR-123, FR-125; no rule)

GIVEN the alert was delivered but not opened,

WHEN the buyer explicitly acknowledges twice,

THEN one acknowledgment is retained and no order is submitted.

TS-092 — Offline sell attempt (Recovery; traces: FR-025, FR-061, FR-069; no rule)

GIVEN a cached listing shows 1,000 kg,

WHEN the device loses connectivity during checkout,

THEN availability is marked stale and no success is displayed.

TS-093 — Market privacy (Privacy; traces: FR-130, FR-136; no rule)

GIVEN only two farms contribute in a small reporting cell,

WHEN a public report is generated,

THEN the proposed minimum of three contributors suppresses the cell.

TS-094 — Conversion accuracy (Calculation; traces: FR-025, FR-079; no rule)

GIVEN the 30-day baseline was 10,000 kg and actual harvest is 8,000 kg in an independent case,

WHEN the season closes,

THEN the absolute error is 20 percent.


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


# 24. Project Scope and Implementation Phases


| Stage | Deliverables | Exit requirement |
|---|---|---|
| Discovery | Farmer and buyer interviews, grade cards, partner sandbox | Sponsor approves commercial assumptions and pilot cohort |
| Foundation | Identity, ownership, farms, seasons, forecasts, discovery and alerts | Two organizations complete a Khmer mobile listing and match |
| Trade | Negotiation, bidding, reservations and agreements | Last-unit concurrency, shortfall, expiry and mandate tests pass |
| Fulfillment | Lots, inspection, logistics, finance, moderation and reports | Rehearsal reconciles physical and financial balances |
| Release 1 pilot | All sixteen modules, training, monitoring, restore exercise | No unresolved critical or high defects and named business sign-off |
| Expansion | Additional crops and provinces | Validate conversions, local grades, fees and support capacity first |


# 25. Risks and Mitigation


| Risk | Trigger and response | Owner |
|---|---|---|
| Forecast loss | Capacity below claims freezes new sales and creates individual amendment tasks | Grower lead |
| Duplicate supply | Shared physical source on two channels requires one locked pool | Trading lead |
| False quality claims | Isolate disputed lot and preserve timestamped photos and scale evidence | Quality lead |
| Payment outage | Leave transaction pending and inquire before reissue | Finance lead |
| Restricted data exposure | Revoke links and sessions, preserve audit evidence and initiate incident review | Security lead |
| Low adoption | Observe assisted Khmer onboarding and simplify failed tasks before expansion | Product lead |


# 26. Appendices

The appendices provide deployment, traceability, inventory and reference material. Appendices B, C, D, E and H are generated from the same requirement registry as Sections 7–23, so identifiers are consistent.


## Appendix A. Docker Compose Deployment Blueprint

Proposed pilot services follow. Use Docker Compose for integration and controlled pilot environments. Pin reviewed images, inject credentials from a secret manager, isolate internal ports and configure TLS, health probes and off-host backup before production.

services:

web:

image: ${WEB_IMAGE}

networks: [edge, app]

api:

image: ${API_IMAGE}

env_file: ./secrets/api.env

networks: [app, data]

worker:

image: ${WORKER_IMAGE}

env_file: ./secrets/worker.env

networks: [data, outbound]

postgres:

image: ${POSTGRES_IMAGE}

env_file: ./secrets/postgres.env

volumes: ["db:/var/lib/postgresql/data"]

networks: [data]

redis:

image: ${REDIS_IMAGE}

networks: [data]

objectstore:

image: ${MINIO_IMAGE}

command: ["server", "/data"]

env_file: ./secrets/storage.env

volumes: ["media:/data"]

networks: [data]

networks:

edge: {}

app: {internal: true}

data: {internal: true}

outbound: {}

volumes:

db: {}

media: {}

Run migrations once with a privileged migration identity. Start the application with restricted credentials. Test sign-in, reservation rollback and event replay. On failure stop writes, restore the compatible application and schema and reconcile events before reopening.


## Appendix B. Requirements Traceability Matrix

Every mandatory functional requirement is mapped to business rules, database entities, API endpoints, UI screens, acceptance criteria, acceptance test cases and Given-When-Then scenarios. Optional requirements follow the same pattern when enabled.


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
| FR-009 | Register each producing farm under a verified seller | 1 | BR-FAR-01 | farms | API-FAR-004 | UI-FAR-01 | AC-009 | AT-009 ; TS-005, TS-068 |
| FR-010 | Expose only the approved public location | 1 | BR-FAR-01 | farms | API-FAR-003 | UI-FAR-01 | AC-010 | AT-010 |
| FR-011 | Maintain plot areas and unique local block codes | 1 | BR-FAR-02 | plots | API-FAR-009 | UI-FAR-02 | AC-011 | AT-011 ; TS-006 |
| FR-012 | Retain historical crop links after plot retirement | 1 | BR-FAR-02 | plots | API-FAR-008 | UI-FAR-02 | AC-012 | AT-012 |
| FR-013 | Validate farmer-supplied pickup coordinates and landmark | 1 | — | locations | API-FAR-015 | UI-FAR-03 | AC-013 | AT-013 ; TS-007, TS-068, TS-087 |

Appendix B. Requirements Traceability Matrix


| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-014 | Reveal precise collection directions only to authorized parties | 1 | — | locations | API-FAR-016 | UI-FAR-03 | AC-014 | AT-014 |
| FR-015 | Constrain cooperative selling to signed scope and quantities | 1 | BR-FAR-04 | mandates | API-FAR-022 | UI-FAR-04 | AC-015 | AT-015 ; TS-008, TS-067 |
| FR-016 | Stop new commitments immediately upon revocation | 1 | BR-FAR-04 | mandates | API-FAR-023 | UI-FAR-04 | AC-016 | AT-016 |
| FR-017 | Maintain bilingual product and variety definitions with base units | 1 | BR-CRP-01 | crops | API-CRP-005 | UI-CRP-01 | AC-017 | AT-017 ; TS-009 |
| FR-018 | Preserve historical specifications when a variety is retired | 1 | BR-CRP-01 | crops | API-CRP-006 | UI-CRP-01 | AC-018 | AT-018 |
| FR-019 | Link each growing season to one source plot and variety | 1 | BR-CRP-02 | seasons | API-CRP-011 | UI-CRP-02 | AC-019 | AT-019 ; TS-010 |
| FR-020 | Block closure until harvest quantities and open commitments reconcile | 1 | BR-CRP-02 | seasons | API-CRP-010 | UI-CRP-02 | AC-020 | AT-020 |
| FR-021 | Record dated field progress with optional photo evidence | 1 | — | observations | API-CRP-016 | UI-CRP-03 | AC-021 | AT-021 ; TS-011 |
| FR-022 | Append corrections with the original observation reference | 1 | — | observations | API-CRP-015 | UI-CRP-03 | AC-022 | AT-022 |
| FR-023 | Schedule grower reminders for forecast review and picking readiness | 1 | — | milestones | API-CRP-021 | UI-CRP-04 | AC-023 | AT-023 ; TS-012 |
| FR-024 | Stop repeated reminders when the task is complete | 1 | — | milestones | API-CRP-022 | UI-CRP-04 | AC-024 | AT-024 |
| FR-025 | Publish a farmer-confirmed expected quantity and harvest window | 1 | BR-HVT-01 | forecasts | API-HVT-005 | UI-HVT-01, UI-HVT-05 | AC-025 | AT-025 ; TS-013, TS-069, TS-070, TS-074, TS-092, TS-094 |
| FR-026 | Retain prior forecasts and identify changed delivery windows | 1 | BR-HVT-01 | forecasts | API-HVT-006 | UI-HVT-01, UI-HVT-05 | AC-026 | AT-026 |
| FR-027 | Calculate shared availability across direct and cooperative listings | 1 | BR-HVT-02 | supply_pools | API-HVT-012 | UI-HVT-02, UI-HVT-05 | AC-027 | AT-027 ; TS-014, TS-065, TS-078 |

Appendix B. Requirements Traceability Matrix


| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-028 | Freeze new commitments when revised capacity is insufficient | 1 | BR-HVT-02 | supply_pools | API-HVT-013 | UI-HVT-02, UI-HVT-05 | AC-028 | AT-028 |
| FR-029 | Flag affected agreements without reducing promised quantities unilaterally | 1 | — | shortfalls | API-HVT-018 | UI-HVT-03 | AC-029 | AT-029 ; TS-015, TS-074 |
| FR-030 | Require buyer consent to reduced quantities or revised dates | 1 | — | shortfalls | API-HVT-017 | UI-HVT-03 | AC-030 | AT-030 |
| FR-031 | Require a farmer action before announcing harvest readiness | 1 | BR-HVT-04 | readiness | API-HVT-024 | UI-HVT-04, UI-HVT-05 | AC-031 | AT-031 ; TS-016, TS-070 |
| FR-032 | Notify affected buyers when readiness is withdrawn | 1 | BR-HVT-04 | readiness | API-HVT-025 | UI-HVT-04, UI-HVT-05 | AC-032 | AT-032 |
| FR-033 | Replace forecast capacity with final measured supply when picking closes | 1 | — | supply_pools | API-HVT-012 | UI-HVT-02, UI-HVT-05 | AC-033 | AT-033 ; TS-014, TS-065, TS-078 |
| FR-034 | Cancel obsolete reminders and publish one revision notice to each affected subscriber | 1 | — | forecasts | API-HVT-006 | UI-HVT-01, UI-HVT-05 | AC-034 | AT-034 |
| FR-035 | Publish quantity, minimum, grade, asking price and harvest window | 1 | BR-MKT-01 | listings | API-MKT-005 | UI-MKT-01, UI-MKT-05 | AC-035 | AT-035 ; TS-017, TS-066 |
| FR-036 | Pause new orders without deleting confirmed commitments | 1 | BR-MKT-01 | listings | API-MKT-006 | UI-MKT-01, UI-MKT-05 | AC-036 | AT-036 |
| FR-037 | Label each approved image with its observation date | 1 | BR-MKT-02 | listing_media | API-MKT-011 | UI-MKT-02 | AC-037 | AT-037 ; TS-018 |
| FR-038 | Remove rejected media from public delivery | 1 | BR-MKT-02 | listing_media | API-MKT-010 | UI-MKT-02 | AC-038 | AT-038 |
| FR-039 | Filter by crop, province, quantity, harvest dates, price, grade and fulfillment mode | 1 | — | searches | API-MKT-016 | UI-MKT-03, UI-MKT-05 | AC-039 | AT-039 ; TS-019 |
| FR-040 | Separate growing, harvest-ready and physically available supply | 1 | — | searches | API-MKT-015 | UI-MKT-03, UI-MKT-05 | AC-040 | AT-040 |

Appendix B. Requirements Traceability Matrix


| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-041 | Save buyer criteria for harvest and price alerts | 1 | — | watchlists | API-MKT-022 | UI-MKT-04, UI-MKT-05 | AC-041 | AT-041 ; TS-020 |
| FR-042 | Disable queued optional alerts when the buyer unsubscribes | 1 | — | watchlists | API-MKT-023 | UI-MKT-04, UI-MKT-05 | AC-042 | AT-042 |
| FR-043 | Hide exhausted supply from available results while preserving existing order access | 1 | — | listings | API-MKT-005 | UI-MKT-01, UI-MKT-05 | AC-043 | AT-043 ; TS-017, TS-066 |
| FR-044 | Allow a buyer to publish demand by quantity, grade and required date | 1 | BR-SRC-01 | requests | API-SRC-005 | UI-SRC-01 | AC-044 | AT-044 ; TS-021 |
| FR-045 | Close filled requests to new proposals | 1 | BR-SRC-01 | requests | API-SRC-006 | UI-SRC-01 | AC-045 | AT-045 |
| FR-046 | Explain each listing match by product, coverage and timing | 1 | BR-SRC-02 | matches | API-SRC-011 | UI-SRC-02 | AC-046 | AT-046 ; TS-022 |
| FR-047 | Suppress dismissed recommendations without blocking direct search | 1 | BR-SRC-02 | matches | API-SRC-010 | UI-SRC-02 | AC-047 | AT-047 |
| FR-048 | Record dated market observations with source and comparable unit | 1 | — | price_samples | API-SRC-017 | UI-SRC-03 | AC-048 | AT-048 ; TS-023, TS-071 |
| FR-049 | Require moderator review before including contributed prices | 1 | — | price_samples | API-SRC-018 | UI-SRC-03 | AC-049 | AT-049 |
| FR-050 | Calculate the median only over approved comparable observations | 1 | BR-SRC-04 | price_bulletins | API-SRC-023 | UI-SRC-04, UI-MKT-05 | AC-050 | AT-050 ; TS-024, TS-071 |
| FR-051 | Show insufficient evidence or stale status explicitly | 1 | BR-SRC-04 | price_bulletins | API-SRC-022 | UI-SRC-04, UI-MKT-05 | AC-051 | AT-051 |
| FR-052 | Validate proposed price, minimum quantity and expiry | 1 | BR-NEG-01 | offers | API-NEG-005 | UI-NEG-01 | AC-052 | AT-052 ; TS-025, TS-067, TS-073 |
| FR-053 | Recheck available capacity when a seller accepts | 1 | BR-NEG-01 | offers | API-NEG-006 | UI-NEG-01 | AC-053 | AT-053 |

Appendix B. Requirements Traceability Matrix


| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-054 | Preserve each counteroffer as a new immutable revision | 1 | BR-NEG-02 | counters | API-NEG-013 | UI-NEG-02 | AC-054 | AT-054 ; TS-026, TS-073 |
| FR-055 | Accept only the latest unexpired revision | 1 | BR-NEG-02 | counters | API-NEG-014 | UI-NEG-02 | AC-055 | AT-055 |
| FR-056 | Declare a fixed auction closing instant and ranking policy before opening | 1 | — | auctions | API-NEG-019 | UI-NEG-03 | AC-056 | AT-056 ; TS-027, TS-072 |
| FR-057 | Rank eligible bids by price then recorded time and stable ID | 1 | — | auctions | API-NEG-018 | UI-NEG-03 | AC-057 | AT-057 |
| FR-058 | Keep competing bidder identities and private offers confidential | 1 | BR-NEG-04 | bids | API-NEG-025 | UI-NEG-04 | AC-058 | AT-058 ; TS-028, TS-072 |
| FR-059 | Require an atomic capacity hold before declaring the winning allocation | 1 | BR-NEG-04 | bids | API-NEG-026 | UI-NEG-04 | AC-059 | AT-059 |
| FR-060 | Mark a closed auction unfilled when no bid meets its reserve | 1 | — | bids | API-NEG-026 | UI-NEG-04 | AC-060 | AT-060 |
| FR-061 | Reserve inventory atomically under the shared crop pool | 1 | BR-RES-01 | reservations | API-RES-005 | UI-RES-01, UI-RES-05 | AC-061 | AT-061 ; TS-029, TS-065, TS-066, TS-076, TS-092 |
| FR-062 | Release an unconfirmed hold exactly once at timeout | 1 | BR-RES-01 | reservations | API-RES-006 | UI-RES-01, UI-RES-05 | AC-062 | AT-062 |
| FR-063 | Create one order from an active hold and frozen terms | 1 | BR-RES-02 | orders | API-RES-013 | UI-RES-02, UI-RES-05 | AC-063 | AT-063 ; TS-030, TS-090 |
| FR-064 | Apply cancellation terms by order state and evidence | 1 | BR-RES-02 | orders | API-RES-014 | UI-RES-02, UI-RES-05 | AC-064 | AT-064 |
| FR-065 | Price lines using accepted base units and currency | 1 | — | order_lines | API-RES-021 | UI-RES-03 | AC-065 | AT-065 ; TS-031 |
| FR-066 | Separate quantity amendments from the original purchase | 1 | — | order_lines | API-RES-022 | UI-RES-03 | AC-066 | AT-066 |

Appendix B. Requirements Traceability Matrix


| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-067 | Match forward commitments to measured lots before selling surplus | 1 | BR-RES-04 | allocations | API-RES-028 | UI-RES-04, UI-RES-05 | AC-067 | AT-067 ; TS-032, TS-078 |
| FR-068 | Prevent a physical lot being assigned beyond its usable balance | 1 | BR-RES-04 | allocations | API-RES-029 | UI-RES-04, UI-RES-05 | AC-068 | AT-068 |
| FR-069 | Reject a simultaneous competing claim on the same remaining kilograms | 1 | — | reservations | API-RES-005 | UI-RES-01, UI-RES-05 | AC-069 | AT-069 ; TS-029, TS-065, TS-066, TS-076, TS-092 |
| FR-070 | Freeze variety, grade, unit, tolerance, price, location and remedy terms for review | 1 | BR-AGR-01 | agreements | API-AGR-005 | UI-AGR-01, UI-AGR-05 | AC-070 | AT-070 ; TS-033, TS-075 |
| FR-071 | Require both parties to accept the same digest before activation | 1 | BR-AGR-01 | agreements | API-AGR-006 | UI-AGR-01, UI-AGR-05 | AC-071 | AT-071 |
| FR-072 | Preserve actor, party, revision, language and time of acceptance | 1 | BR-AGR-02 | acceptances | API-AGR-012 | UI-AGR-02, UI-AGR-05 | AC-072 | AT-072 ; TS-034 |
| FR-073 | Route post-activation withdrawal to formal cancellation review | 1 | BR-AGR-02 | acceptances | API-AGR-011 | UI-AGR-02, UI-AGR-05 | AC-073 | AT-073 |
| FR-074 | Identify changed fields and effects on delivery and money | 1 | BR-AGR-03 | amendments | API-AGR-017 | UI-AGR-03, UI-AGR-05 | AC-074 | AT-074 ; TS-035, TS-075 |
| FR-075 | Apply revisions only after both authorized parties agree | 1 | BR-AGR-03 | amendments | API-AGR-018 | UI-AGR-03, UI-AGR-05 | AC-075 | AT-075 |
| FR-076 | Allow a signed agreement to be fulfilled in installments | 1 | — | schedules | API-AGR-025 | UI-AGR-04 | AC-076 | AT-076 ; TS-036 |
| FR-077 | Block installment totals exceeding the latest approved quantity | 1 | — | schedules | API-AGR-026 | UI-AGR-04 | AC-077 | AT-077 |
| FR-078 | Retain the original obligation until both parties accept the identical revision | 1 | — | amendments | API-AGR-018 | UI-AGR-03, UI-AGR-05 | AC-078 | AT-078 |

Appendix B. Requirements Traceability Matrix


| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-079 | Assign unique lot codes to actual picked produce | 1 | BR-LOT-01 | lots | API-LOT-004 | UI-LOT-01, UI-LOT-05 | AC-079 | AT-079 ; TS-037, TS-078, TS-079, TS-080, TS-081, TS-094 |
| FR-080 | Release measured usable supply only after reconciliation | 1 | BR-LOT-01 | lots | API-LOT-003 | UI-LOT-01, UI-LOT-05 | AC-080 | AT-080 |
| FR-081 | Subtract tare in a common base unit and reject nonpositive net | 1 | BR-LOT-02 | weighings | API-LOT-009 | UI-LOT-02 | AC-081 | AT-081 ; TS-038, TS-081 |
| FR-082 | Correct readings through a linked revision | 1 | BR-LOT-02 | weighings | API-LOT-008 | UI-LOT-02 | AC-082 | AT-082 |
| FR-083 | Maintain an immutable physical quantity ledger per lot | 1 | — | movements | API-LOT-013 | UI-LOT-03, UI-LOT-05 | AC-083 | AT-083 ; TS-039, TS-080 |
| FR-084 | Reject duplicate stock effects on retry | 1 | — | movements | API-LOT-012 | UI-LOT-03, UI-LOT-05 | AC-084 | AT-084 |
| FR-085 | Conserve mass when splitting a lot into tagged consignments | 1 | — | lot_links | API-LOT-018 | UI-LOT-04, UI-LOT-05 | AC-085 | AT-085 ; TS-040, TS-079 |
| FR-086 | Trace a consumer package to its farm and source season | 1 | — | lot_links | API-LOT-019 | UI-LOT-04, UI-LOT-05 | AC-086 | AT-086 |
| FR-087 | Prevent child lot quantities exceeding the unallocated parent weight | 1 | — | lot_links | API-LOT-018 | UI-LOT-04, UI-LOT-05 | AC-087 | AT-087 ; TS-040, TS-079 |
| FR-088 | Use the contract grade scheme and named inspector on each inspection | 1 | BR-QLT-01 | inspections | API-QLT-004 | UI-QLT-01 | AC-088 | AT-088 ; TS-041, TS-082 |
| FR-089 | Capture observation evidence before issuing a decision | 1 | BR-QLT-01 | inspections | API-QLT-003 | UI-QLT-01 | AC-089 | AT-089 |
| FR-090 | Record measured or observed findings per agreed criterion | 1 | BR-QLT-02 | findings | API-QLT-009 | UI-QLT-02 | AC-090 | AT-090 ; TS-042 |
| FR-091 | Retain both versions of a corrected observation | 1 | BR-QLT-02 | findings | API-QLT-008 | UI-QLT-02 | AC-091 | AT-091 |

Appendix B. Requirements Traceability Matrix


| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-092 | Require accepted, rejected and pending quantities to reconcile to presented net | 1 | BR-QLT-03 | decisions | API-QLT-015 | UI-QLT-03 | AC-092 | AT-092 ; TS-043, TS-082, TS-084, TS-088 |
| FR-093 | Prevent final billing of unresolved quantities | 1 | BR-QLT-03 | decisions | API-QLT-016 | UI-QLT-03 | AC-093 | AT-093 |
| FR-094 | Track objections and isolate disputed goods and money | 1 | — | disputes | API-QLT-021 | UI-QLT-04 | AC-094 | AT-094 ; TS-044 |
| FR-095 | Require a documented independent resolution before releasing held amounts | 1 | — | disputes | API-QLT-020 | UI-QLT-04 | AC-095 | AT-095 |
| FR-096 | Support buyer pickup, farmer delivery and third-party transport | 1 | BR-LOG-01 | shipments | API-LOG-005 | UI-LOG-01 | AC-096 | AT-096 ; TS-045, TS-083, TS-087 |
| FR-097 | Dispatch only allocated lots with a confirmed collection window | 1 | BR-LOG-01 | shipments | API-LOG-006 | UI-LOG-01 | AC-097 | AT-097 |
| FR-098 | Validate scanned lot and quantity against the shipment manifest | 1 | BR-LOG-02 | cargo | API-LOG-011 | UI-LOG-02 | AC-098 | AT-098 ; TS-046 |
| FR-099 | Prevent one allocation from being loaded twice | 1 | BR-LOG-02 | cargo | API-LOG-010 | UI-LOG-02 | AC-099 | AT-099 |
| FR-100 | Record named custody changes at pickup and arrival | 1 | — | handoffs | API-LOG-016 | UI-LOG-03 | AC-100 | AT-100 ; TS-047 |
| FR-101 | Confirm receipt separately from quality acceptance | 1 | — | handoffs | API-LOG-015 | UI-LOG-03 | AC-101 | AT-101 |
| FR-102 | Capture delivery proof or a documented failed attempt | 1 | — | proofs | API-LOG-020 | UI-LOG-04 | AC-102 | AT-102 ; TS-048, TS-088 |
| FR-103 | Verify recipient authority before final delivery status | 1 | — | proofs | API-LOG-019 | UI-LOG-04 | AC-103 | AT-103 |
| FR-104 | Generate a dynamic KHQR request for the exact approved deposit or balance | 1 | BR-PAY-01 | intents | API-PAY-004 | UI-PAY-01, UI-PAY-05 | AC-104 | AT-104 ; TS-049, TS-076 |
| FR-105 | Reconcile an expired intent before creating a new payable attempt | 1 | BR-PAY-01 | intents | API-PAY-003 | UI-PAY-01, UI-PAY-05 | AC-105 | AT-105 |

Appendix B. Requirements Traceability Matrix


| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-106 | Apply only verified transfers or authorized cash receipts | 1 | BR-PAY-02 | payments | API-PAY-009 | UI-PAY-02, UI-PAY-05 | AC-106 | AT-106 ; TS-050, TS-076, TS-077, TS-085 |
| FR-107 | Deduplicate by provider, receiver and transfer reference | 1 | BR-PAY-02 | payments | API-PAY-008 | UI-PAY-02, UI-PAY-05 | AC-107 | AT-107 |
| FR-108 | Invoice accepted quantities plus agreed fees less available deposit | 1 | BR-PAY-03 | invoices | API-PAY-014 | UI-PAY-03, UI-PAY-05 | AC-108 | AT-108 ; TS-051, TS-083, TS-084, TS-085, TS-086 |
| FR-109 | Preserve issued documents through linked adjustments | 1 | BR-PAY-03 | invoices | API-PAY-015 | UI-PAY-03, UI-PAY-05 | AC-109 | AT-109 |
| FR-110 | Limit refunds to independently approved remaining balances | 1 | BR-PAY-04 | refunds | API-PAY-021 | UI-PAY-04, UI-PAY-05 | AC-110 | AT-110 ; TS-052, TS-086, TS-089 |
| FR-111 | Reconcile uncertain payouts before retrying | 1 | BR-PAY-04 | refunds | API-PAY-022 | UI-PAY-04, UI-PAY-05 | AC-111 | AT-111 |
| FR-112 | Apply advances only once to accepted quantities and agreed charges | 1 | — | invoices | API-PAY-014 | UI-PAY-03, UI-PAY-05 | AC-112 | AT-112 ; TS-051, TS-083, TS-084, TS-085, TS-086 |
| FR-113 | Allow reciprocal reviews only after a completed trade | 1 | BR-RAT-01 | reviews | API-RAT-005 | UI-RAT-01 | AC-113 | AT-113 ; TS-053, TS-090 |
| FR-114 | Keep removed review evidence outside the public profile | 1 | BR-RAT-01 | reviews | API-RAT-006 | UI-RAT-01 | AC-114 | AT-114 |
| FR-115 | Compute ratings only from eligible reviews | 1 | BR-RAT-02 | scores | API-RAT-012 | UI-RAT-02 | AC-115 | AT-115 ; TS-054 |
| FR-116 | Distinguish an unrated account from a zero score | 1 | BR-RAT-02 | scores | API-RAT-013 | UI-RAT-02 | AC-116 | AT-116 |
| FR-117 | Accept reports of false availability, identity abuse or misleading prices | 1 | — | complaints | API-RAT-018 | UI-RAT-03 | AC-117 | AT-117 ; TS-055 |

Appendix B. Requirements Traceability Matrix


| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-118 | Record action and outcome before closing a report | 1 | — | complaints | API-RAT-017 | UI-RAT-03 | AC-118 | AT-118 |
| FR-119 | Accept an appeal against a marketplace restriction | 1 | — | appeals | API-RAT-024 | UI-RAT-04 | AC-119 | AT-119 ; TS-056 |
| FR-120 | Require a reviewer independent from the initial decision | 1 | — | appeals | API-RAT-025 | UI-RAT-04 | AC-120 | AT-120 |
| FR-121 | Link an authorized Telegram chat or in-app inbox by explicit consent | 1 | BR-ALT-01 | subscriptions | API-ALT-005 | UI-ALT-01 | AC-121 | AT-121 ; TS-057 |
| FR-122 | Stop optional sends after withdrawal | 1 | BR-ALT-01 | subscriptions | API-ALT-006 | UI-ALT-01 | AC-122 | AT-122 |
| FR-123 | Notify eligible buyers of a harvest window, date change or farmer readiness | 1 | BR-ALT-02 | notifications | API-ALT-011 | UI-ALT-02 | AC-123 | AT-123 ; TS-058, TS-069, TS-091 |
| FR-124 | Record acknowledgment separately from message delivery | 1 | BR-ALT-02 | notifications | API-ALT-010 | UI-ALT-02 | AC-124 | AT-124 |
| FR-125 | Use durable retries for transient notification failures | 1 | BR-ALT-03 | deliveries | API-ALT-017 | UI-ALT-03 | AC-125 | AT-125 ; TS-059, TS-091 |
| FR-126 | Suppress stale sends when a newer revision supersedes the message | 1 | BR-ALT-03 | deliveries | API-ALT-018 | UI-ALT-03 | AC-126 | AT-126 |
| FR-127 | Issue short-lived action links scoped to a trade participant | 1 | — | chat_links | API-ALT-024 | UI-ALT-04 | AC-127 | AT-127 ; TS-060 |
| FR-128 | Recheck duties on every chat-initiated command | 1 | — | chat_links | API-ALT-025 | UI-ALT-04 | AC-128 | AT-128 |
| FR-129 | Separate message receipt from signature and reservation | 1 | — | notifications | API-ALT-010 | UI-ALT-02 | AC-129 | AT-129 |
| FR-130 | Distinguish forecast, committed, measured, accepted and paid quantities in reports | 1 | BR-GOV-01 | reports | API-GOV-004 | UI-GOV-01 | AC-130 | AT-130 ; TS-061, TS-093 |
| FR-131 | Limit exports to authorized organizations and fields | 1 | BR-GOV-01 | reports | API-GOV-003 | UI-GOV-01 | AC-131 | AT-131 |
| FR-132 | Record each restricted approval and override without storing raw credentials | 1 | BR-GOV-02 | audits | API-GOV-009 | UI-GOV-02 | AC-132 | AT-132 ; TS-062 |

Appendix B. Requirements Traceability Matrix


| Req ID | Title | Phase | Business rules | Database entities | API endpoints | UI screens | AC | Tests |
|---|---|---|---|---|---|---|---|---|
| FR-133 | Prevent operational deletion of financial evidence | 1 | BR-GOV-02 | audits | API-GOV-008 | UI-GOV-02 | AC-133 | AT-133 |
| FR-134 | Authenticate and deduplicate partner events before changing trade state | 1 | — | events | API-GOV-013 | UI-GOV-03 | AC-134 | AT-134 ; TS-063, TS-077, TS-089 |
| FR-135 | Detect payload conflicts under the same event key | 1 | — | events | API-GOV-012 | UI-GOV-03 | AC-135 | AT-135 |
| FR-136 | Produce private Khmer-compatible CSV and PDF exports with reproducible cutoffs | 1 | — | exports | API-GOV-017 | UI-GOV-04 | AC-136 | AT-136 ; TS-064, TS-093 |
| FR-137 | Recheck authority and expiry on retrieval | 1 | — | exports | API-GOV-016 | UI-GOV-04 | AC-137 | AT-137 |


## Appendix C. Database Data Dictionary Catalogue

The complete column-level data dictionary is Section 10.2 (64 tables). This catalogue indexes every table with its module, kind, column count and the number of the subsection that defines it.


| Table | Module | Kind | Specific columns | Defined in | Description |
|---|---|---|---|---|---|
| users | M01 Marketplace access | master | 7 | 10.2.1 | Users for marketplace access. |
| organizations | M01 Marketplace access | master | 6 | 10.2.2 | Organizations for marketplace access. |
| memberships | M01 Marketplace access | master | 5 | 10.2.3 | Memberships for marketplace access. |
| verifications | M01 Marketplace access | doc | 5 | 10.2.4 | Verifications for marketplace access. |
| farms | M02 Farms and cooperative mandates | master | 7 | 10.2.5 | Farms for farms and cooperative mandates. |
| plots | M02 Farms and cooperative mandates | master | 5 | 10.2.6 | Plots for farms and cooperative mandates. |
| locations | M02 Farms and cooperative mandates | master | 6 | 10.2.7 | Locations for farms and cooperative mandates. |
| mandates | M02 Farms and cooperative mandates | master | 6 | 10.2.8 | Mandates for farms and cooperative mandates. |
| crops | M03 Crop seasons and field updates | master | 5 | 10.2.9 | Crops for crop seasons and field updates. |
| seasons | M03 Crop seasons and field updates | doc | 5 | 10.2.10 | Seasons for crop seasons and field updates. |
| observations | M03 Crop seasons and field updates | ledger | 7 | 10.2.11 | Observations for crop seasons and field updates. |
| milestones | M03 Crop seasons and field updates | master | 5 | 10.2.12 | Milestones for crop seasons and field updates. |
| forecasts | M04 Harvest forecasting and capacity | doc | 10 | 10.2.13 | Forecasts for harvest forecasting and capacity. |
| supply_pools | M04 Harvest forecasting and capacity | master | 10 | 10.2.14 | Supply pools for harvest forecasting and capacity. |
| shortfalls | M04 Harvest forecasting and capacity | doc | 7 | 10.2.15 | Shortfalls for harvest forecasting and capacity. |

Appendix C. Database Data Dictionary Catalogue


| Table | Module | Kind | Specific columns | Defined in | Description |
|---|---|---|---|---|---|
| readiness | M04 Harvest forecasting and capacity | master | 5 | 10.2.16 | Readiness for harvest forecasting and capacity. |
| listings | M05 Produce listings and discovery | doc | 12 | 10.2.17 | Listings for produce listings and discovery. |
| listing_media | M05 Produce listings and discovery | master | 6 | 10.2.18 | Listing media for produce listings and discovery. |
| searches | M05 Produce listings and discovery | master | 5 | 10.2.19 | Searches for produce listings and discovery. |
| watchlists | M05 Produce listings and discovery | master | 8 | 10.2.20 | Watchlists for produce listings and discovery. |
| requests | M06 Buyer demand and market prices | doc | 8 | 10.2.21 | Requests for buyer demand and market prices. |
| matches | M06 Buyer demand and market prices | master | 5 | 10.2.22 | Matches for buyer demand and market prices. |
| price_samples | M06 Buyer demand and market prices | master | 11 | 10.2.23 | Price samples for buyer demand and market prices. |
| price_bulletins | M06 Buyer demand and market prices | master | 9 | 10.2.24 | Price bulletins for buyer demand and market prices. |
| offers | M07 Offers and competitive bidding | doc | 7 | 10.2.25 | Offers for offers and competitive bidding. |
| counters | M07 Offers and competitive bidding | master | 7 | 10.2.26 | Counters for offers and competitive bidding. |
| auctions | M07 Offers and competitive bidding | doc | 6 | 10.2.27 | Auctions for offers and competitive bidding. |
| bids | M07 Offers and competitive bidding | master | 6 | 10.2.28 | Bids for offers and competitive bidding. |
| reservations | M08 Advance reservations and orders | doc | 8 | 10.2.29 | Reservations for advance reservations and orders. |
| orders | M08 Advance reservations and orders | doc | 9 | 10.2.30 | Orders for advance reservations and orders. |
| order_lines | M08 Advance reservations and orders | master | 7 | 10.2.31 | Order lines for advance reservations and orders. |
| allocations | M08 Advance reservations and orders | master | 6 | 10.2.32 | Allocations for advance reservations and orders. |

Appendix C. Database Data Dictionary Catalogue


| Table | Module | Kind | Specific columns | Defined in | Description |
|---|---|---|---|---|---|
| agreements | M09 Farm purchase agreements | doc | 7 | 10.2.33 | Agreements for farm purchase agreements. |
| acceptances | M09 Farm purchase agreements | ledger | 8 | 10.2.34 | Acceptances for farm purchase agreements. |
| amendments | M09 Farm purchase agreements | doc | 6 | 10.2.35 | Amendments for farm purchase agreements. |
| schedules | M09 Farm purchase agreements | master | 6 | 10.2.36 | Schedules for farm purchase agreements. |
| lots | M10 Harvest lots and traceability | master | 9 | 10.2.37 | Lots for harvest lots and traceability. |
| weighings | M10 Harvest lots and traceability | ledger | 8 | 10.2.38 | Weighings for harvest lots and traceability. |
| movements | M10 Harvest lots and traceability | ledger | 7 | 10.2.39 | Movements for harvest lots and traceability. |
| lot_links | M10 Harvest lots and traceability | master | 4 | 10.2.40 | Lot links for harvest lots and traceability. |
| inspections | M11 Grading and quantity acceptance | doc | 7 | 10.2.41 | Inspections for grading and quantity acceptance. |
| findings | M11 Grading and quantity acceptance | master | 6 | 10.2.42 | Findings for grading and quantity acceptance. |
| decisions | M11 Grading and quantity acceptance | master | 7 | 10.2.43 | Decisions for grading and quantity acceptance. |
| disputes | M11 Grading and quantity acceptance | doc | 7 | 10.2.44 | Disputes for grading and quantity acceptance. |
| shipments | M12 Collection and delivery | doc | 9 | 10.2.45 | Shipments for collection and delivery. |
| cargo | M12 Collection and delivery | master | 5 | 10.2.46 | Cargo for collection and delivery. |
| handoffs | M12 Collection and delivery | ledger | 6 | 10.2.47 | Handoffs for collection and delivery. |
| proofs | M12 Collection and delivery | ledger | 6 | 10.2.48 | Proofs for collection and delivery. |
| intents | M13 Deposits and final settlement | doc | 8 | 10.2.49 | Intents for deposits and final settlement. |

Appendix C. Database Data Dictionary Catalogue


| Table | Module | Kind | Specific columns | Defined in | Description |
|---|---|---|---|---|---|
| payments | M13 Deposits and final settlement | ledger | 10 | 10.2.50 | Payments for deposits and final settlement. |
| invoices | M13 Deposits and final settlement | doc | 9 | 10.2.51 | Invoices for deposits and final settlement. |
| refunds | M13 Deposits and final settlement | doc | 6 | 10.2.52 | Refunds for deposits and final settlement. |
| reviews | M14 Reputation and case management | master | 7 | 10.2.53 | Reviews for reputation and case management. |
| scores | M14 Reputation and case management | master | 5 | 10.2.54 | Scores for reputation and case management. |
| complaints | M14 Reputation and case management | doc | 5 | 10.2.55 | Complaints for reputation and case management. |
| appeals | M14 Reputation and case management | doc | 5 | 10.2.56 | Appeals for reputation and case management. |
| subscriptions | M15 Harvest alerts and Telegram | master | 6 | 10.2.57 | Subscriptions for harvest alerts and telegram. |
| notifications | M15 Harvest alerts and Telegram | master | 8 | 10.2.58 | Notifications for harvest alerts and telegram. |
| deliveries | M15 Harvest alerts and Telegram | master | 6 | 10.2.59 | Deliveries for harvest alerts and telegram. |
| chat_links | M15 Harvest alerts and Telegram | master | 5 | 10.2.60 | Chat links for harvest alerts and telegram. |
| reports | M16 Analytics and governance | master | 5 | 10.2.61 | Reports for analytics and governance. |
| audits | M16 Analytics and governance | ledger | 7 | 10.2.62 | Audits for analytics and governance. |
| events | M16 Analytics and governance | ledger | 6 | 10.2.63 | Events for analytics and governance. |
| exports | M16 Analytics and governance | master | 5 | 10.2.64 | Exports for analytics and governance. |


## Appendix D. API Endpoint Inventory

The API exposes 390 endpoints across 65 resources. The table summarizes endpoints per module; full specifications are in Section 15.


| Module | Resources | Endpoints | ID range | Idempotent endpoints |
|---|---|---|---|---|
| M01 Marketplace access | users, organizations, memberships, verifications, auth | 30 | API-IAM-001 – API-IAM-030 | 11 |
| M02 Farms and cooperative mandates | farms, plots, locations, mandates | 24 | API-FAR-001 – API-FAR-024 | 10 |
| M03 Crop seasons and field updates | crops, seasons, observations, milestones | 23 | API-CRP-001 – API-CRP-023 | 11 |
| M04 Harvest forecasting and capacity | forecasts, supply_pools, shortfalls, readiness | 26 | API-HVT-001 – API-HVT-026 | 12 |
| M05 Produce listings and discovery | listings, listing_media, searches, watchlists | 24 | API-MKT-001 – API-MKT-024 | 7 |
| M06 Buyer demand and market prices | requests, matches, price_samples, price_bulletins | 24 | API-SRC-001 – API-SRC-024 | 11 |
| M07 Offers and competitive bidding | offers, counters, auctions, bids | 27 | API-NEG-001 – API-NEG-027 | 14 |
| M08 Advance reservations and orders | reservations, orders, order_lines, allocations | 30 | API-RES-001 – API-RES-030 | 15 |
| M09 Farm purchase agreements | agreements, acceptances, amendments, schedules | 27 | API-AGR-001 – API-AGR-027 | 12 |
| M10 Harvest lots and traceability | lots, weighings, movements, lot_links | 20 | API-LOT-001 – API-LOT-020 | 8 |
| M11 Grading and quantity acceptance | inspections, findings, decisions, disputes | 22 | API-QLT-001 – API-QLT-022 | 9 |
| M12 Collection and delivery | shipments, cargo, handoffs, proofs | 20 | API-LOG-001 – API-LOG-020 | 10 |
| M13 Deposits and final settlement | intents, payments, invoices, refunds | 23 | API-PAY-001 – API-PAY-023 | 9 |
| M14 Reputation and case management | reviews, scores, complaints, appeals | 26 | API-RAT-001 – API-RAT-026 | 11 |
| M15 Harvest alerts and Telegram | subscriptions, notifications, deliveries, chat_links | 26 | API-ALT-001 – API-ALT-026 | 11 |
| M16 Analytics and governance | reports, audits, events, exports | 18 | API-GOV-001 – API-GOV-018 | 3 |


## Appendix E. UI Screen Inventory and Navigation Map

The sidebar hierarchy, screen inventory and routes are specified in Sections 14.1 and 14.3. The table below groups screens by top-level navigation entry.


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

Appendix E. UI Screen Inventory and Navigation Map


| Navigation group | Screens |
|---|---|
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

Appendix E. UI Screen Inventory and Navigation Map


| Navigation group | Screens |
|---|---|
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


## Appendix F. Accounting Export and Control Accounts

Each example is a proposed mapping for a specific business event. Finance approves recognition timing and account codes.

Proposed export accounts


| Code | Account | Type | Normal balance | Group |
|---|---|---|---|---|
| 101 | Bank clearing | Asset | DR | No |
| 110 | Buyer receivable | Asset | DR | No |
| 210 | Customer advances | Liability | CR | No |
| 220 | Carrier payable | Liability | CR | No |
| 400 | Produce revenue | Income | CR | No |


| Example | Transaction | Trigger and transaction boundary | Debit | Credit | Balanced | Notes |
|---|---|---|---|---|---|---|
| EX-01 | Advance received | Seller confirms deposit | 101 Bank clearing 200.00 | 210 Customer advances 200.00 | Yes | No sale recognition at this event. |
| EX-02 | Accepted produce | Buyer accepts 1,700 kg and USD 30 pass-through freight | 110 Buyer receivable 880.00 | 400 Produce revenue 850.00; 220 Carrier payable 30.00 | Yes | Illustrative seller ledger with zero tax. |
| EX-03 | Apply deposit | Match original advance | 210 Customer advances 200.00 | 110 Buyer receivable 200.00 | Yes | USD 680 remains due. |
| EX-04 | Settle buyer balance | Verified final receipt | 101 Bank clearing 680.00 | 110 Buyer receivable 680.00 | Yes | No remaining buyer debt. |
| EX-05 | Carrier transfer | Pay approved freight | 220 Carrier payable 30.00 | 101 Bank clearing 30.00 | Yes | USD 850 remains with seller. |
| EX-06 | Separate cancellation | Fully refundable deposit before invoicing | 210 Customer advances 200.00 | 101 Bank clearing 200.00 | Yes | Independent case. Do not combine with completed trade. |

Export each source event once per currency and retain its event ID on replay. Use a linked reversal to correct posted errors.


## Appendix G. Document Numbering Conventions

Use KF-BM01-2027-000001 as an example trade number. Allocate immutable references by document class, market and local year. Allow sequence gaps. Never reuse void numbers. Keep technical IDs stable across corrections and show superseded references on revised documents.


## Appendix H. Business Document Status Transitions

Allowed transitions for every document table. Any other transition returns 409 INVALID_STATE. The status CHECK constraint of each table lists exactly these states.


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

Reservations lifecycle

Agreements lifecycle

Shipments lifecycle


## Appendix I. Sample Business Data and Transaction Scenarios


### I.1 Forward trade fixture

Sok Lina registers farm F17 in Banteay Meanchey, plot P01 of two hectares, mango season S17. Listing L17 opens for 15 through 20 January 2027 with a 500 kg minimum and 50 kg step. The estimate is 10,000 kg. A ten percent reserve gives pool SP17 a 9,000 kg ceiling. Chan Dara holds 2,000 kg as H17. O17 converts the hold at USD 0.50/kg. Both parties accept USD 1,000 provisional value and a USD 200 deposit.


### I.2 Shortfall and delivery

The revised yield is 2,000 kg. The ceiling falls to 1,800 kg. Preserve the original 2,000 kg commitment, report 200 kg uncovered and freeze new sales. Both parties accept 1,800 kg for USD 900 with the entire deposit carried forward. LOT17 weighs 1,850 kg gross less 50 kg tare. Allocate all 1,800 kg to O17. No further stock is available.


### I.3 Accepted settlement

SH17 delivers 1,800 kg. Record 1,700 kg accepted and 100 kg rejected and returned under a signed final adjustment. Exclude USD 50 from produce charges. Invoice USD 850 produce plus USD 30 freight with zero example tax. Apply USD 200 once. USD 680 remains due. An illustrative 4,000 KHR per USD gives KHR 2,720,000 equivalent. Collect in one agreed currency only.


## Appendix J. Environment Variable and Configuration Specifications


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

Policy changes apply prospectively. Record effective time, reason and prior value.


## Appendix K. Business Document Templates


| Record | Required visible content |
|---|---|
| Harvest bulletin | Crop, variety, province, forecast range, last revision, ready flag and contact action |
| Reservation slip | Parties, pool reference, quantity, units, expiry, price and hold status |
| Purchase agreement | Parties, grade card, inspection method, delivery window, shortfall terms, deposit, cancellation, signatures and digest |
| Weigh ticket | Lot, scale, gross, tare, net, operator, time and correction reference |
| Delivery receipt | Shipment, lot quantities, parties, custody time, accepted and returned weights and proof |
| Settlement statement | Accepted lines, tax, freight, advances, adjustments, payment references and residual balance |

Generate localized printable copies. Distinguish drafts, signed revisions and superseded copies. Restrict private documents to authorized parties.


## Appendix L. Data Migration and Reconciliation Plan

Import organizations before farms, plots, seasons, approved supply and outstanding commitments. Validate UTF-8, source IDs, duplicates, units and date ranges in a dry run. Quarantine malformed rows with row-level reasons. Reconcile totals by seller, crop and currency against signed source controls. Require zero unexplained differences. Preserve source IDs for safe reruns.

Freeze source writes during final cutover. Take a restorable snapshot and reconcile opening advances independently. If totals differ, keep the target closed and resume the source. After live activity begins, reconcile intervening payments and handovers before any rollback.


## Appendix M. Outstanding Stakeholder Decisions and Assumptions


| Decision still pending | Accountable party | Gate |
|---|---|---|
| Pilot sellers, buyer types and eligible crops | Sponsor | Before onboarding |
| Reserve, minimum lot, hold and deposit policies | Trading lead | Before offers |
| Grade thresholds, scale tolerance, dispute period and crop loss allocation | Grower and buyer representatives | Before agreement signing |
| Electronic acceptance, trading terms, privacy and retention periods | Local advisers | Before live data |
| Merchant routing, refund policy, fee schedules, tax and FX | Finance and provider | Before live payments |
| Map access, coverage zones, carrier liability and COD remittance | Logistics lead | Before dispatch |
| Hosting, support hours, recovery tests and Khmer sign-off | Operations and QA | Before public launch |

All decisions require dated evidence. The sample transaction illustrates proposed behavior pending approval.


## Appendix N. Requirements Coverage Summary and Quality Control Report


### N.1 Coverage Summary (actual counts generated from the registry)


| Item | Count |
|---|---|
| Modules | 16 |
| Functional requirements (total) | 137 |
| — Mandatory | 137 |
| — Optional | 0 |
| Business rules | 42 |
| Non-functional requirements | 41 |
| Security requirements | 28 |
| Localization requirements | 6 |
| Database tables | 64 |
| Database columns (table-specific) | 432 |
| API resources | 65 |
| API endpoints | 390 |
| Permission codes | 198 |
| Roles | 11 |
| UI screens | 71 |
| Wireframes | 15 |
| Business workflows | 18 |
| Reports | 22 |
| Acceptance criteria (FR + NFR + SEC) | 206 |
| Given-When-Then test scenarios | 94 |
| Acceptance test cases (AT, one per FR) | 137 |
| Journal examples (all balanced) | 6 |
| Integration requirements | 0 |
| Figures (including wireframes) | 42 |

N.1 Coverage Summary (actual counts generated from the registry)


| Item | Count |
|---|---|
| Mandatory FRs with explicit GWT scenarios | 69 |
| Mandatory FRs without a UI screen (backend-only) | 0 |


### N.2 Internal Consistency Checks

The checks below were executed automatically by the document generator before export. "FAIL" items, if any, are listed with detail and are tracked in Appendix M.


| Check | Result | Detail |
|---|---|---|
| All foreign keys reference defined tables | Pass |  |
| No FLOAT/DOUBLE/REAL types in data dictionary | Pass |  |
| Monetary columns use exact NUMERIC types | Pass |  |
| Every document table has defined status transitions (Appendix H) | Pass |  |
| State diagram reservation_state uses only statuses defined for reservations | Pass |  |
| State diagram agreement_state uses only statuses defined for agreements | Pass |  |
| State diagram shipment_state uses only statuses defined for shipments | Pass |  |
| Resource table exists (65 items) | Pass |  |
| Every API permission code is granted to at least one role in the matrix | Pass |  |
| Business rule IDs unique | Pass | 42 rules |
| All API references in FRs resolve to defined endpoints | Pass | [] |
| All table references in FRs exist in the data dictionary | Pass | [] |
| All business-rule references in FRs exist | Pass | [] |
| FR IDs unique and sequential | Pass |  |
| All mandatory FRs use "The system shall" | Pass |  |
| All 16 modules have functional requirements | Pass |  |
| Every UI screen maps to at least one backend endpoint | Pass |  |
| All test-scenario traces resolve to endpoints or business rules | Pass | [] |
| Workflow WF-01 API references resolve | Pass |  |
| Workflow WF-01 traces to at least one FR | Pass |  |
| Workflow WF-02 API references resolve | Pass |  |

N.2 Internal Consistency Checks


| Check | Result | Detail |
|---|---|---|
| Workflow WF-02 traces to at least one FR | Pass |  |
| Workflow WF-03 API references resolve | Pass |  |
| Workflow WF-03 traces to at least one FR | Pass |  |
| Workflow WF-04 API references resolve | Pass |  |
| Workflow WF-04 traces to at least one FR | Pass |  |
| Workflow WF-05 API references resolve | Pass |  |
| Workflow WF-05 traces to at least one FR | Pass |  |
| Workflow WF-06 API references resolve | Pass |  |
| Workflow WF-06 traces to at least one FR | Pass |  |
| Workflow WF-07 API references resolve | Pass |  |
| Workflow WF-07 traces to at least one FR | Pass |  |
| Workflow WF-08 API references resolve | Pass |  |
| Workflow WF-08 traces to at least one FR | Pass |  |
| Workflow WF-09 API references resolve | Pass |  |
| Workflow WF-09 traces to at least one FR | Pass |  |
| Workflow WF-10 API references resolve | Pass |  |
| Workflow WF-10 traces to at least one FR | Pass |  |
| Workflow WF-11 API references resolve | Pass |  |
| Workflow WF-11 traces to at least one FR | Pass |  |
| Workflow WF-12 API references resolve | Pass |  |
| Workflow WF-12 traces to at least one FR | Pass |  |
| Workflow WF-13 API references resolve | Pass |  |
| Workflow WF-13 traces to at least one FR | Pass |  |
| Workflow WF-14 API references resolve | Pass |  |
| Workflow WF-14 traces to at least one FR | Pass |  |
| Workflow WF-15 API references resolve | Pass |  |
| Workflow WF-15 traces to at least one FR | Pass |  |
| Workflow WF-16 API references resolve | Pass |  |

N.2 Internal Consistency Checks


| Check | Result | Detail |
|---|---|---|
| Workflow WF-16 traces to at least one FR | Pass |  |
| Workflow WF-17 API references resolve | Pass |  |
| Workflow WF-17 traces to at least one FR | Pass |  |
| Workflow WF-18 API references resolve | Pass |  |
| Workflow WF-18 traces to at least one FR | Pass |  |
| All journal examples are balanced (Σ debit = Σ credit) | Pass | 6 examples checked |
| Every table appears in at least one module ERD | Pass |  |
| All ERD entities are defined tables | Pass |  |
| Every table appears exactly once in Section 10.2 | Pass |  |
| All report source tables are defined | Pass | [] |
| Every mandatory FR has an acceptance criterion | Pass |  |
| Every mandatory FR has an acceptance test case (AT) in the RTM | Pass | 137 AT cases |
| Every business rule is referenced by at least one FR or test | Pass |  |
| Every FR ID referenced in the document exists | Pass |  |
| Every API ID referenced in the document exists | Pass |  |
| Every business rule ID referenced in the document exists | Pass |  |
| Every UI screen ID referenced exists | Pass |  |
| Every test scenario ID referenced exists | Pass |  |
| Declared coverage counts equal registry counts | Pass | FR 137, BR 42, tables 64, endpoints 390, screens 71, workflows 18, reports 22, TS 94 |


### N.3 Backend-Only Requirements

These mandatory requirements have no dedicated screen because they are enforced in the backend or by infrastructure; they are verified through API and integration tests: .


## Appendix O. Mermaid Diagram Source

The rendered figures in this document were produced from the Mermaid definitions below. Keep them under version control with the requirement registry and re-render when the specification changes. Wireframes are produced from HTML mock-ups and are not Mermaid diagrams.


### O.context — System context of the KampuFarm Agricultural Marketplace, Harvest Forecasting & Farm-to-Market Trading System

flowchart TB

N0["Farmer or cooperative"]

N1["KampuFarm"]

N2["Business or consumer buyer"]

N3["Carrier and inspector"]

N4["Payment partner"]

N5["Telegram bot"]

N0 --> N1

N1 --> N2

N1 --> N3

N1 --> N4

N1 --> N5


### O.modules — Module dependency map

flowchart TB

N0["Farm"]

N1["Forecast"]

N2["Listing"]

N3["Reservation"]

N4["Agreement"]

N5["Actual lot"]

N6["Inspection"]

N7["Settlement"]

N8["Buyer alert"]

N0 --> N1

N1 --> N2

N2 --> N3

N3 --> N4

N4 --> N5

N5 --> N6

N6 --> N7

N1 --> N8


### O.erd_core — Conceptual ERD of core entities

erDiagram

organizations ||--o{ farms : ""

farms ||--o{ plots : ""

plots ||--o{ seasons : ""

seasons ||--o{ forecasts : ""

seasons ||--o{ supply_pools : ""

forecasts ||--o{ supply_pools : ""

supply_pools ||--o{ listings : ""

organizations ||--o{ listings : ""

listings ||--o{ reservations : ""

supply_pools ||--o{ reservations : ""

organizations ||--o{ reservations : ""

reservations ||--o{ orders : ""

organizations ||--o{ orders : ""

organizations ||--o{ orders : ""

reservations ||--o{ allocations : ""

lots ||--o{ allocations : ""

orders ||--o{ agreements : ""

seasons ||--o{ lots : ""

supply_pools ||--o{ lots : ""

lots ||--o{ inspections : ""

orders ||--o{ inspections : ""

inspections ||--o{ decisions : ""

orders ||--o{ payments : ""

orders ||--o{ invoices : ""


### O.erd_02 — ERD — Marketplace access

erDiagram

users ||--o{ memberships : ""

organizations ||--o{ memberships : ""

organizations ||--o{ verifications : ""

users |o--o{ verifications : ""


### O.erd_03 — ERD — Farms and cooperative mandates

erDiagram

organizations ||--o{ farms : ""

farms ||--o{ plots : ""

farms ||--o{ locations : ""

farms ||--o{ mandates : ""

organizations ||--o{ mandates : ""


### O.erd_04 — ERD — Crop seasons and field updates

erDiagram

plots ||--o{ seasons : ""

crops ||--o{ seasons : ""

users ||--o{ seasons : ""

seasons ||--o{ observations : ""

users ||--o{ observations : ""

seasons ||--o{ milestones : ""

users ||--o{ milestones : ""


### O.erd_05 — ERD — Harvest forecasting and capacity

erDiagram

users ||--o{ seasons : ""

seasons ||--o{ forecasts : ""

seasons ||--o{ supply_pools : ""

forecasts ||--o{ supply_pools : ""

supply_pools ||--o{ shortfalls : ""

agreements ||--o{ shortfalls : ""

forecasts ||--o{ readiness : ""

users ||--o{ readiness : ""


### O.erd_06 — ERD — Produce listings and discovery

erDiagram

organizations ||--o{ mandates : ""

supply_pools ||--o{ listings : ""

organizations ||--o{ listings : ""

mandates |o--o{ listings : ""

listings ||--o{ listing_media : ""

organizations |o--o{ searches : ""

users ||--o{ watchlists : ""


### O.erd_07 — ERD — Buyer demand and market prices

erDiagram

organizations ||--o{ listings : ""

organizations ||--o{ requests : ""

crops ||--o{ requests : ""

requests ||--o{ matches : ""

listings ||--o{ matches : ""

crops ||--o{ price_samples : ""

users |o--o{ price_samples : ""

crops ||--o{ price_bulletins : ""


### O.erd_08 — ERD — Offers and competitive bidding

erDiagram

organizations ||--o{ listings : ""

organizations ||--o{ requests : ""

listings ||--o{ offers : ""

organizations ||--o{ offers : ""

requests |o--o{ offers : ""

offers ||--o{ counters : ""

organizations ||--o{ counters : ""

listings ||--o{ auctions : ""

auctions ||--o{ bids : ""

organizations ||--o{ bids : ""


### O.erd_09 — ERD — Advance reservations and orders

erDiagram

supply_pools ||--o{ listings : ""

organizations ||--o{ listings : ""

listings ||--o{ reservations : ""

supply_pools ||--o{ reservations : ""

organizations ||--o{ reservations : ""

reservations ||--o{ orders : ""

organizations ||--o{ orders : ""

organizations ||--o{ orders : ""

orders ||--o{ order_lines : ""

listings ||--o{ order_lines : ""

reservations ||--o{ allocations : ""


### O.erd_10 — ERD — Farm purchase agreements

erDiagram

organizations ||--o{ orders : ""

organizations ||--o{ orders : ""

orders ||--o{ agreements : ""

agreements ||--o{ acceptances : ""

users ||--o{ acceptances : ""

organizations ||--o{ acceptances : ""

agreements ||--o{ amendments : ""

agreements ||--o{ schedules : ""


### O.erd_11 — ERD — Harvest lots and traceability

erDiagram

seasons ||--o{ supply_pools : ""

seasons ||--o{ lots : ""

supply_pools ||--o{ lots : ""

lots ||--o{ weighings : ""

lots ||--o{ movements : ""

lots ||--|{ lot_links : "has lines"

lots ||--o{ lot_links : ""


### O.erd_12 — ERD — Grading and quantity acceptance

erDiagram

lots ||--o{ inspections : ""

orders ||--o{ inspections : ""

users ||--o{ inspections : ""

inspections ||--o{ findings : ""

inspections ||--o{ decisions : ""

decisions ||--o{ disputes : ""

users ||--o{ disputes : ""

users ||--o{ disputes : ""


### O.erd_13 — ERD — Collection and delivery

erDiagram

orders ||--o{ shipments : ""

schedules |o--o{ shipments : ""

users |o--o{ shipments : ""

shipments ||--o{ cargo : ""

lots ||--o{ cargo : ""

shipments ||--o{ handoffs : ""

users ||--o{ handoffs : ""

shipments ||--o{ proofs : ""


### O.erd_14 — ERD — Deposits and final settlement

erDiagram

orders ||--o{ intents : ""

intents |o--o{ payments : ""

orders ||--o{ payments : ""

users |o--o{ payments : ""

orders ||--o{ invoices : ""

payments ||--o{ refunds : ""

users |o--o{ refunds : ""

users ||--o{ refunds : ""


### O.erd_15 — ERD — Reputation and case management

erDiagram

organizations ||--o{ orders : ""

organizations ||--o{ orders : ""

orders ||--o{ reviews : ""

users ||--o{ reviews : ""

organizations ||--o{ reviews : ""

organizations ||--o{ scores : ""

users ||--o{ complaints : ""

users ||--o{ complaints : ""

complaints ||--o{ appeals : ""

users ||--o{ appeals : ""

users |o--o{ appeals : ""


### O.erd_16 — ERD — Harvest alerts and Telegram

erDiagram

users ||--o{ subscriptions : ""

users ||--o{ notifications : ""

subscriptions |o--o{ notifications : ""

notifications ||--o{ deliveries : ""

orders ||--o{ chat_links : ""

users ||--o{ chat_links : ""


### O.erd_17 — ERD — Analytics and governance

erDiagram

users ||--o{ reports : ""

users ||--o{ audits : ""

reports ||--o{ exports : ""


### O.three_tier — Three-tier architecture with modular monolith backend

flowchart TB

N0["Web or Mini App"]

N1["FastAPI"]

N2["PostgreSQL"]

N3["Private objects"]

N4["Event worker"]

N5["Partner adapter"]

N0 --> N1

N1 --> N2

N1 --> N3

N2 --> N4

N4 --> N5


### O.deploy — Docker deployment architecture

flowchart TB

N0["TLS gateway"]

N1["Next.js"]

N2["FastAPI"]

N3["Private data"]

N4["Backup"]

N5["Worker"]

N0 --> N1

N1 --> N2

N2 --> N3

N3 --> N4

N5 --> N3


### O.auth — Authentication and token sequence

flowchart TB

N0["Phone or Telegram"]

N1["Verify identity"]

N2["Check organization"]

N3["Check trade party"]

N4["Allow or deny"]

N0 --> N1

N1 --> N2

N2 --> N3

N3 --> N4


### O.posting — Posting

flowchart TB

N0["Bank evidence"]

N1["Check reference"]

N2["Verify amount"]

N3["Apply receipt"]

N4["Notify parties"]

N5["Expired order"]

N6["Open review"]

N0 --> N1

N1 --> N2

N2 --> N3

N3 --> N4

N1 --> N5

N5 --> N6


### O.nav — Application navigation map (top-level sidebar groups)

flowchart LR

APP["KF"]

APP --> N0["Marketplace access > Users"]

APP --> N1["Marketplace access > Organizations"]

APP --> N2["Marketplace access > Memberships"]

APP --> N3["Marketplace access > Verifications"]

APP --> N4["Farms and cooperative mandates > Farms"]

APP --> N5["Farms and cooperative mandates > Plots"]

APP --> N6["Farms and cooperative mandates > Locations"]

APP --> N7["Farms and cooperative mandates > Mandates"]

APP --> N8["Crop seasons and field updates > Crops"]

APP --> N9["Crop seasons and field updates > Seasons"]

APP --> N10["Crop seasons and field updates > Observations"]

APP --> N11["Crop seasons and field updates > Milestones"]

APP --> N12["Harvest forecasting and capacity > Forecasts"]

APP --> N13["Harvest forecasting and capacity > Supply pools"]

APP --> N14["Harvest forecasting and capacity > Shortfalls"]

APP --> N15["Harvest forecasting and capacity > Readiness"]

APP --> N16["Produce listings and discovery > Listings"]

APP --> N17["Produce listings and discovery > Listing media"]

APP --> N18["Produce listings and discovery > Searches"]

APP --> N19["Produce listings and discovery > Watchlists"]

APP --> N20["Buyer demand and market prices > Requests"]

APP --> N21["Buyer demand and market prices > Matches"]

APP --> N22["Buyer demand and market prices > Price samples"]

APP --> N23["Buyer demand and market prices > Price bulletins"]

APP --> N24["Offers and competitive bidding > Offers"]

APP --> N25["Offers and competitive bidding > Counters"]

APP --> N26["Offers and competitive bidding > Auctions"]

APP --> N27["Offers and competitive bidding > Bids"]

APP --> N28["Advance reservations and orders > Reservations"]

APP --> N29["Advance reservations and orders > Orders"]

APP --> N30["Advance reservations and orders > Order lines"]

APP --> N31["Advance reservations and orders > Allocations"]

APP --> N32["Farm purchase agreements > Agreements"]

APP --> N33["Farm purchase agreements > Acceptances"]

APP --> N34["Farm purchase agreements > Amendments"]

APP --> N35["Farm purchase agreements > Schedules"]

APP --> N36["Harvest lots and traceability > Lots"]

APP --> N37["Harvest lots and traceability > Weighings"]

APP --> N38["Harvest lots and traceability > Movements"]

APP --> N39["Harvest lots and traceability > Lot links"]

APP --> N40["Grading and quantity acceptance > Inspections"]

APP --> N41["Grading and quantity acceptance > Findings"]

APP --> N42["Grading and quantity acceptance > Decisions"]

APP --> N43["Grading and quantity acceptance > Disputes"]

APP --> N44["Collection and delivery > Shipments"]

APP --> N45["Collection and delivery > Cargo"]

APP --> N46["Collection and delivery > Handoffs"]

APP --> N47["Collection and delivery > Proofs"]

APP --> N48["Deposits and final settlement > Intents"]

APP --> N49["Deposits and final settlement > Payments"]

APP --> N50["Deposits and final settlement > Invoices"]

APP --> N51["Deposits and final settlement > Refunds"]

APP --> N52["Reputation and case management > Reviews"]

APP --> N53["Reputation and case management > Scores"]

APP --> N54["Reputation and case management > Complaints"]

APP --> N55["Reputation and case management > Appeals"]

APP --> N56["Harvest alerts and Telegram > Subscriptions"]

APP --> N57["Harvest alerts and Telegram > Notifications"]

APP --> N58["Harvest alerts and Telegram > Deliveries"]

APP --> N59["Harvest alerts and Telegram > Chat links"]

APP --> N60["Analytics and governance > Reports"]

APP --> N61["Analytics and governance > Audits"]

APP --> N62["Analytics and governance > Events"]

APP --> N63["Analytics and governance > Exports"]

APP --> N65["Harvest forecasting and capacity > Harvest calendar"]

APP --> N66["Produce listings and discovery > Buyer discovery"]

APP --> N67["Advance reservations and orders > Commitment review"]

APP --> N68["Farm purchase agreements > Agreement history"]

APP --> N69["Harvest lots and traceability > Trace a consignment"]

APP --> N70["Deposits and final settlement > Trade reconciliation"]


### O.reservation_state — Reservations lifecycle

stateDiagram-v2

held --> confirmed

confirmed --> converted

held --> expired

held --> released

confirmed --> released


### O.agreement_state — Agreements lifecycle

stateDiagram-v2

draft --> submitted

submitted --> signed

signed --> active

active --> fulfilled

active --> cancelled

signed --> expired


### O.shipment_state — Shipments lifecycle

stateDiagram-v2

planned --> dispatched

dispatched --> delivered

dispatched --> failed

failed --> dispatched

failed --> returned
