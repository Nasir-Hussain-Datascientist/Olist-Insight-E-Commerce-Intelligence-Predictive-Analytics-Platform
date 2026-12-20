# Enterprise E-Commerce Intelligence & Predictive Analytics Platform

End-to-end analytics project on the **Olist Brazilian E-Commerce dataset** (99,441 orders, 2016-2018): raw layer -> ETL -> star-schema warehouse -> 56 SQL queries -> EDA -> customer analytics -> 4 ML models + NLP -> Power BI build package -> tests -> documentation.

> **Read this first - honest status.** Everything below was actually executed except where marked. **No `.pbix` exists** (Power BI Desktop unavailable). SQLite replaced PostgreSQL, scikit-learn HistGradientBoosting replaced XGBoost, and notebooks were executed with a lightweight runner, not Jupyter. The purchase-time delivery model has **weak** out-of-time skill. Data are historical (2016-2018) and **do not represent current market conditions**. See `docs/project_scope.md`.

## Headline results (live)
| | |
|---|---|
| Valid orders / revenue / AOV | 98,199 / R$13,494,401 / R$137 |
| Late-delivery rate / avg review | 6.8% / 4.12 |
| Data-quality checks | 70 run, 39 flagged, 0 records silently dropped |
| SQL | 56 queries OK + 10 reconciliation validations PASS |
| Delivery model, at handover (test) | ROC-AUC 0.83, PR-AUC 0.48 (base 0.043) |
| Delivery model, at purchase (test) | ROC-AUC 0.58 - weak (concept drift) |
| Low-review model (test) | ROC-AUC 0.70, PR-AUC 0.32 (base 0.096) |
| Weekly forecast (h=1, orders) | best = Naive, MAPE 12.9% |

## Quick start
```bash
pip install -r requirements.txt
# put the 9 Olist CSVs in data/raw/ (unzip archive.zip there)
python run_pipeline.py      # everything, ~10 min
python run_tests.py         # automated tests -> docs/test_results.md
```

## Repository layout
```
data/raw | processed | warehouse   raw CSVs (read-only) | cleaned tables + model outputs | SQLite star schema
src/        ingest, quality, etl, sql_runner, eda, customer, features, ml_delivery, ml_satisfaction, forecast, nlp, powerbi_export, dictionary, docs
sql/        ddl/, 01-05 analytic query files (56 queries), validation/
notebooks/  6 walkthrough notebooks (text-executed)
models/     trained models (.joblib; git-ignored)
dashboards/powerbi/  data/ (BI tables), power_query/, measures.dax, model_relationships.md, IMPLEMENTATION_GUIDE.md
reports/    figures/, tables/, executive_summary.pdf
tests/      unit, data/SQL validation, model, integration, reproducibility
docs/       all documentation (index below)
config/     logging.yaml          .env.example  .gitignore  requirements.txt
```

## Documentation index
Business requirements `docs/business_requirements.md` | Scope `docs/project_scope.md` | Architecture `docs/technical_architecture.md` | Data dictionary `docs/data_dictionary.md` | Data quality `docs/data_quality_report.md` | ETL `docs/etl_documentation.md` | Schema `docs/database_schema.md` | SQL `docs/sql_query_documentation.md` | EDA `docs/eda_report.md` | Model cards `docs/model_cards.md` | Evaluation `docs/model_evaluation_report.md` | Segmentation `docs/customer_segmentation_report.md` | Reviews NLP `docs/customer_review_report.md` | Insights `docs/business_insights_report.md` | Executive summary `reports/executive_summary.pdf` | Power BI `docs/powerbi_user_guide.md`, `dashboards/powerbi/IMPLEMENTATION_GUIDE.md` | Deployment `docs/deployment_guide.md` | Reproducibility `docs/reproducibility.md` | Tests `docs/test_results.md` | Final report `docs/final_delivery_report.md`

## Data source & licence
Olist Brazilian E-Commerce Public Dataset (Kaggle, CC BY-NC-SA 4.0 per Kaggle listing). No credentials or personal data are committed; identifiers in the dataset are anonymised hashes.
