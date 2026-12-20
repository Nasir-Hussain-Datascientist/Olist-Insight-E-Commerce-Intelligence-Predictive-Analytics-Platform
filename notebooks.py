"""Author six walkthrough notebooks (nbformat-4 JSON) and execute their code cells in-process (Jupyter is not installed).
Outputs are captured stdout text only; figures are embedded as markdown image links."""
import json, io, contextlib, os, traceback
from .config import ROOT

SETUP = """import os, sys, json, sqlite3, pathlib
import pandas as pd
ROOT = pathlib.Path.cwd().parent if pathlib.Path.cwd().name == 'notebooks' else pathlib.Path.cwd()
sys.path.insert(0, str(ROOT)); os.chdir(ROOT)
pd.set_option('display.width', 200); pd.set_option('display.max_columns', 30)
T = ROOT / 'reports' / 'tables'; con = sqlite3.connect(ROOT / 'data/warehouse/olist_dw.sqlite')
show = lambda df, n=15: print(df.head(n).round(3).to_string(index=False))"""

NB = {
"01_data_audit": [("md", "# 01 - Data audit & warehouse integrity\nRaw provenance, data-quality framework results, and grain/reconciliation proof (no fan-out)."), ("code", SETUP),
  ("code", "show(pd.read_csv(T/'raw_manifest.csv').drop(columns=['sha256','source']))"),
  ("code", "dq = pd.read_csv(T/'data_quality_report.csv'); print(len(dq), 'checks;', (dq.failures>0).sum(), 'with failures')\nshow(dq[dq.failures>0].sort_values('failures', ascending=False)[['check','records_examined','failures','failure_pct','severity']], 12)"),
  ("code", "for t in ['DimDate','DimGeography','DimCustomers','DimProducts','DimSellers','FactOrders','FactOrderItems','FactPayments','FactReviews']:\n    print(f'{t:15s}', con.execute(f'select count(*) from {t}').fetchone()[0])"),
  ("code", "raw_items = pd.read_csv(ROOT/'data/raw/olist_order_items_dataset.csv')\nprint('raw item price sum       ', round(raw_items.price.sum(),2))\nprint('FactOrderItems price sum  ', round(con.execute('select sum(price) from FactOrderItems').fetchone()[0],2))\nprint('FactOrders items_revenue  ', round(con.execute('select sum(items_revenue) from FactOrders').fetchone()[0],2))\nprint('-> equal sums prove order-grain pre-aggregation caused no double counting')"),
  ("code", "show(pd.read_csv(T/'sql_validation_results.csv'))")],
"02_eda": [("md", "# 02 - Exploratory analysis\nKPIs and the figures produced by `src/eda.py`. Full interpretation: `docs/eda_report.md`."), ("code", SETUP),
  ("code", "show(pd.read_csv(T/'sql/q01_kpi_summary.csv'))"), ("code", "show(pd.read_csv(T/'sql/q02_monthly_revenue_orders_aov.csv'), 24)"),
  ("code", "show(pd.read_csv(T/'sql/q17_category_revenue_pareto.csv'), 10)"), ("code", "show(pd.read_csv(T/'sql/q38_delivery_time_by_state.csv'), 10)"),
  ("code", "show(pd.read_csv(T/'sql/q44_review_by_delay_bucket.csv'))"),
  ("md", "![](../reports/figures/01_monthly_revenue_orders.png)\n![](../reports/figures/06_review_vs_lateness.png)\n![](../reports/figures/08_distance_effect.png)\n![](../reports/figures/09_cohort_retention.png)"),
  ("code", "e = pd.read_csv(T/'eda_findings.csv'); [print('-', r.title, '|', r.reveals[:160]) for r in e.itertuples()]")],
"03_customer_segmentation": [("md", "# 03 - Customer segmentation\nRFM, K-Means comparison, inactivity definition (not churn)."), ("code", SETUP),
  ("code", "print(json.dumps(json.load(open(T/'customer_inactivity_summary.json')), indent=1))"),
  ("code", "print('All-customer clustering (frequency degenerate):'); show(pd.read_csv(T/'kmeans_k_selection_all_customers.csv'))\nprint('One-time buyers (production):'); show(pd.read_csv(T/'kmeans_k_selection.csv'))"),
  ("code", "show(pd.read_csv(T/'customer_segment_profiles.csv').drop(columns='strategy'))"), ("md", "![](../reports/figures/21_customer_segments.png)\n![](../reports/figures/20_kmeans_k_selection.png)")],
"04_delivery_delay_model": [("md", "# 04 - Delivery delay prediction\nTwo prediction points; chronological split; leakage checks."), ("code", SETUP),
  ("code", "for pt in ['purchase','handover']:\n    print(pt, json.load(open(T/f'delivery_split_summary_{pt}.json')))"),
  ("code", "cols=['model','split','operating_point','precision','recall','f1','roc_auc','pr_auc','base_rate']\nfor pt in ['purchase','handover']:\n    print('==', pt); show(pd.read_csv(T/f'delivery_model_metrics_{pt}.csv')[cols], 12)"),
  ("code", "import joblib\nfrom src.features import LEAKY\nfor pt in ['purchase','handover']:\n    f = joblib.load(ROOT/f'models/delivery_delay_model_{pt}.joblib')['features']\n    print(pt, len(f), 'features; outcome columns present:', sorted(set(f) & LEAKY))"),
  ("code", "show(pd.read_csv(T/'delivery_feature_importance_handover.csv'), 10)"),
  ("md", "![](../reports/figures/30_delivery_model_evaluation_handover.png)\n![](../reports/figures/30_delivery_model_evaluation_purchase.png)")],
"05_forecasting": [("md", "# 05 - Weekly forecasting\nRolling-origin evaluation; naive baseline is hard to beat; projection is illustrative and unvalidated."), ("code", SETUP),
  ("code", "print(json.load(open(T/'forecast_summary.json')))"), ("code", "m = pd.read_csv(T/'forecast_metrics.csv'); show(m[(m.target=='orders')].sort_values(['h','RMSE']), 20)"),
  ("code", "show(pd.read_csv(T/'forecast_forward_projection.csv').drop(columns='note').query(\"target=='orders'\"))"), ("md", "![](../reports/figures/40_forecast_backtest.png)\n![](../reports/figures/41_forecast_projection.png)")],
"06_review_nlp": [("md", "# 06 - Portuguese review intelligence"), ("code", SETUP),
  ("code", "n = json.load(open(T/'nlp_summary.json')); print({k: n[k] for k in ['reviews_total','reviews_with_text','text_share_pct','proxy_counts']}); print(n['lexicon']); print({k: v for k, v in n['supervised'].items() if k not in ('test_report',)})"),
  ("code", "show(pd.read_csv(T/'nlp_complaint_themes.csv'))"), ("code", "show(pd.read_csv(T/'nlp_praise_themes.csv'))"), ("code", "show(pd.read_csv(T/'nlp_negative_topics.csv'))"),
  ("code", "show(pd.read_csv(T/'nlp_sentiment_by_score.csv'))"), ("md", "![](../reports/figures/50_review_themes.png)\n![](../reports/figures/51_sentiment_vs_score.png)")],
}

