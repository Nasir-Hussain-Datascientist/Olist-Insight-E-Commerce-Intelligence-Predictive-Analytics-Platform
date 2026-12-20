# ETL Documentation

Entry point: `python run_pipeline.py` (stages ingest -> quality -> etl -> sql -> eda -> customer -> models -> nlp -> powerbi -> docs).

## 1. Ingestion (`src/ingest.py`)
Verifies all 9 files exist, computes SHA-256, size and row counts, and writes `reports/tables/raw_manifest.csv`.

| table | file | size_bytes | row_count | column_count | sha256_prefix |
|---|---|---|---|---|---|
| orders | olist_orders_dataset.csv | 17654914 | 99441 | 8 | 8df58ef3d2d7 |
| customers | olist_customers_dataset.csv | 9033957 | 99441 | 5 | 983a422239e1 |
| items | olist_order_items_dataset.csv | 15438671 | 112650 | 7 | 0bc4d068c4fe |
| payments | olist_order_payments_dataset.csv | 5777138 | 103886 | 5 | 4f713964f281 |
| reviews | olist_order_reviews_dataset.csv | 14451670 | 99224 | 7 | 012b61c7593e |
| products | olist_products_dataset.csv | 2379446 | 32951 | 9 | 3e6569628a17 |
| sellers | olist_sellers_dataset.csv | 174703 | 3095 | 4 | 1f643d2b9503 |
| geolocation | olist_geolocation_dataset.csv | 61273883 | 1000163 | 5 | b514f6fc991b |
| category_translation | product_category_name_translation.csv | 2613 | 71 | 2 | a81f0d1f27b2 |

## 2. Cleaning & transformation rules (`src/etl.py`)
| Step | Rule | Rationale |
|---|---|---|
| Types | Timestamps parsed with `errors='coerce'`; ISO text stored | SQLite has no timestamp type |
| Duplicates | Dropped on natural keys only: orders.order_id, items(order,item), payments(order,seq), reviews(review_id,order_id) | Source `review_id` repeats across orders so is not a key |
| Customers | Person grain = `customer_unique_id`; city/state/zip from latest order | `customer_id` is per-order |
| Geography | Geolocation reduced to 1 row/zip prefix: out-of-Brazil points removed, median lat/lng, modal normalised city/state | 1,000,163 raw rows with ~26% exact duplicates and mixed spellings |
| Products | Category translated to English; missing -> `unknown`; untranslated -> Portuguese name; volume derived; no imputation | Avoid fabricating attributes |
| Orders | Items/payments/reviews pre-aggregated to order grain before joining | Prevent double counting |
| Reviews | Latest review (by answer time) feeds FactOrders.review_score; all reviews kept in FactReviews | 547 orders have multiple reviews |
| Delivery metrics | Computed only when status=delivered and timestamps coherent (`has_valid_delivery`) | Impossible sequences excluded from KPIs, **not deleted** |
| Late flag | `date(delivered) > date(estimated)` | Promise is day-granular |
| Missing values | Left NULL and documented; no silent drops | Brief requirement |

## 3. Load (`load_warehouse`)
DDL (`sql/ddl/01_schema.sql`) is executed first (PK/FK/CHECK/indexes), then dimensions and facts are loaded in dependency order with `PRAGMA foreign_keys=ON`; `PRAGMA foreign_key_check` must return zero rows or the load fails.

## 4. Logging & errors
`config/logging.yaml` -> console + `logs/pipeline.log`. Stage failures raise and abort `run_pipeline.py` with a non-zero exit code; the stage status table is written to `reports/tables/pipeline_run_log.csv`.

## 5. Data-quality gate summary
70 checks executed; 39 flagged at least one record; 0 Critical findings with failures. Full report: `docs/data_quality_report.md`.
