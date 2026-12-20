# Project Scope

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
