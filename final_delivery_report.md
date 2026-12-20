# Final Delivery Report

## 1. What was built
A complete analytics platform in `/home/claude/olist`: provenance-tracked raw layer; 70-check data-quality framework; ETL into a SQLite star-schema warehouse (5 dimensions, 4 facts, PK/FK/CHECK/12 indexes); 56 business SQL queries and 10 reconciliation validations; 12-chart EDA with 4-part interpretation; RFM + K-Means segmentation; delivery-delay models at two prediction points; low-review model; weekly demand forecasting; Portuguese review NLP; Power BI build package; 60 automated tests; 17-item documentation set.

## 2. What actually executed successfully
`python run_pipeline.py` ran all stages end-to-end from raw CSVs (stage log: `reports/tables/pipeline_run_log.csv`). Everything reported here is read from the produced files. **Not executed / not delivered:** PostgreSQL, DuckDB, XGBoost, statsmodels, Jupyter kernel execution, Streamlit, **Power BI PBIX** (see section 8/10).

## 3. Actual dataset dimensions
| table | file | size_bytes | row_count | column_count |
|---|---|---|---|---|
| orders | olist_orders_dataset.csv | 17654914 | 99441 | 8 |
| customers | olist_customers_dataset.csv | 9033957 | 99441 | 5 |
| items | olist_order_items_dataset.csv | 15438671 | 112650 | 7 |
| payments | olist_order_payments_dataset.csv | 5777138 | 103886 | 5 |
| reviews | olist_order_reviews_dataset.csv | 14451670 | 99224 | 7 |
| products | olist_products_dataset.csv | 2379446 | 32951 | 9 |
| sellers | olist_sellers_dataset.csv | 174703 | 3095 | 4 |
| geolocation | olist_geolocation_dataset.csv | 61273883 | 1000163 | 5 |
| category_translation | product_category_name_translation.csv | 2613 | 71 | 2 |
Warehouse: see `docs/database_schema.md`. Date span 2016-09 to 2018-10; continuous trading Jan 2017 - Aug 2018.

## 4. Data quality results
70 checks; 39 with failures; Critical-severity failures: 0; High: 3. Main issues: 610 products without category/attributes; 814 reused review IDs / 547 orders with several reviews; 189 orders with impossible timestamp ordering (flagged, excluded from delivery KPIs); 775 orders without items; 279 customer zips without coordinates; geolocation file 26.2% exact duplicates and inconsistent city spellings. No important record removed (only exact key duplicates). Details: `docs/data_quality_report.md`.

## 5. SQL deliverables
56 queries in 5 files (56 OK, total 11.0s), including CTEs, ranking, NTILE, LAG, running totals, cohorts, YoY/QoQ, haversine. 10/10 reconciliation validations pass (order/item/payment totals equal raw sums; no fan-out). `docs/sql_query_documentation.md`.

## 6. Model performance (test period, chronological split)
| Model | ROC-AUC | PR-AUC (base) | Precision / Recall / F1 | Verdict |
|---|---|---|---|---|
| A1 delivery delay at purchase (HistGB) | 0.576 | 0.050 (0.043) | 0.05 / 0.08 / 0.06 | **weak** (concept drift) |
| A2 delivery delay at handover (HistGB) | 0.833 | 0.484 (0.043) | 0.39 / 0.45 / 0.42 | useful ranking |
| D low review at delivery (HistGB) | 0.698 | 0.320 (0.096) | 0.46 / 0.29 / 0.35 | modest |
| C weekly orders, h=1 | - | - | MAE 184, RMSE 268, MAPE 12.9%, bias -30 (Naive best) | no method beats naive |
| B segmentation | silhouette 0.38 (k=3, one-time buyers) | | | 4 segments |
| NLP (TF-IDF+LR vs stars) | accuracy 94.3% (majority 75.7%) | | | agreement with stars only |
Disclosure: the A1 diagnosis used test-period statistics (documented in `docs/model_cards.md`); the original v1 results are preserved.

## 7. Key business discoveries
Headline R$13,494,401 revenue / 98,199 orders / 6.8% late / 4.12 stars. Late delivery cuts average rating from 4.29 to 2.27; delays spiked in Feb-Mar 2018; top 10% of sellers = 67.5% of revenue; only 3.04% repeat customers; "not received" is the top complaint; multi-seller orders rate 2.87 stars; AL/MA/PA/SE slowest, RJ/BA weak experience. Full register: `docs/business_insights_report.md`.

