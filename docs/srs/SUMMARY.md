# SRS extraction summary — ICT_BMC_KampuFarm_SRS_v1.0

- Source: `ICT_BMC_KampuFarm_SRS_v1.0.docx`

## Record counts
- acceptance_criterion: 206
- api_endpoint: 390
- api_summary: 16
- business_rule: 42
- db_columns: 496
- db_table_index: 64
- error_code: 9
- functional_requirement: 137
- glossary: 11
- module_summary: 16
- navigation: 71
- nfr: 41
- other: 202
- rbac_matrix: 11
- report: 22
- report_logic: 22
- role: 11
- security: 28
- state_transition: 20
- traceability: 137
- ui_mapping: 71
- ui_screen: 71
- ui_sitemap: 71
- workflow: 234

## Modules (build briefs in `modules/`)
- **M01 Marketplace access** → `modules/M01-marketplace-access.md` (8 functional requirements, 2 business rules, 4 db tables (27 columns), 1 status transitions, 30 api endpoints, 4 ui screens, 8 acceptance criteria, 8 traceability)
- **M02 Farms and cooperative mandates** → `modules/M02-farms-and-cooperative-mandates.md` (8 functional requirements, 3 business rules, 4 db tables (28 columns), 24 api endpoints, 4 ui screens, 8 acceptance criteria, 8 traceability)
- **M03 Crop seasons and field updates** → `modules/M03-crop-seasons-and-field-updates.md` (8 functional requirements, 2 business rules, 4 db tables (26 columns), 1 status transitions, 23 api endpoints, 4 ui screens, 8 acceptance criteria, 8 traceability)
- **M04 Harvest forecasting and capacity** → `modules/M04-harvest-forecasting-and-capacity.md` (10 functional requirements, 3 business rules, 4 db tables (36 columns), 2 status transitions, 26 api endpoints, 5 ui screens, 10 acceptance criteria, 10 traceability)
- **M05 Produce listings and discovery** → `modules/M05-produce-listings-and-discovery.md` (9 functional requirements, 2 business rules, 4 db tables (35 columns), 1 status transitions, 24 api endpoints, 5 ui screens, 9 acceptance criteria, 9 traceability)
- **M06 Buyer demand and market prices** → `modules/M06-buyer-demand-and-market-prices.md` (8 functional requirements, 3 business rules, 4 db tables (37 columns), 1 status transitions, 24 api endpoints, 4 ui screens, 8 acceptance criteria, 8 traceability)
- **M07 Offers and competitive bidding** → `modules/M07-offers-and-competitive-bidding.md` (9 functional requirements, 3 business rules, 4 db tables (30 columns), 2 status transitions, 27 api endpoints, 4 ui screens, 9 acceptance criteria, 9 traceability)
- **M08 Advance reservations and orders** → `modules/M08-advance-reservations-and-orders.md` (9 functional requirements, 3 business rules, 4 db tables (34 columns), 2 status transitions, 30 api endpoints, 5 ui screens, 9 acceptance criteria, 9 traceability)
- **M09 Farm purchase agreements** → `modules/M09-farm-purchase-agreements.md` (9 functional requirements, 3 business rules, 4 db tables (31 columns), 2 status transitions, 27 api endpoints, 5 ui screens, 9 acceptance criteria, 9 traceability)
- **M10 Harvest lots and traceability** → `modules/M10-harvest-lots-and-traceability.md` (9 functional requirements, 2 business rules, 4 db tables (32 columns), 20 api endpoints, 5 ui screens, 9 acceptance criteria, 9 traceability)
- **M11 Grading and quantity acceptance** → `modules/M11-grading-and-quantity-acceptance.md` (8 functional requirements, 3 business rules, 4 db tables (31 columns), 2 status transitions, 22 api endpoints, 4 ui screens, 8 acceptance criteria, 8 traceability)
- **M12 Collection and delivery** → `modules/M12-collection-and-delivery.md` (8 functional requirements, 2 business rules, 4 db tables (30 columns), 1 status transitions, 20 api endpoints, 4 ui screens, 8 acceptance criteria, 8 traceability)
- **M13 Deposits and final settlement** → `modules/M13-deposits-and-final-settlement.md` (9 functional requirements, 4 business rules, 4 db tables (37 columns), 3 status transitions, 23 api endpoints, 5 ui screens, 9 acceptance criteria, 9 traceability)
- **M14 Reputation and case management** → `modules/M14-reputation-and-case-management.md` (8 functional requirements, 2 business rules, 4 db tables (26 columns), 2 status transitions, 26 api endpoints, 4 ui screens, 8 acceptance criteria, 8 traceability)
- **M15 Harvest alerts and Telegram** → `modules/M15-harvest-alerts-and-telegram.md` (9 functional requirements, 3 business rules, 4 db tables (29 columns), 26 api endpoints, 4 ui screens, 9 acceptance criteria, 9 traceability)
- **M16 Analytics and governance** → `modules/M16-analytics-and-governance.md` (8 functional requirements, 2 business rules, 4 db tables (27 columns), 18 api endpoints, 4 ui screens, 8 acceptance criteria, 8 traceability)

- Roles: ADM=Platform administrator, FARM=Farmer, BUY=Buyer, INS=Quality inspector, DSP=Dispatcher, FIN=Finance officer, MOD=Marketplace moderator, AUD=Marketplace auditor, SYS=Service worker, COOP=Cooperative agent, DRV=Delivery driver
- RBAC matrix rows: 11; column codes → modules: {"IAM": "M01", "FAR": "M02", "CRP": "M03", "HVT": "M04", "MKT": "M05", "SRC": "M06", "NEG": "M07", "RES": "M08", "AGR": "M09", "LOT": "M10", "QLT": "M11", "LOG": "M12", "PAY": "M13", "RAT": "M14", "ALT": "M15", "GOV": "M16"}
- 202 rows in unrecognised tables (kind 'other') — see full.md