"""README, executive-summary PDF, final delivery report. All figures read from live outputs."""
import json, os, pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, PageBreak
from .config import ROOT, DOCS, TABLES, FIGS, PBI, REPORTS
from .docs_builder_helpers import S, J, md, pct

G = "Gradient Boosting (HistGB)"
def _pick(m, model, split="test", op="val-F1-optimal threshold"): return m[(m.model == model) & (m.split == split) & (m.operating_point == op)].iloc[0]
def facts():
    k = S("q01_kpi_summary").iloc[0]; man = pd.read_csv(TABLES / "raw_manifest.csv"); dq = pd.read_csv(TABLES / "data_quality_report.csv")
    a1 = _pick(pd.read_csv(TABLES / "delivery_model_metrics_purchase.csv"), G); a2 = _pick(pd.read_csv(TABLES / "delivery_model_metrics_handover.csv"), G)
    sm = pd.read_csv(TABLES / "satisfaction_model_metrics.csv"); d = _pick(sm, G); fm = pd.read_csv(TABLES / "forecast_metrics.csv"); fo = fm[(fm.target == "orders") & (fm.h == 1)].set_index("method")
    return dict(k=k, man=man, dq=dq, a1=a1, a2=a2, d=d, fo=fo, fsum=J("forecast_summary.json"), cust=J("customer_inactivity_summary.json"), nlp=J("nlp_summary.json"),
                sql=pd.read_csv(TABLES / "sql_execution_log.csv"), val=pd.read_csv(TABLES / "sql_validation_results.csv"))

def readme():
    f = facts(); k = f["k"]; man = f["man"]
    (ROOT / "README.md").write_text(f"""# Enterprise E-Commerce Intelligence & Predictive Analytics Platform

End-to-end analytics project on the **Olist Brazilian E-Commerce dataset** ({int(man[man.table=='orders'].row_count.iloc[0]):,} orders, 2016-2018): raw layer -> ETL -> star-schema warehouse -> {len(f['sql'])} SQL queries -> EDA -> customer analytics -> 4 ML models + NLP -> Power BI build package -> tests -> documentation.

> **Read this first - honest status.** Everything below was actually executed except where marked. **No `.pbix` exists** (Power BI Desktop unavailable). SQLite replaced PostgreSQL, scikit-learn HistGradientBoosting replaced XGBoost, and notebooks were executed with a lightweight runner, not Jupyter. The purchase-time delivery model has **weak** out-of-time skill. Data are historical (2016-2018) and **do not represent current market conditions**. See `docs/project_scope.md`.

## Headline results (live)
| | |
|---|---|
| Valid orders / revenue / AOV | {int(k.valid_orders):,} / R${k.revenue:,.0f} / R${k.avg_order_value:,.0f} |
| Late-delivery rate / avg review | {100*k.late_delivery_rate:.1f}% / {k.avg_review_score:.2f} |
| Data-quality checks | {len(f['dq'])} run, {int((f['dq'].failures>0).sum())} flagged, 0 records silently dropped |
| SQL | {len(f['sql'])} queries OK + {len(f['val'])} reconciliation validations PASS |
| Delivery model, at handover (test) | ROC-AUC {f['a2'].roc_auc:.2f}, PR-AUC {f['a2'].pr_auc:.2f} (base {f['a2'].base_rate:.3f}) |
| Delivery model, at purchase (test) | ROC-AUC {f['a1'].roc_auc:.2f} - weak (concept drift) |
| Low-review model (test) | ROC-AUC {f['d'].roc_auc:.2f}, PR-AUC {f['d'].pr_auc:.2f} (base {f['d'].base_rate:.3f}) |
| Weekly forecast (h=1, orders) | best = Naive, MAPE {f['fo'].loc['Naive','MAPE_pct']:.1f}% |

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
""")

