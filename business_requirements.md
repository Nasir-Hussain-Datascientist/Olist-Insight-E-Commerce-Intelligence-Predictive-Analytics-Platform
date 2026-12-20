# Business Requirements Document (BRD)

**Project:** Enterprise E-Commerce Intelligence & Predictive Analytics Platform  **Client:** large e-commerce marketplace (data: Olist public dataset, 2016-2018)  **Role:** external analytics consultancy

## 1. Objectives
| # | Business question | Delivered by | Evidence location |
|---|---|---|---|
| BR-01 | Revenue and sales performance | SQL q01-q12, EDA 1, Dashboard 1-2 | `reports/tables/sql/`, `docs/eda_report.md` |
| BR-02 | Customer purchasing behaviour | SQL q28-q37, EDA 9-10 | `docs/customer_segmentation_report.md` |
| BR-03 | Segmentation and retention | RFM + K-Means, cohorts | `docs/customer_segmentation_report.md` |
| BR-04 | Product & category performance | SQL q17-q21 | `docs/business_insights_report.md` |
| BR-05 | Seller performance | SQL q22-q27, BI_SellerPerformance | `docs/business_insights_report.md` |
| BR-06 | Delivery & logistics efficiency | SQL q38-q50, q54; Model A | `docs/model_evaluation_report.md` |
| BR-07 | Customer satisfaction | SQL q42-q45; Model D; NLP | `docs/customer_review_report.md` |
| BR-08 | Future sales & demand | Model C weekly forecasts | `docs/model_evaluation_report.md` |
| BR-09 | Operational risks | Delivery-risk models, seller late rates | `docs/business_insights_report.md` |
| BR-10 | Data-driven decisions | Recommendations register | `docs/business_insights_report.md` |

## 2. Stakeholders
Executive management (KPIs, Dashboard 1), Commercial/category managers (Dashboard 2), CRM/marketing (Dashboard 3, segments), Logistics & seller-management (Dashboard 4-5), Customer experience (Dashboard 6), BI/data engineering (warehouse, pipeline).

## 3. Functional requirements
FR-1 raw-data preservation with provenance; FR-2 reproducible ETL with quality gates; FR-3 star-schema warehouse with keys/indexes; FR-4 >=40 validated SQL queries; FR-5 EDA with interpretation per chart; FR-6 customer analytics; FR-7 four predictive models with leakage control and chronological validation; FR-8 Portuguese review analytics; FR-9 Power BI model, DAX, Power Query and guides; FR-10 tests and documentation.

## 4. Non-functional requirements
Reproducibility (seeded, scripted end-to-end), auditability (every number traceable to a file), honesty (no fabricated results; limitations recorded), modularity, no committed credentials.

## 5. Business rules adopted (defaults chosen by professional judgement)
| Rule | Definition |
|---|---|
| Revenue | SUM(item price) for orders not `canceled`/`unavailable` with >=1 item; freight reported separately |
| Customer | `customer_unique_id` (person), not `customer_id` (per order) |
| Late delivery | delivered DATE later than promised DATE; only orders with delivered status and coherent timestamps |
| Low review | score <= 2 |
| Inactive customer | no purchase for > 180 days before snapshot; this is NOT labelled churn |
| Forecast window | complete Monday-start weeks 2017-01-02 to 2018-08-13 |

## 6. Constraints & assumptions
Historical 2016-2018 data only; no cost, margin, marketing or seller-contract data, so **no financial benefits are estimated**. Review text is Portuguese. Environment had no network/PostgreSQL/Power BI Desktop (see `docs/project_scope.md`).
