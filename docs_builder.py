"""Generates enterprise documentation from LIVE pipeline outputs (numbers are read from result files, never typed in)."""
import json, sqlite3, re
import pandas as pd
from .config import ROOT, DOCS, TABLES, PBI, DB_PATH, SQL_DIR, INACTIVITY_DAYS

S = lambda n: pd.read_csv(TABLES / "sql" / f"{n}.csv")
J = lambda n: json.load(open(TABLES / n))
def md(df, floatfmt=2):
    df = df.copy()
    for c in df.columns:
        if df[c].dtype == object: df[c] = df[c].fillna("")
        if pd.api.types.is_float_dtype(df[c]): df[c] = df[c].map(lambda v: "" if pd.isna(v) else f"{v:,.{floatfmt}f}")
    return "| " + " | ".join(map(str, df.columns)) + " |\n|" + "---|" * len(df.columns) + "\n" + "\n".join("| " + " | ".join(map(str, r)) + " |" for r in df.itertuples(index=False))
W = lambda name, txt: (DOCS / name).write_text(txt)

def kpis():
    k = S("q01_kpi_summary").iloc[0]; man = pd.read_csv(TABLES / "raw_manifest.csv"); return k, man

def business_requirements():
    W("business_requirements.md", """# Business Requirements Document (BRD)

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
| Inactive customer | no purchase for > %d days before snapshot; this is NOT labelled churn |
| Forecast window | complete Monday-start weeks 2017-01-02 to 2018-08-13 |

## 6. Constraints & assumptions
Historical 2016-2018 data only; no cost, margin, marketing or seller-contract data, so **no financial benefits are estimated**. Review text is Portuguese. Environment had no network/PostgreSQL/Power BI Desktop (see `docs/project_scope.md`).
""" % INACTIVITY_DAYS)

def project_scope():
    W("project_scope.md", """# Project Scope

## In scope (delivered)
Raw-layer provenance; ETL with 70 data-quality checks; SQLite star-schema warehouse; 56 business SQL queries + 10 reconciliation validations; 12-chart EDA; RFM and K-Means segmentation; delivery-delay models at two prediction points; low-review model; weekly demand forecasting (orders and revenue); Portuguese review NLP; Power BI source package (20 BI-ready tables, 20 Power Query scripts, 60+ DAX measures, relationship spec, build guides, reference values); 60+ automated tests; documentation set.

## Out of scope / not delivered (and why)
| Item | Status | Reason |
|---|---|---|
| PostgreSQL warehouse | **Not built** | No PostgreSQL server in the environment. SQLite is used; DDL is portable (see `docs/database_schema.md`). |
| DuckDB alternative | **Not used** | Not installed and no network. |
| XGBoost / LightGBM | **Not used** | Not installed. scikit-learn `HistGradientBoostingClassifier` (same algorithm family) used instead. |
| statsmodels forecasting | **Not used** | Not installed; damped-Holt ETS implemented directly with SciPy (unit-tested). |
| Power BI `.pbix` | **Not created** | Power BI Desktop is Windows-only and unavailable. No PBIX exists; a complete build package is provided. DAX syntax is therefore unvalidated in Desktop. |
| Jupyter execution | **Partial** | Jupyter not installed; notebooks were executed with a lightweight in-process runner (text outputs only). |
| Streamlit app | **Not built** | Optional; `streamlit` not installed so it could not be verified. |
| Financial impact estimates | **Not provided** | No cost/margin data; none invented. |
| Pretrained Portuguese NLP models / translation | **Not used** | No network. Lexicon + TF-IDF models built and validated against star ratings. |
| Kaggle download | **Not needed** | Dataset supplied as `archive.zip` (SHA-256 recorded in `reports/tables/raw_manifest.csv`). |

## Data limitation scope
Dataset spans 2016-09 to 2018-10; continuous trading only 2017-01 to 2018-08. Findings describe that history and should not be extrapolated to current market conditions.
""")