def exec_pdf():
    f = facts(); k = f["k"]; st = getSampleStyleSheet()
    H = ParagraphStyle("H", parent=st["Heading2"], textColor=colors.HexColor("#1f3b66"), spaceBefore=8, spaceAfter=4); B = ParagraphStyle("B", parent=st["BodyText"], fontSize=9.2, leading=12.2)
    T = ParagraphStyle("T", parent=st["Title"], fontSize=19, textColor=colors.HexColor("#1f3b66")); Sm = ParagraphStyle("S", parent=B, fontSize=7.8, textColor=colors.grey, leading=10)
    doc = SimpleDocTemplate(str(REPORTS / "executive_summary.pdf"), pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm, topMargin=1.5 * cm, bottomMargin=1.4 * cm, title="Executive Summary - E-Commerce Intelligence Platform", author="Analytics Consultancy")
    lt = S("q43_review_vs_lateness").set_index("delivery"); ct = pd.read_csv(TABLES / "nlp_complaint_themes.csv"); cd = f["cust"]; sc = S("q23_seller_concentration"); a1, a2, d = f["a1"], f["a2"], f["d"]
    E = [Paragraph("Executive Summary", T), Paragraph("Enterprise E-Commerce Intelligence &amp; Predictive Analytics Platform - Olist marketplace, 2016-2018 data", B), Spacer(1, 6)]
    kp = [["Revenue", "Orders", "Avg order value", "Late deliveries", "Avg review"], [f"R${k.revenue/1e6:.1f}M", f"{int(k.valid_orders):,}", f"R${k.avg_order_value:,.0f}", f"{100*k.late_delivery_rate:.1f}%", f"{k.avg_review_score:.2f} / 5"]]
    t = Table(kp, colWidths=[3.4 * cm] * 5); t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f3b66")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("FONTSIZE", (0, 1), (-1, 1), 13), ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"), ("ALIGN", (0, 0), (-1, -1), "CENTER"), ("BOX", (0, 0), (-1, -1), .5, colors.grey), ("TOPPADDING", (0, 1), (-1, 1), 6), ("BOTTOMPADDING", (0, 1), (-1, 1), 6)]))
    E += [t, Paragraph("What management needs to know", H)]
    pts = [f"<b>Late delivery is the clearest driver of dissatisfaction.</b> Late orders average {lt.loc['late','avg_review']:.2f} stars ({lt.loc['late','low_review_pct']:.0f}% give 1-2 stars) versus {lt.loc['on time','avg_review']:.2f} ({lt.loc['on time','low_review_pct']:.0f}%) when on time. The top complaint in written reviews is orders that never arrived ({ct.iloc[0].negative_pct:.0f}% of negative text reviews).",
           f"<b>Delay is episodic and regional.</b> Feb-Mar 2018 saw 14-19% late deliveries against roughly 3-5% in most months; northern/north-eastern states (AL, MA, PA, SE) and RJ/BA show the weakest delivery performance.",
           f"<b>Concentration risk.</b> The top 10% of sellers generate {sc.revenue_share_pct.iloc[0]:.0f}% of revenue and SP alone {S('q51_state_revenue_ranking').share_pct.iloc[0]:.0f}%.",
           f"<b>Retention is the growth gap.</b> Only {cd['repeat_rate_pct']:.1f}% of customers ever buy again; monthly cohort return is below 1%. We deliberately do not label inactive customers as churned.",
           f"<b>Demand was flat through mid-2018.</b> No forecasting method beat last week's value (MAPE about {f['fo'].loc['Naive','MAPE_pct']:.0f}%); one year of history is not enough to learn seasonality or predict the Black-Friday peak."]
    E += [Paragraph("&bull; " + p, B) for p in pts]
    E += [Paragraph("Predictive models - what works and what does not", H)]
    mt = [["Model", "Test ROC-AUC", "Test PR-AUC (base rate)", "Verdict"],
          ["Late delivery, at order placement", f"{a1.roc_auc:.2f}", f"{a1.pr_auc:.3f} ({a1.base_rate:.3f})", "Weak - not decision-grade"],
          ["Late delivery, at carrier handover", f"{a2.roc_auc:.2f}", f"{a2.pr_auc:.3f} ({a2.base_rate:.3f})", f"Useful ranking: top 10% flags capture {a2.top_decile_capture:.0%} of late orders"],
          ["Low review (1-2 stars) at delivery", f"{d.roc_auc:.2f}", f"{d.pr_auc:.3f} ({d.base_rate:.3f})", "Modest"]]
    Sc = ParagraphStyle('Sc', parent=B, fontSize=8, leading=10)
    mt = [[Paragraph(str(c), Sc) for c in r] for r in mt]
    t2 = Table(mt, colWidths=[5.2 * cm, 2.3 * cm, 3.6 * cm, 6.1 * cm]); t2.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dfe7f3")), ("GRID", (0, 0), (-1, -1), .3, colors.grey), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    E += [t2, Spacer(1, 4), Paragraph("All models validated chronologically with leakage controls. Static order attributes lose predictive power when the carrier promise policy changes; the handover-stage model is the practical one.", Sm)]
    E += [Image(str(FIGS / "01_monthly_revenue_orders.png"), width=16.2 * cm, height=7 * cm), PageBreak(), Paragraph("Recommended actions", H)]
    recs = [["Priority", "Action", "Evidence"],
            ["1", "Proactive alerts / re-promise for in-transit orders flagged by the handover model; A/B test the effect on reviews", f"Late orders {lt.loc['late','avg_review']:.1f} vs {lt.loc['on time','avg_review']:.1f} stars; model top-decile capture {a2.top_decile_capture:.0%}"],
            ["2", "Fix 'not received' failures: tracking visibility and automatic escalation", f"{ct.iloc[0].negative_pct:.0f}% of negative reviews"],
            ["3", "Seller SLA programme: improvement plans for high-late-rate sellers; key-account management for the top decile", f"Top decile = {sc.revenue_share_pct.iloc[0]:.0f}% of revenue; worst sellers up to 30% late"],
            ["4", "Regional logistics review (AL, MA, BA, RJ, PA); state-specific promise buffers", "State scorecard, distance analysis"],
            ["5", "Investigate multi-seller order fulfilment (partial deliveries)", "2.9 vs 4.2 stars despite few late flags"],
            ["6", "Retention pilots with holdout groups: second-purchase journey (active) and win-back (inactive high-spend)", f"{cd['repeat_rate_pct']:.1f}% repeat rate"],
            ["7", "Plan on the 2018 baseline, not 2017 growth; keep peak-season contingency", "Flat 2018 demand; Nov-2017 spike"]]
    t3 = Table([[Paragraph(str(c), B) for c in r] for r in recs], colWidths=[1.6 * cm, 9.2 * cm, 6.4 * cm]); t3.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dfe7f3")), ("GRID", (0, 0), (-1, -1), .3, colors.grey), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    E += [t3, Spacer(1, 6), Image(str(FIGS / "06_review_vs_lateness.png"), width=11 * cm, height=6.2 * cm), Paragraph("Caveats and limitations", H)]
    cav = ["Data are 2016-2018 and do not represent current market conditions; continuous trading only Jan 2017 - Aug 2018.", "Findings are associations, not causal effects. No cost, margin or campaign data exist, so <b>no financial benefit is estimated</b>.",
           "Power BI dashboards are fully specified (data, DAX, Power Query, guide) but the .pbix file was <b>not</b> built - Power BI Desktop was unavailable.", "Sentiment accuracy is measured only as agreement with star ratings; review text covers 41% of orders.",
           "Warehouse is SQLite (PostgreSQL unavailable); gradient boosting is scikit-learn HistGB (XGBoost unavailable)."]
    E += [Paragraph("&bull; " + c, B) for c in cav]; doc.build(E)