def build_and_execute():
    out = ROOT / "notebooks"; out.mkdir(exist_ok=True); cwd = os.getcwd(); summary = []
    os.chdir(ROOT)
    try:
        for name, cells in NB.items():
            ns = {"__name__": "__main__"}; ns_cwd = ROOT; nbcells = []; n = 0; errors = 0
            # in-process runner: emulate notebook cwd = notebooks/ for the setup cell
            os.chdir(ROOT / "notebooks")
            for kind, src in cells:
                if kind == "md": nbcells.append({"cell_type": "markdown", "metadata": {}, "source": src.splitlines(True)}); continue
                n += 1; buf = io.StringIO(); outs = []
                try:
                    with contextlib.redirect_stdout(buf): exec(compile(src, f"{name}[{n}]", "exec"), ns)
                except Exception: errors += 1; outs.append({"output_type": "error", "ename": "Error", "evalue": traceback.format_exc()[-400:], "traceback": []})
                if buf.getvalue(): outs.insert(0, {"output_type": "stream", "name": "stdout", "text": buf.getvalue().splitlines(True)})
                nbcells.append({"cell_type": "code", "metadata": {}, "execution_count": n, "outputs": outs, "source": src.splitlines(True)})
            nb = {"cells": nbcells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}, "language_info": {"name": "python"},
                  "executed_by": "in-process runner src/notebooks.py (Jupyter not installed); stdout text only"}, "nbformat": 4, "nbformat_minor": 5}
            json.dump(nb, open(out / f"{name}.ipynb", "w"), indent=1); summary.append((name, n, errors))
    finally: os.chdir(cwd)
    bad = [s for s in summary if s[2]]
    if bad: raise RuntimeError(f"Notebook cells failed: {bad}")
    return summary