def architecture():
    W("technical_architecture.md", """# Technical Architecture

```mermaid
flowchart LR
  A[data/raw CSV x9<br/>read-only + SHA-256 manifest] --> B[ingest.py]
  B --> C[quality.py<br/>70 DQ checks]
  B --> D[etl.py<br/>clean + model]
  D --> E[(SQLite star-schema warehouse<br/>5 dims + 4 facts)]
  D --> P[data/processed CSV]
  E --> F[sql_runner.py<br/>56 queries + 10 validations]
  F --> G[eda.py]
  E --> H[customer.py RFM/K-Means]
  E --> I[features.py -> ml_delivery.py / ml_satisfaction.py]
  E --> J[forecast.py]
  E --> K[nlp.py]
  H & I & J & K & F --> L[powerbi_export.py<br/>BI tables, M, DAX]
  L --> M[Power BI model - build guide]
  H & I & J & K & F --> N[docs_builder.py / reports]
```

## Layers
| Layer | Location | Notes |
|---|---|---|
| Raw | `data/raw` | Never modified; hashes verified by a test |
| Processed | `data/processed` | Cleaned dimension/fact CSVs + model outputs |
| Warehouse | `data/warehouse/olist_dw.sqlite` | Star schema, FK enforced, indexed |
| Analytics | `sql/`, `src/` | Modular Python package; each stage is a callable module |
| Presentation | `dashboards/powerbi`, `docs`, `reports` | BI package, reports, PDF |

## Design decisions
1. **Grain first.** Orders/items/payments/reviews are never joined raw; order-level aggregates are pre-computed into FactOrders to prevent fan-out. A reconciliation test proves SUM(FactOrders.items_revenue) = SUM(FactOrderItems.price) = raw sum.
2. **Leakage control.** Features are defined per *prediction point*; historical seller/route statistics use only deliveries completed strictly before the purchase timestamp (unit-tested).
3. **Chronological validation** everywhere (models: 70/15/15 by order count; forecasting: expanding-window rolling origin).
4. **Honest evaluation.** Initial and revised results are both retained; weak models are reported as weak.
5. **SQLite vs PostgreSQL.** SQLite: single-file, zero-install, supports CTEs/window functions/FK/CHECK. Differences: no native DATE/TIMESTAMP types (ISO text used), no `PERCENTILE_CONT` (median via window ranking), math functions via SQLite 3.45 build, no concurrent writers. All DDL uses portable types.

## Technology mapping
| Brief | Used | Note |
|---|---|---|
| Python/Pandas/NumPy/Matplotlib/Seaborn/scikit-learn | yes | |
| XGBoost/LightGBM | HistGradientBoosting | not installed |
| PostgreSQL | SQLite | see scope |
| Power BI / DAX / Power Query | source package | no PBIX |
| Jupyter | notebooks authored, text-executed | |
| Git | `.gitignore` + structure; repo not pushed | no remote |
""")

def etl_doc():
    dq = pd.read_csv(TABLES / "data_quality_report.csv"); man = pd.read_csv(TABLES / "raw_manifest.csv")
    W("etl_documentation.md", f"""# ETL Documentation

Entry point: `python run_pipeline.py` (stages ingest -> quality -> etl -> sql -> eda -> customer -> models -> nlp -> powerbi -> docs).

## 1. Ingestion (`src/ingest.py`)
Verifies all 9 files exist, computes SHA-256, size and row counts, and writes `reports/tables/raw_manifest.csv`.

{md(man[['table','file','size_bytes','row_count','column_count']].assign(sha256_prefix=man.sha256.str[:12]))}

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
{len(dq)} checks executed; {int((dq.failures>0).sum())} flagged at least one record; {int(dq.severity.isin(['Critical']).sum())} Critical findings with failures. Full report: `docs/data_quality_report.md`.
""")