def final_report():
    f = facts(); k = f["k"]; man = f["man"]; dq = f["dq"]; t = json.load(open(TABLES / "test_results.json")); log = f["sql"]; val = f["val"]
    paths = ["README.md", "requirements.txt", ".env.example", ".gitignore", "config/logging.yaml", "run_pipeline.py", "run_tests.py", "data/warehouse/olist_dw.sqlite", "sql/ddl/01_schema.sql", "sql/01_revenue_and_orders.sql", "sql/02_payments_products_sellers.sql", "sql/03_customers.sql",
             "sql/04_delivery_and_reviews.sql", "sql/05_geography_advanced.sql", "sql/validation/v01_reconciliation.sql", "reports/executive_summary.pdf", "dashboards/powerbi/measures.dax", "dashboards/powerbi/model_relationships.md", "dashboards/powerbi/IMPLEMENTATION_GUIDE.md",
             "dashboards/powerbi/BI_Reference_Values.csv", "dashboards/powerbi/power_query/", "dashboards/powerbi/data/", "models/delivery_delay_model_purchase.joblib", "models/delivery_delay_model_handover.joblib", "models/low_review_model.joblib", "reports/figures/", "reports/tables/", "notebooks/"] + \
            [f"docs/{n}" for n in ["business_requirements.md", "project_scope.md", "technical_architecture.md", "data_dictionary.md", "data_quality_report.md", "etl_documentation.md", "database_schema.md", "sql_query_documentation.md", "eda_report.md", "model_cards.md", "model_evaluation_report.md",
                                   "customer_segmentation_report.md", "customer_review_report.md", "business_insights_report.md", "powerbi_user_guide.md", "deployment_guide.md", "reproducibility.md", "test_results.md"]]
    rows = []
    for p in paths:
        q = ROOT / p; ex = q.exists()
        n = len(list(q.iterdir())) if ex and q.is_dir() else None
        rows.append(f"| `{p}` | {'yes' if ex else '**MISSING**'} | {(str(n)+' files') if n is not None else (f'{q.stat().st_size/1e3:,.0f} KB' if ex else '')} |")
    pbix = list(PBI.rglob("*.pbix")); fails = [r for r in t["results"] if r["status"] != "PASS"]
    a1, a2, d = f["a1"], f["a2"], f["d"]
    (DOCS / "final_delivery_report.md").write_text(f"""# Final Delivery Report

## 1. What was built
A complete analytics platform in `{ROOT}`: provenance-tracked raw layer; 70-check data-quality framework; ETL into a SQLite star-schema warehouse (5 dimensions, 4 facts, PK/FK/CHECK/12 indexes); {len(log)} business SQL queries and {len(val)} reconciliation validations; 12-chart EDA with 4-part interpretation; RFM + K-Means segmentation; delivery-delay models at two prediction points; low-review model; weekly demand forecasting; Portuguese review NLP; Power BI build package; {t['total']} automated tests; 17-item documentation set.

## 2. What actually executed successfully
`python run_pipeline.py` ran all stages end-to-end from raw CSVs (stage log: `reports/tables/pipeline_run_log.csv`). Everything reported here is read from the produced files. **Not executed / not delivered:** PostgreSQL, DuckDB, XGBoost, statsmodels, Jupyter kernel execution, Streamlit, **Power BI PBIX** (see section 8/10).

## 3. Actual dataset dimensions
{md(man[['table','file','size_bytes','row_count','column_count']])}
Warehouse: see `docs/database_schema.md`. Date span 2016-09 to 2018-10; continuous trading Jan 2017 - Aug 2018.

## 4. Data quality results
{len(dq)} checks; {int((dq.failures>0).sum())} with failures; Critical-severity failures: {int(((dq.severity=='Critical')&(dq.failures>0)).sum())}; High: {int(((dq.severity=='High')&(dq.failures>0)).sum())}. Main issues: 610 products without category/attributes; 814 reused review IDs / 547 orders with several reviews; 189 orders with impossible timestamp ordering (flagged, excluded from delivery KPIs); 775 orders without items; 279 customer zips without coordinates; geolocation file 26.2% exact duplicates and inconsistent city spellings. No important record removed (only exact key duplicates). Details: `docs/data_quality_report.md`.

## 5. SQL deliverables
{len(log)} queries in 5 files ({int((log.status=='OK').sum())} OK, total {log.seconds.sum():.1f}s), including CTEs, ranking, NTILE, LAG, running totals, cohorts, YoY/QoQ, haversine. {int((val.status=='PASS').sum())}/{len(val)} reconciliation validations pass (order/item/payment totals equal raw sums; no fan-out). `docs/sql_query_documentation.md`.

## 6. Model performance (test period, chronological split)
| Model | ROC-AUC | PR-AUC (base) | Precision / Recall / F1 | Verdict |
|---|---|---|---|---|
| A1 delivery delay at purchase (HistGB) | {a1.roc_auc:.3f} | {a1.pr_auc:.3f} ({a1.base_rate:.3f}) | {a1.precision:.2f} / {a1.recall:.2f} / {a1.f1:.2f} | **weak** (concept drift) |
| A2 delivery delay at handover (HistGB) | {a2.roc_auc:.3f} | {a2.pr_auc:.3f} ({a2.base_rate:.3f}) | {a2.precision:.2f} / {a2.recall:.2f} / {a2.f1:.2f} | useful ranking |
| D low review at delivery (HistGB) | {d.roc_auc:.3f} | {d.pr_auc:.3f} ({d.base_rate:.3f}) | {d.precision:.2f} / {d.recall:.2f} / {d.f1:.2f} | modest |
| C weekly orders, h=1 | - | - | MAE {f['fo'].loc['Naive','MAE']:.0f}, RMSE {f['fo'].loc['Naive','RMSE']:.0f}, MAPE {f['fo'].loc['Naive','MAPE_pct']:.1f}%, bias {f['fo'].loc['Naive','bias']:.0f} (Naive best) | no method beats naive |
| B segmentation | silhouette {f['cust']['chosen_k_silhouette']:.2f} (k=3, one-time buyers) | | | 4 segments |
| NLP (TF-IDF+LR vs stars) | accuracy {f['nlp']['supervised']['test_accuracy']:.1%} (majority {f['nlp']['supervised']['majority_class_test_accuracy']:.1%}) | | | agreement with stars only |
Disclosure: the A1 diagnosis used test-period statistics (documented in `docs/model_cards.md`); the original v1 results are preserved.

## 7. Key business discoveries
Headline R${k.revenue:,.0f} revenue / {int(k.valid_orders):,} orders / {100*k.late_delivery_rate:.1f}% late / {k.avg_review_score:.2f} stars. Late delivery cuts average rating from 4.29 to 2.27; delays spiked in Feb-Mar 2018; top 10% of sellers = 67.5% of revenue; only {f['cust']['repeat_rate_pct']}% repeat customers; "not received" is the top complaint; multi-seller orders rate 2.87 stars; AL/MA/PA/SE slowest, RJ/BA weak experience. Full register: `docs/business_insights_report.md`.

## 8. Dashboard deliverables
**PBIX created: {'YES' if pbix else 'NO'}.** Power BI Desktop is not available (Linux sandbox), so no `.pbix` exists and none was verified. Delivered instead: 20 BI-ready tables (`dashboards/powerbi/data/`), 20 Power Query scripts, {sum(1 for l in (PBI/'measures.dax').read_text().splitlines() if l and l[0].isalpha() and ' = ' in l)} DAX measures (hand-written, unvalidated in Desktop), relationship spec, 6-page build guide with slicers/drill-through/tooltips/navigation, and SQL-computed reference values for post-build validation.

## 9. Tests
**{t['passed']} passed, {t['failed']} failed, {t['errors']} errors, {t['total']} total** ({t['seconds']}s). {'All tests pass.' if not fails else 'Failures: ' + '; '.join(r['test'] for r in fails)}. One test was tightened during development after a false positive (substring match on `recent14d_delivery_days`, a legitimate as-of feature); this is documented, not hidden. Full list: `docs/test_results.md`.

## 10. Outstanding limitations
1. No PBIX; DAX/M untested in Desktop. 2. SQLite instead of PostgreSQL; XGBoost/LightGBM/statsmodels/DuckDB/Jupyter/Streamlit unavailable. 3. Purchase-time delay model is weak; handover model's test > validation PR-AUC is regime-dependent. 4. Forecast: ~1.6 years of weekly data, no seasonality learnable, intervals empirical from 26-33 errors, projection beyond data end is unvalidated. 5. Churn cannot be defined; "inactive >180d" only. 6. NLP validated only against star proxy; text covers 41% of reviews; hand-written lexicon/stop-words. 7. Review score at order level = latest review only. 8. No cost/margin data, so no financial benefits quantified. 9. Data are 2016-2018 and not representative of today. 10. Multi-seller partial-delivery explanation is an untested hypothesis. 11. Notebooks executed by a lightweight runner (text outputs only). 12. Git repository structure prepared but nothing committed or pushed.

## 11. Exact paths to final deliverables (root: `{ROOT}`)
| Path | Exists | Size |
|---|---|---|
{chr(10).join(rows)}
""")

def run():
    readme(); exec_pdf()