## 8. Dashboard deliverables
**PBIX created: NO.** Power BI Desktop is not available (Linux sandbox), so no `.pbix` exists and none was verified. Delivered instead: 20 BI-ready tables (`dashboards/powerbi/data/`), 20 Power Query scripts, 61 DAX measures (hand-written, unvalidated in Desktop), relationship spec, 6-page build guide with slicers/drill-through/tooltips/navigation, and SQL-computed reference values for post-build validation.

## 9. Tests
**60 passed, 0 failed, 0 errors, 60 total** (74.7s). All tests pass.. One test was tightened during development after a false positive (substring match on `recent14d_delivery_days`, a legitimate as-of feature); this is documented, not hidden. Full list: `docs/test_results.md`.

## 10. Outstanding limitations
1. No PBIX; DAX/M untested in Desktop. 2. SQLite instead of PostgreSQL; XGBoost/LightGBM/statsmodels/DuckDB/Jupyter/Streamlit unavailable. 3. Purchase-time delay model is weak; handover model's test > validation PR-AUC is regime-dependent. 4. Forecast: ~1.6 years of weekly data, no seasonality learnable, intervals empirical from 26-33 errors, projection beyond data end is unvalidated. 5. Churn cannot be defined; "inactive >180d" only. 6. NLP validated only against star proxy; text covers 41% of reviews; hand-written lexicon/stop-words. 7. Review score at order level = latest review only. 8. No cost/margin data, so no financial benefits quantified. 9. Data are 2016-2018 and not representative of today. 10. Multi-seller partial-delivery explanation is an untested hypothesis. 11. Notebooks executed by a lightweight runner (text outputs only). 12. Git repository structure prepared but nothing committed or pushed.

## 11. Exact paths to final deliverables (root: `/home/claude/olist`)
| Path | Exists | Size |
|---|---|---|
| `README.md` | yes | 4 KB |
| `requirements.txt` | yes | 1 KB |
| `.env.example` | yes | 0 KB |
| `.gitignore` | yes | 0 KB |
| `config/logging.yaml` | yes | 0 KB |
| `run_pipeline.py` | yes | 4 KB |
| `run_tests.py` | yes | 2 KB |
| `data/warehouse/olist_dw.sqlite` | yes | 146,919 KB |
| `sql/ddl/01_schema.sql` | yes | 6 KB |
| `sql/01_revenue_and_orders.sql` | yes | 7 KB |
| `sql/02_payments_products_sellers.sql` | yes | 9 KB |
| `sql/03_customers.sql` | yes | 7 KB |
| `sql/04_delivery_and_reviews.sql` | yes | 6 KB |
| `sql/05_geography_advanced.sql` | yes | 4 KB |
| `sql/validation/v01_reconciliation.sql` | yes | 2 KB |
| `reports/executive_summary.pdf` | yes | 180 KB |
| `dashboards/powerbi/measures.dax` | yes | 8 KB |
| `dashboards/powerbi/model_relationships.md` | yes | 2 KB |
| `dashboards/powerbi/IMPLEMENTATION_GUIDE.md` | yes | 6 KB |
| `dashboards/powerbi/BI_Reference_Values.csv` | yes | 1 KB |
| `dashboards/powerbi/power_query/` | yes | 21 files |
| `dashboards/powerbi/data/` | yes | 20 files |
| `models/delivery_delay_model_purchase.joblib` | yes | 759 KB |
| `models/delivery_delay_model_handover.joblib` | yes | 770 KB |
| `models/low_review_model.joblib` | yes | 394 KB |
| `reports/figures/` | yes | 25 files |
| `reports/tables/` | yes | 35 files |
| `notebooks/` | yes | 6 files |
| `docs/business_requirements.md` | yes | 3 KB |
| `docs/project_scope.md` | yes | 2 KB |
| `docs/technical_architecture.md` | yes | 3 KB |
| `docs/data_dictionary.md` | yes | 19 KB |
| `docs/data_quality_report.md` | yes | 10 KB |
| `docs/etl_documentation.md` | yes | 3 KB |
| `docs/database_schema.md` | yes | 8 KB |
| `docs/sql_query_documentation.md` | yes | 8 KB |
| `docs/eda_report.md` | yes | 8 KB |
| `docs/model_cards.md` | yes | 7 KB |
| `docs/model_evaluation_report.md` | yes | 9 KB |
| `docs/customer_segmentation_report.md` | yes | 3 KB |
| `docs/customer_review_report.md` | yes | 5 KB |
| `docs/business_insights_report.md` | yes | 6 KB |
| `docs/powerbi_user_guide.md` | yes | 1 KB |
| `docs/deployment_guide.md` | yes | 2 KB |
| `docs/reproducibility.md` | yes | 1 KB |
| `docs/test_results.md` | yes | 7 KB |