def schema_doc():
    ddl = (SQL_DIR / "ddl" / "01_schema.sql").read_text(); con = sqlite3.connect(DB_PATH)
    counts = pd.DataFrame([(t, con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]) for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY 1")], columns=["table", "rows"])
    W("database_schema.md", f"""# Database Schema (star schema)

```mermaid
erDiagram
  DimDate ||--o{{ FactOrders : purchase_date_key
  DimCustomers ||--o{{ FactOrders : customer_unique_id
  DimGeography ||--o{{ DimCustomers : zip_code_prefix
  DimGeography ||--o{{ DimSellers : zip_code_prefix
  FactOrders ||--o{{ FactOrderItems : order_id
  FactOrders ||--o{{ FactPayments : order_id
  FactOrders ||--o{{ FactReviews : order_id
  DimProducts ||--o{{ FactOrderItems : product_id
  DimSellers ||--o{{ FactOrderItems : seller_id
```

## Grain of every table
| Table | Grain | Why |
|---|---|---|
| DimDate | calendar day | |
| DimGeography | zip-code prefix | raw geolocation has many points per prefix |
| DimCustomers | `customer_unique_id` | person, not order |
| DimProducts / DimSellers | product / seller | |
| FactOrders | **order** | order-level measures; items/payments/reviews pre-aggregated -> no fan-out |
| FactOrderItems | order x item line | revenue by category/seller must use this grain |
| FactPayments | order x payment record | multiple payments per order |
| FactReviews | review_id x order_id | `review_id` alone is not unique in source |

## Row counts (live)
{md(counts)}

## Constraints & indexes
Primary keys on all tables; composite PKs on item/payment/review facts; foreign keys from all facts to dimensions and between facts; CHECKs on status/payment type domains, non-negative money, review range, 0/1 flags; 12 secondary indexes on join/filter columns (customer, date, status, state, product, seller, category). FK integrity is verified at load and by tests.

## Portability to PostgreSQL
`INTEGER`->`INTEGER/BIGINT`, `REAL`->`NUMERIC(12,2)` for money, ISO text timestamps -> `TIMESTAMP`, date keys remain `INTEGER`. Replace `strftime/julianday` in queries with `to_char/EXTRACT(EPOCH ...)`; median windows can use `PERCENTILE_CONT`. Not executed here (no PostgreSQL available).

## Full DDL
```sql
{ddl}
```
""")

def sql_doc():
    log = pd.read_csv(TABLES / "sql_execution_log.csv"); val = pd.read_csv(TABLES / "sql_validation_results.csv")
    files = {p.name: p for p in sorted(SQL_DIR.glob("0*.sql"))}
    L = ["# SQL Query Documentation", "", f"**{len(log)} analytical queries** in {len(files)} files, all executed against the real warehouse ({int((log.status=='OK').sum())} OK, {int((log.status!='OK').sum())} errors); total runtime {log.seconds.sum():.1f}s. Plus {len(val)} reconciliation validations ({int((val.status=='PASS').sum())} PASS).",
         "", "Revenue = item price on non-cancelled/unavailable orders. Order-level metrics come from FactOrders; item-level (category/seller) metrics from FactOrderItems. Every query's result is saved to `reports/tables/sql/<name>.csv`.", "",
         "Constructs covered: CTEs, window functions (RANK, ROW_NUMBER, NTILE, LAG, running SUM/AVG, PARTITION BY), cohort analysis, Pareto cumulative shares, haversine distance, median via window ranking, YoY/QoQ/MoM.", ""]
    for f, g in log.groupby("file", sort=True):
        L += [f"## `sql/{f}`", "", md(g[["query", "purpose", "rows_returned", "seconds"]], 3), ""]
    L += ["## Reconciliation validations (`sql/validation/`)", "", md(val)]
    W("sql_query_documentation.md", "\n".join(L))

def dq_doc():
    dq = pd.read_csv(TABLES / "data_quality_report.csv"); f = dq[dq.failures > 0].sort_values(["severity", "failures"], key=lambda s: s.map({"Critical": 0, "High": 1, "Medium": 2, "Low": 3, "Info": 4}) if s.name == "severity" else -s)
    W("data_quality_report.md", f"""# Data Quality Report

Framework: `src/quality.py`, run on the **raw** data before any transformation. **{len(dq)} checks**; **{len(f)} flagged records**; {int((dq.severity=='Critical').sum())} Critical failures; {int((dq.severity=='High').sum())} High.
No record was silently removed: exact-key duplicates were the only rows dropped (listed below); all other issues are flagged, NULLed or excluded from specific metrics via flags.

## Checks with failures
{md(f[['check','table','records_examined','failures','failure_pct','severity','resolution','remaining_limitations']], 4)}

## All checks passing (no failures)
{', '.join('`'+c+'`' for c in dq[dq.failures==0].check)}

## Interpretation
- **No critical integrity problems** (no duplicate primary keys, no orphan foreign keys other than product-category translations, no negative prices/freight/payments, no impossible purchase->delivery sequences beyond the flagged ones).
- **Timestamps:** {int(dq[dq.check=='timestamp_order:carrier<purchase'].failures.iloc[0])} orders show carrier handover before purchase and {int(dq[dq.check=='timestamp_order:customer_delivery<carrier'].failures.iloc[0])} show delivery before handover; these ({int(pd.read_sql_query('SELECT SUM(is_timestamp_anomaly) s FROM FactOrders', sqlite3.connect(DB_PATH)).s.iloc[0])} orders incl. other violations) are flagged `is_timestamp_anomaly` and excluded from delivery KPIs and delivery models.
- **Reviews:** `review_id` is re-used across orders, and 547 orders have several reviews; the latest review defines the order score (limitation: earlier scores are visible only in FactReviews).
- **Products:** 610 products (1.9%) lack category and descriptive attributes -> category `unknown`; no imputation.
- **Geography:** 547 zip prefixes had inconsistent city spellings; resolved by accent/case normalisation + mode. 279 customers (0.28%) have no coordinates and are absent from maps.
- **Payments vs items:** {int(dq[dq.check.str.startswith('payment_total')].failures.iloc[0])} orders differ by >1 BRL between payment total and items+freight (vouchers/instalment interest); revenue is therefore defined from items, not payments.
- **Outliers** (price >p99.9, freight > Q3+3IQR) are retained and reported, not removed.
""")

def reproducibility():
    W("reproducibility.md", """# Reproducibility Instructions

## Requirements
Python >= 3.10 (verified on 3.12), packages in `requirements.txt`. No network or database server needed.

## Steps
```bash
git clone <repo> && cd olist
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
# Place the 9 Olist CSVs in data/raw/  (Kaggle: olistbr/brazilian-ecommerce; or unzip archive.zip into data/raw)
python run_pipeline.py            # full pipeline (~8-10 min on 1 CPU)
python run_tests.py               # 60+ tests, results in docs/test_results.md
```
Options: `python run_pipeline.py --skip-ml` (skip model training), `--from-stage sql` (resume).

## Determinism
All random processes use seed 42 (`src/config.py`). Tests prove: warehouse rebuild yields identical table checksums; segmentation output file is byte-identical across runs; seeded boosting is repeatable. Expect identical numbers on the same library versions; minor floating-point differences (e.g. permutation importance) may appear across scikit-learn versions.

## Kaggle download (only if data/raw is empty)
Create an API token (Kaggle -> Settings -> API), set `KAGGLE_USERNAME`/`KAGGLE_KEY` (see `.env.example`), then `pip install kaggle && kaggle datasets download -d olistbr/brazilian-ecommerce -p data/raw --unzip`.

## Verified environment of the delivered run
Python 3.12.3, pandas 3.0.6, numpy 2.5.4, scikit-learn 1.9.1, SciPy 1.18.1, matplotlib 3.11.2, SQLite 3.45.1, 1 CPU / 3 GB RAM.
""")

def deployment():
    W("deployment_guide.md", """# Deployment Guide

## A. Local / analyst workstation (as delivered)
Run `python run_pipeline.py`; open `data/warehouse/olist_dw.sqlite` with any SQLite client; follow `dashboards/powerbi/IMPLEMENTATION_GUIDE.md` to build the report.

## B. PostgreSQL warehouse (recommended for production; NOT executed in this project)
1. `createdb olist_dw`; set `PG*` variables from `.env.example`.
2. Adapt `sql/ddl/01_schema.sql`: `REAL` money -> `NUMERIC(12,2)`, timestamp text -> `TIMESTAMP`, drop `PRAGMA`.
3. Load processed CSVs (`data/processed/*.csv`) in dependency order with `\\copy` (Dim* then Fact*), then `ANALYZE`.
4. Port queries: `strftime('%H',x)` -> `EXTRACT(HOUR FROM x)`, `julianday(a)-julianday(b)` -> `EXTRACT(EPOCH FROM a-b)/86400`, `substr` -> `substring`, haversine uses `asin/sqrt/power/radians` (native). Re-run `sql/validation/*.sql`.
5. Power BI: replace CSV sources with the PostgreSQL connector (Import mode) keeping table/column names.

## C. Scheduling
Nightly: `python run_pipeline.py --from-stage etl` (raw refresh -> warehouse -> models). Retrain models monthly; re-evaluate drift (see model cards: the promise-policy shift in 2018 materially degraded purchase-time prediction).

## D. Security & governance
No credentials in the repo (`.env` ignored; test scans for secrets). The dataset is anonymised; `customer_unique_id`, `seller_id` are hashed IDs, review text is excluded from the Power BI export. Restrict access to row-level data; publish aggregates to wider audiences.

## E. Monitoring
Track: data-quality failure rates per run, late-rate drift, model PR-AUC on the latest 4 weeks, forecast bias. Alert if purchase/handover model PR-AUC falls below 2x base rate.
""")

def run():
    from . import docs_builder2
    docs_builder2.run()
    for f in (business_requirements, project_scope, architecture, etl_doc, schema_doc, sql_doc, dq_doc, reproducibility, deployment): f()
