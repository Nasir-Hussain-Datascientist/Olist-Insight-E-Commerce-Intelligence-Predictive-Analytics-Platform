"""Builds dashboards/olist_dashboard.html: ONE self-contained file (no CDN, no network). Data are read from the real warehouse/result files."""
import json, re, sqlite3, pandas as pd
from .config import DB_PATH, TABLES, PBI, ROOT, DOCS
T = lambda n: pd.read_csv(TABLES / n); S = lambda n: T(f"sql/{n}.csv"); r2 = lambda v, n=2: None if pd.isna(v) else round(float(v), n)
def data():
    con = sqlite3.connect(DB_PATH)
    ms = pd.read_sql_query("""SELECT d.year_month m, o.customer_state s, COUNT(*) o, SUM(items_revenue) r, SUM(freight_total) f, SUM(has_valid_delivery) dv, SUM(CASE WHEN has_valid_delivery=1 THEN is_late END) lt,
      SUM(review_score) rs, COUNT(review_score) rn, SUM(CASE WHEN has_valid_delivery=1 THEN delivery_days END) dd FROM FactOrders o JOIN DimDate d ON d.date_key=o.purchase_date_key
      WHERE order_status NOT IN ('canceled','unavailable') AND item_count>0 AND d.year_month BETWEEN '2017-01' AND '2018-08' GROUP BY 1,2""", con)
    mo = sorted(ms.m.unique()); st = sorted(ms.s.unique())
    cat = {}
    for y in ["All", "2017", "2018"]:
        w = "" if y == "All" else f"AND d.year={y}"
        c = pd.read_sql_query(f"""SELECT p.category_en c, SUM(i.price) r, COUNT(DISTINCT i.order_id) o FROM FactOrderItems i JOIN FactOrders x ON x.order_id=i.order_id JOIN DimProducts p ON p.product_id=i.product_id
          JOIN DimDate d ON d.date_key=i.purchase_date_key WHERE x.order_status NOT IN ('canceled','unavailable') {w} GROUP BY 1 ORDER BY 2 DESC LIMIT 12""", con); cat[y] = [[a, round(b), int(c_)] for a, b, c_ in c.values]
    sel = pd.read_csv(PBI / "data/BI_SellerPerformance.csv").query("orders>=30").sort_values("revenue", ascending=False).head(150)
    co = S("q31_cohort_retention"); pv = co.pivot(index="cohort", columns="months_since_first", values="retention_pct").iloc[:, 1:]
    wk = pd.read_csv(PROCESSED := ROOT / "data/processed/weekly_series.csv", parse_dates=["week"]); bt = pd.read_csv(ROOT / "data/processed/forecast_backtest_h1.csv", parse_dates=["week"]); fw = T("forecast_forward_projection.csv")
    fc = {}
    for tg in ["orders", "revenue"]:
        a = wk[wk.week.eq(wk.week) & (wk.target == tg)].sort_values("week"); b = bt[bt.target == tg].set_index("week").forecast_h1; f = fw[fw.target == tg]; x = [d.strftime("%Y-%m-%d") for d in a.week] + list(pd.to_datetime(f.week).dt.strftime("%Y-%m-%d")); n = len(a)
        last = a.value.iloc[-1]
        fc[tg] = dict(x=x, a=[round(v) for v in a.value] + [None] * len(f), b=[r2(b.get(d), 0) for d in a.week] + [None] * len(f), p=[None] * (n - 1) + [round(last)] + [round(v) for v in f.forecast],
                      lo=[None] * (n - 1) + [round(last)] + [round(v) for v in f.lo95], hi=[None] * (n - 1) + [round(last)] + [round(v) for v in f.hi95])
    G = "Gradient Boosting (HistGB)"; mrows = []
    for task, fn in [("Late delivery @ order placement", "delivery_model_metrics_purchase.csv"), ("Late delivery @ carrier handover", "delivery_model_metrics_handover.csv"), ("Low review @ delivery", "satisfaction_model_metrics.csv")]:
        m = T(fn); x = m[(m.model == G) & (m.split == "test") & (m.operating_point == "val-F1-optimal threshold")].iloc[0]; mrows.append([task, r2(x.roc_auc, 3), r2(x.pr_auc, 3), r2(x.base_rate, 3), r2(x.precision, 2), r2(x.recall, 2), r2(x.f1, 2), r2(x.top_decile_capture, 2)])
    fm = T("forecast_metrics.csv"); fm = fm[(fm.target == "orders") & (fm.h == 1)].sort_values("RMSE")
    seg = T("customer_segment_profiles.csv"); ct = T("nlp_complaint_themes.csv"); pt = T("nlp_praise_themes.csv"); nl = json.load(open(TABLES / "nlp_summary.json"))
    ins = open(DOCS / "business_insights_report.md").read(); kd = re.search(r"## Key discoveries\n(.*?)\n## Recommendations", ins, re.S).group(1).strip().splitlines()
    recs = [[c.strip() for c in l.strip("|").split("|")][:3] for l in re.search(r"\| # \|.*?\n\|---.*?\n(.*?)\n\n", ins, re.S).group(1).splitlines()]
    h = lambda s: re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", re.sub(r"`(.+?)`", r"\1", s))
    k = S("q01_kpi_summary").iloc[0]
    return dict(mo=mo, st=st, ms=[[mo.index(a), st.index(b)] + [r2(v, 1) for v in rest] for a, b, *rest in ms.values.tolist()], cat=cat, pay=[[a, r2(b, 1)] for a, b in S("q13_payment_type_mix")[["payment_type", "value_share_pct"]].values],
        sel=[[int(a), r2(100 * b, 1), round(c), d, r2(e, 2)] for a, b, c, d, e in sel[["orders", "late_rate", "revenue", "seller_state", "avg_review"]].values], coh=dict(r=list(pv.index), c=[[r2(v, 2) for v in row] for row in pv.values]),
        fc=fc, mod=mrows, fmet=[[a, round(b), round(c), r2(d, 1), round(e)] for a, b, c, d, e in fm[["method", "MAE", "RMSE", "MAPE_pct", "bias"]].values],
        seg=[[a, int(b), r2(c, 1), r2(d, 1), round(e), round(f_), g] for a, b, c, d, e, f_, g in seg[["segment", "customers", "customer_pct", "revenue_pct", "recency_days_median", "monetary_median", "strategy"]].values],
        rev=S("q42_review_score_distribution")[["review_score", "pct"]].values.tolist(), sbs=[[int(a), r2(b, 2), r2(c, 1), r2(d, 1)] for a, b, c, d in T("nlp_sentiment_by_score.csv")[["review_score", "mean_lexicon_score", "pct_lexicon_negative", "pct_lexicon_positive"]].values],
        cth=[[a, r2(b, 1)] for a, b in ct[["theme", "negative_pct"]].values], pth=[[a, r2(b, 1)] for a, b in pt[["theme", "positive_pct"]].values], dly=S("q44_review_by_delay_bucket")[["lateness", "avg_review", "orders"]].values.tolist(),
        dist=S("q54_delivery_by_distance_band")[["distance_band", "avg_delivery_days", "late_pct"]].values.tolist(), nlp=[round(100 * nl["supervised"]["test_accuracy"], 1), round(100 * nl["supervised"]["majority_class_test_accuracy"], 1), round(nl["lexicon"]["spearman_score_vs_stars"], 2), nl["text_share_pct"]],
        kd=[h(re.sub(r"^\d+\.\s*", "", l)) for l in kd], recs=[[h(c) for c in r] for r in recs], kpi=dict(rev=r2(k.revenue, 0), ord=int(k.valid_orders)))

TEMPLATE = open(ROOT / "src/dashboard_template.html").read()
def build():
    out = PBI.parent / "olist_dashboard.html"; out.write_text(TEMPLATE.replace("/*DATA*/null", json.dumps(data(), separators=(",", ":"), ensure_ascii=False))); return out
if __name__ == "__main__": print(build(), round(build().stat().st_size / 1e3), "KB")
