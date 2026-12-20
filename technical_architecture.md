# Technical Architecture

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
