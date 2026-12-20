"""Documentation part 2: model cards, evaluation, segmentation, reviews, insights, Power BI guides, README, PDF, final report."""
import json, pandas as pd
from .config import ROOT, DOCS, TABLES, PBI, FIGS, INACTIVITY_DAYS
from .docs_builder_helpers import S, J, md, W, pct

def load():
    d = {}
    d["k"] = S("q01_kpi_summary").iloc[0]
    d["dm"] = {pt: pd.read_csv(TABLES / f"delivery_model_metrics_{pt}.csv") for pt in ["purchase", "handover"]}
    d["dsplit"] = {pt: J(f"delivery_split_summary_{pt}.json") for pt in ["purchase", "handover"]}
    d["dimp"] = {pt: pd.read_csv(TABLES / f"delivery_feature_importance_{pt}.csv") for pt in ["purchase", "handover"]}
    d["sm"] = pd.read_csv(TABLES / "satisfaction_model_metrics.csv"); d["ssum"] = J("satisfaction_model_summary.json"); d["simp"] = pd.read_csv(TABLES / "satisfaction_feature_importance.csv")
    d["fm"] = pd.read_csv(TABLES / "forecast_metrics.csv"); d["fsum"] = J("forecast_summary.json"); d["ff"] = pd.read_csv(TABLES / "forecast_forward_projection.csv")
    d["nlp"] = J("nlp_summary.json"); d["seg"] = pd.read_csv(TABLES / "customer_segment_profiles.csv"); d["cust"] = J("customer_inactivity_summary.json")
    d["ksel"] = pd.read_csv(TABLES / "kmeans_k_selection.csv"); d["ksel_all"] = pd.read_csv(TABLES / "kmeans_k_selection_all_customers.csv")
    return d

def pick(m, model, split="test", op="val-F1-optimal threshold"):
    return m[(m.model == model) & (m.split == split) & (m.operating_point == op)].iloc[0]

def model_cards(d):
    A1, A2 = d["dm"]["purchase"], d["dm"]["handover"]; G = "Gradient Boosting (HistGB)"
    a1, a2 = pick(A1, G), pick(A2, G); a1v, a2v = pick(A1, G, "validation"), pick(A2, G, "validation")
    sp1, sp2 = d["dsplit"]["purchase"], d["dsplit"]["handover"]
    s = pick(d["sm"], G); sb = pick(d["sm"], "Baseline: delay-only Logistic Regression"); sv = pick(d["sm"], G, "validation")
    fm = d["fm"]; fo = fm[(fm.target == "orders") & (fm.h == 1)].set_index("method"); fr = fm[(fm.target == "revenue") & (fm.h == 1)].set_index("method")
    n = d["nlp"]; seg = d["seg"]; c = d["cust"]; picks = d["fsum"]["picks"]
    W("model_cards.md", f"""# Model Cards

All models: historical Olist data 2016-2018, seed 42, chronological validation. Metrics are read from `reports/tables/`. **None of these models should be deployed without re-validation on current data.**

---
## Model A1 - Delivery delay, prediction point = ORDER PLACEMENT
| | |
|---|---|
| Objective | Predict `is_late` (delivered date after promised date) when the order is placed |
| Population | {sp1['train'][2]+sp1['validation'][2]+sp1['test'][2]:,} delivered orders with coherent timestamps |
| Split (chronological, 70/15/15 by order count, fixed in advance) | train {sp1['train'][0]}..{sp1['train'][1]} (late {pct(sp1['train'][3])}); validation ..{sp1['validation'][1]} (late {pct(sp1['validation'][3])}); test ..{sp1['test'][1]} (late {pct(sp1['test'][3])}) |
| Features ({J('delivery_model_summary_purchase.json')['n_features']}) | promised window, calendar, basket composition, product weight/volume, freight, seller->customer distance, same-state flag, shipping-limit slack, payment choice, category/state dummies, **as-of** seller/state/route historical late rate and delivery days, **promise tightness vs route history**, trailing-14-day system-wide late rate |
| Excluded (leakage) | approval time, carrier handover, actual dates, review data, calendar month (non-stationary) |
| Imbalance | `class_weight='balanced'` (LR/HistGB), `balanced_subsample` (RF); threshold chosen on validation by max F1 |
| Models | Logistic Regression, Random Forest, HistGradientBoosting (XGBoost unavailable) |
| Selection rule | highest validation PR-AUC -> {J('delivery_model_summary_purchase.json')['best_model']} |
| **Test result (HistGB)** | ROC-AUC **{a1.roc_auc:.3f}**, PR-AUC **{a1.pr_auc:.3f}** (base rate {a1.base_rate:.3f}); precision {a1.precision:.3f}, recall {a1.recall:.3f}, F1 {a1.f1:.3f}; validation ROC-AUC {a1v.roc_auc:.3f} |
| **Verdict** | **Weak out-of-time skill.** Not decision-grade. |

**Why it is weak (diagnosed, not hidden).** The initial run (kept in `delivery_model_metrics_v1_initial.csv`) had test ROC-AUC 0.47-0.62. Diagnosis showed concept drift: the mean promised window fell from ~25 days (train/validation) to ~18.5 days (test) and short promises became the most-often-missed, inverting the distance/state relationships learned in training. We added drift-robust features (promise tightness vs as-of route history, trailing system-wide late rate) and removed calendar month; skill improved only marginally. *Disclosure:* this diagnosis used test-period statistics, so the A1 test figures are not a fully untouched hold-out. We stopped iterating to avoid fitting to the test set.

**Limitations.** Late deliveries are dominated by episodic disruptions (Nov-2017, Feb-Mar 2018 late rate 12-19% vs roughly 3-5% in most other months, SQL q39) that static order attributes cannot anticipate.

---
## Model A2 - Delivery delay, prediction point = CARRIER HANDOVER
Same population/splits as A1; adds approval hours, days to handover, **remaining promised days** (promised - handover), handover vs shipping limit, remaining vs route-history. Outcome and review data still excluded.

| | Validation | Test |
|---|---|---|
| ROC-AUC (HistGB) | {a2v.roc_auc:.3f} | **{a2.roc_auc:.3f}** |
| PR-AUC (base rate {a2.base_rate:.3f}) | {a2v.pr_auc:.3f} | **{a2.pr_auc:.3f}** |
| Precision / Recall / F1 @ validation-F1 threshold | {a2v.precision:.3f} / {a2v.recall:.3f} / {a2v.f1:.3f} | {a2.precision:.3f} / {a2.recall:.3f} / {a2.f1:.3f} |
| Top-10% risk capture of all late orders | {a2v.top_decile_capture:.1%} | {a2.top_decile_capture:.1%} |

Top permutation-importance features: {', '.join(d['dimp']['handover'].feature.head(4))}. **Caveat:** test PR-AUC exceeds validation PR-AUC because test-period promises were shorter, making remaining slack more informative; this is regime-dependent, not evidence of better generalisation. Usable as a ranking tool for proactive customer communication on in-transit orders; re-validate before use.

---
## Model B - Customer segmentation (RFM + K-Means)
Snapshot {c['snapshot']}; {c['customers']:,} customers; repeat rate {c['repeat_rate_pct']}%. Because {c['one_time_pct']}% of customers bought once, **frequency has no variance**: clustering all customers on log R/F/M gives k=2 silhouette {c['all_customer_k2_silhouette']:.3f}, but that only separates repeat from one-time buyers. Production design: repeat buyers = their own segment; one-time buyers clustered on log-recency and log-monetary with k in 3-6 compared by silhouette/Calinski-Harabasz/Davies-Bouldin/minimum cluster size (k=3 chosen: silhouette {c['chosen_k_silhouette']:.3f}; k=2 was {d['ksel'].loc[d['ksel'].k==2,'silhouette'].iloc[0]:.3f}, statistically near-tied, so k>=3 was chosen on actionability). See `docs/customer_segmentation_report.md`.

---
## Model C - Weekly demand forecasting (orders & revenue)
{d['fsum']['weeks']} complete weeks ({d['fsum']['first']}..{d['fsum']['last']}); rolling-origin expanding window from week {d['fsum']['init_weeks']}, horizons 1-8 (scored at h=1 and h=4). Methods: naive, seasonal naive (52w), 4w moving average, drift, SES, damped-Holt ETS, Ridge AR(4) and gradient-boosting AR(4) (ML). Selection rule: lowest h=1 RMSE -> **{picks['orders']}** (orders), **{picks['revenue']}** (revenue).

| Method (h=1, orders) | MAE | RMSE | MAPE % | Bias |
|---|---|---|---|---|
{chr(10).join(f"| {m} | {r.MAE:.0f} | {r.RMSE:.0f} | {r.MAPE_pct:.1f} | {r.bias:.0f} |" for m, r in fo.sort_values('RMSE').iterrows())}

**Verdict.** No method materially beats the naive baseline; with ~1.6 years of history there is no usable annual seasonality (seasonal naive has ~{fo.loc['Seasonal naive (52w)','bias_pct']:.0f}% bias because 2018 volumes far exceed 2017). The Black Friday spike (Nov 2017) cannot be anticipated from a single year. Intervals in the forward projection are empirical quantiles of rolling-origin errors (26-33 samples; indicative only) and the projection extends **beyond the dataset end (Aug 2018), is unvalidated and does not represent current market conditions.**

---
## Model D - Low-review prediction (score <= 2) at delivery
Prediction point: order delivered. Features: handover-stage set + realised delivery outcome (delay, days early, >7d late). Review text/score/timestamps excluded. Note {d['ssum']['reviews_created_before_delivery_date_pct']}% of review surveys were created before the delivery date.

| Model (test) | ROC-AUC | PR-AUC (base {s.base_rate:.3f}) | Precision | Recall | F1 |
|---|---|---|---|---|---|
{chr(10).join(f"| {r.model} | {r.roc_auc:.3f} | {r.pr_auc:.3f} | {r.precision:.3f} | {r.recall:.3f} | {r.f1:.3f} |" for r in d['sm'][d['sm'].split=='test'].itertuples())}

Top drivers (permutation): {', '.join(d['simp'].feature.head(5))}. Delivery delay is the strongest single driver, but items/sellers per order also matter. **Associations only - no causal claim.** Modest skill (HistGB test ROC-AUC {s.roc_auc:.3f}).

---
## NLP models (Portuguese reviews)
Lexicon sentiment: Spearman {n['lexicon']['spearman_score_vs_stars']:.2f} with stars, binary agreement {n['lexicon']['binary_accuracy']:.1%}. TF-IDF(1-2gram)+Logistic Regression, chronological split: test accuracy {n['supervised']['test_accuracy']:.1%} / macro-F1 {n['supervised']['test_macro_f1']:.3f} vs majority baseline {n['supervised']['majority_class_test_accuracy']:.1%}. **Validated only against star ratings as weak labels** (no human annotation); "accuracy" = agreement with the star proxy, 3-star reviews excluded from the binary task. No translation is performed, so no translation-accuracy claim is made.
""")

def evaluation_report(d):
    G = "Gradient Boosting (HistGB)"; cols = ["model", "split", "operating_point", "threshold", "precision", "recall", "f1", "roc_auc", "pr_auc", "tp", "fp", "fn", "tn"]
    a2 = pick(d["dm"]["handover"], G); a1 = pick(d["dm"]["purchase"], G)
    W("model_evaluation_report.md", f"""# Model Evaluation Report

## 1. Delivery delay - purchase point (A1)
![A1](../reports/figures/30_delivery_model_evaluation_purchase.png)
{md(d['dm']['purchase'][cols], 3)}

![A1 imp](../reports/figures/31_delivery_feature_importance_purchase.png)

## 2. Delivery delay - handover point (A2)
![A2](../reports/figures/30_delivery_model_evaluation_handover.png)
{md(d['dm']['handover'][cols], 3)}

![A2 imp](../reports/figures/31_delivery_feature_importance_handover.png)

### Business meaning of errors (A2, test, validation threshold, HistGB)
- **False positives ({int(a2.fp):,})**: on-time orders flagged late. Cost = unnecessary proactive messages/expedite effort and possible customer alarm. Cheap if the action is an informational message; costly if it triggers expediting.
- **False negatives ({int(a2.fn):,})**: late orders missed ({1-a2.recall:.0%} of late orders). Cost = unmanaged bad experience (late orders average a far lower review than on-time ones, SQL q43).
- With precision {a2.precision:.2f} and recall {a2.recall:.2f}, roughly {a2.precision:.0%} of flags are truly late. Lower the threshold to raise recall when the action is cheap (notifications); raise it when the action is costly. Cost per error type is **not in the data**, so no optimal threshold or financial benefit is claimed.
- A1 at placement: precision {a1.precision:.2f}, recall {a1.recall:.2f}, ROC-AUC {a1.roc_auc:.2f}: too weak to act on.

## 3. Low-review prediction (D)
![D](../reports/figures/32_satisfaction_model.png)
{md(d['sm'][['model','split','threshold','precision','recall','f1','roc_auc','pr_auc','tp','fp','fn','tn']], 3)}

## 4. Forecasting (C)
![bt](../reports/figures/40_forecast_backtest.png)
![fw](../reports/figures/41_forecast_projection.png)
{md(d['fm'].sort_values(['target','h','RMSE'])[['target','h','method','n','MAE','RMSE','MAPE_pct','bias','bias_pct']], 2)}

MAPE is mathematically appropriate here (weekly orders/revenue far from zero). Bias = mean(forecast - actual): negative = under-forecast. **Historical 2016-2018 data does not represent current market conditions.**

## 5. Segmentation (B)
![k](../reports/figures/20_kmeans_k_selection.png)
{md(d['ksel'], 3)}

## 6. Reproducibility & leakage checks
Automated: splits strictly ordered and disjoint; purchase-time feature list free of outcome fields; as-of history proven not to use later deliveries (unit tests); predictions exported only for validation/test; seeded-model determinism. See `docs/test_results.md`.
""")

def segmentation_report(d):
    c = d["cust"]; seg = d["seg"]
    W("customer_segmentation_report.md", f"""# Customer Segmentation & Retention Report

![segments](../reports/figures/21_customer_segments.png)
![geo](../reports/figures/22_customer_geography.png)

## Method
RFM at `customer_unique_id` grain on revenue orders; snapshot **{c['snapshot']}** (day after last purchase). Segments: repeat buyers (frequency>=2) + K-Means on standardised log(recency), log(monetary) for one-time buyers. K compared 2-8 on silhouette (15k sample), inertia, Calinski-Harabasz, Davies-Bouldin and smallest-cluster share (`kmeans_k_selection.csv`).

## Key facts
- {c['customers']:,} customers; only **{c['repeat_rate_pct']}%** ever ordered twice ({c['repeat_customers']:,}); median gap between repeat orders {c['median_gap_days_repeat']:.0f} days; {c['share_repeat_gaps_over_180d_pct']}% of repeat gaps exceed {INACTIVITY_DAYS} days.
- **Inactivity vs churn.** We define *inactive* = no purchase in the {INACTIVITY_DAYS} days before the snapshot: **{c['inactive_180d_pct']}%** of customers. This is **not churn**: ~97% of customers never repurchase, the platform shows no repurchase habit, the data window is 20 months, and most customers were acquired >180 days before the snapshot simply because of when they joined. Without contractual/subscription information or a longer history, a true churn event cannot be defined.
- Why the K-Means design differs from the naive version: frequency is almost constant, so all-customer clustering only splits repeat/one-time (k=2 silhouette {c['all_customer_k2_silhouette']:.2f} is inflated by this).

## Segments
{md(seg[['segment','customers','customer_pct','revenue_pct','recency_days_median','frequency_mean','monetary_median','monetary_mean']], 1)}

## Business interpretation and strategy
{chr(10).join(f"**{r.segment}** - {r.customer_pct:.1f}% of customers, {r.revenue_pct:.1f}% of revenue (median spend R${r.monetary_median:,.0f}, median recency {r.recency_days_median:.0f} d). Strategy: {r.strategy}" + chr(10) for r in seg.itertuples())}

**Caveats.** Revenue share is *historical spend*, not future value. Strategies are hypotheses to A/B test with holdout groups; no uplift or financial benefit is estimated because campaign cost/response data do not exist. The repeat segment is small (n={c['repeat_customers']:,}) so its profile is less stable. {c['repeat_buyers_inactive_180d_pct']}% of repeat buyers are themselves inactive >{INACTIVITY_DAYS} days.

## Cohorts & repeat purchase
See SQL q29-q31, q34, q37 and EDA figure 9: month-1 return is well below 1% in every cohort, i.e. retention is structurally low rather than a recent decline.
""")

def review_report(d):
    n = d["nlp"]; ct = pd.read_csv(TABLES / "nlp_complaint_themes.csv"); pt = pd.read_csv(TABLES / "nlp_praise_themes.csv"); tp = pd.read_csv(TABLES / "nlp_negative_topics.csv"); by = pd.read_csv(TABLES / "nlp_sentiment_by_score.csv")
    dr = pd.read_csv(TABLES / "nlp_sentiment_terms.csv"); sup = n["supervised"]; lex = n["lexicon"]
    W("customer_review_report.md", f"""# Customer Review Intelligence Report (Portuguese)

![themes](../reports/figures/50_review_themes.png)
![sent](../reports/figures/51_sentiment_vs_score.png)
![words](../reports/figures/52_word_log_odds.png)

## Scope & method
{n['reviews_with_text']:,} of {n['reviews_total']:,} order reviews ({n['text_share_pct']}%) contain text, so **conclusions describe reviewers who chose to write**, not all customers. Pipeline (`src/nlp.py`): lower-casing, accent removal (nao/não unified), URL and elongation clean-up, a Portuguese stop-word list (hand-written, offline), negation-aware lexicon, TF-IDF (1-2 grams) + Logistic Regression, NMF topics on 1-2 star reviews, keyword-regex themes. Star labels: 1-2 negative, 4-5 positive, 3 neutral.

## Validation (agreement with stars; no human-labelled truth exists)
| Method | Result |
|---|---|
| Lexicon vs stars | Spearman {lex['spearman_score_vs_stars']:.2f}; binary agreement {lex['binary_accuracy']:.1%}; non-zero coverage {lex['coverage_nonzero_pct']:.0f}% |
| TF-IDF+LR (test {sup['test_period'][0]}..{sup['test_period'][1]}, n={sup['n_test']:,}) | accuracy {sup['test_accuracy']:.1%}, macro-F1 {sup['test_macro_f1']:.3f}; majority baseline {sup['majority_class_test_accuracy']:.1%}; lexicon on same test {sup['lexicon_on_same_test']['accuracy']:.1%} |
Confusion (rows=actual neg/pos, cols=pred neg/pos): {sup['test_confusion']}. These measure consistency with the rating the customer gave, not "true sentiment"; sarcasm, mixed reviews and rating/text mismatches are errors we cannot separate. Sentiment-vs-score table:
{md(by, 3)}

## Top complaint themes (share of 1-2 star text reviews)
{md(ct, 2)}
## Top satisfaction drivers (share of 4-5 star text reviews)
{md(pt, 2)}
Themes are keyword counts and can co-occur; "Seller / customer service" is a broad mention theme (it also appears in positive reviews) rather than a pure complaint.

## NMF topics in negative reviews (data-driven cross-check)
{md(tp, 1)}

## Management findings
1. **"Not received / still waiting" is the dominant complaint** ({ct.iloc[0].negative_pct:.1f}% of negative text reviews, {ct.iloc[0].ratio:.0f}x more common than in positive reviews) - a fulfilment/tracking failure, not merely lateness ({ct[ct.theme.str.startswith('Late')].negative_pct.iloc[0]:.1f}% mention lateness).
2. **Order accuracy issues** - wrong item, incomplete/partial delivery, defects - together affect a large minority of negative reviews (themes above) and are seller-quality issues.
3. **Refund/return friction** appears in {ct[ct.theme.str.startswith('Refund')].negative_pct.iloc[0]:.1f}% of negative reviews ({ct[ct.theme.str.startswith('Refund')].ratio.iloc[0]:.0f}x lift) - customers ask for money back, signalling unresolved disputes.
4. **Satisfaction is driven by speed and expectations met**: fast/early delivery appears in {pt.iloc[0].positive_pct:.1f}% of positive reviews; recommendation language in {pt[pt.theme=='Recommendation'].positive_pct.iloc[0]:.1f}%.
5. Strongest data-driven negative cues: {', '.join(dr[dr.direction=='negative-review driver'].term.head(8))}.

Association, not causation: reviews are written after the experience and themes co-occur with order problems we cannot fully observe.
""")

def insights(d):
    G = "Gradient Boosting (HistGB)"; a2 = pick(d["dm"]["handover"], G); k = d["k"]
    cat = S("q20_category_quality_and_freight"); sel = S("q24_worst_sellers_late_rate"); st = S("q55_state_scorecard"); sconc = S("q23_seller_concentration"); cdec = S("q36_customer_lifetime_buckets")
    ms = S("q49_multi_seller_orders_delivery").set_index("type"); lt = S("q43_review_vs_lateness").set_index("delivery"); lm = S("q39_late_rate_monthly"); dist = S("q54_delivery_by_distance_band")
    state = S("q38_delivery_time_by_state"); state = state[state.delivered_orders >= 300].head(4); rep = S("q29_repeat_purchase_rate").iloc[0]; cd = d["cust"]; seg = d["seg"]; ff = d["ff"]
    w = lm[(lm.year_month >= "2017-01") & (lm.year_month <= "2018-08")]; base = w[~w.year_month.isin(["2017-11", "2018-02", "2018-03"])].late_pct.mean(); spike = w[w.year_month.isin(["2018-02", "2018-03"])].late_pct.mean()
    fo = ff[ff.target == "orders"].iloc[0]; pr = S("q17_category_revenue_pareto")
    q55 = S("q55_state_scorecard"); rjba = "; ".join(f"{r.customer_state}: {r.late_pct:.1f}% late, review rank {int(r.review_rank)} of {len(q55)}" for r in q55[q55.customer_state.isin(["RJ", "BA"])].itertuples())
    heavy = cat[cat.orders >= 5000].head(3)
    F = {}
    F["late_review"] = f"Late orders: {lt.loc['late','avg_review']:.2f} stars and {lt.loc['late','low_review_pct']:.0f}% 1-2 star reviews vs {lt.loc['on time','avg_review']:.2f} and {lt.loc['on time','low_review_pct']:.0f}% on time (SQL q43)."
    W("business_insights_report.md", f"""# Business Insights & Recommendations

Headline (SQL q01): **{int(k.valid_orders):,}** valid orders, **R${k.revenue:,.0f}** revenue, AOV **R${k.avg_order_value:,.0f}**, late-delivery rate **{100*k.late_delivery_rate:.1f}%**, avg review **{k.avg_review_score:.2f}**. Every recommendation below cites its evidence. **No financial savings are quantified: the data contain no cost, margin, campaign-response or seller-contract information.** All findings are associations from 2016-2018 data.

## Key discoveries
1. **Late delivery is the clearest satisfaction lever.** {F['late_review']}
2. **Delay is episodic, not constant.** Typical monthly late rate ~{base:.1f}%, but Feb-Mar 2018 averaged {spike:.1f}% (Nov 2017 also elevated) - a systemic carrier/capacity event. This is also why purchase-time prediction fails out-of-time.
3. **Regional gap.** Slowest large states by delivery: {', '.join(f"{r.customer_state} ({r.avg_delivery_days:.0f} d, {r.late_pct:.0f}% late)" for r in state.itertuples())}; {rjba} (SQL q55). Distance matters: delivery rises from {dist.avg_delivery_days.iloc[0]:.0f} d (<100 km) to {dist.avg_delivery_days.iloc[-1]:.0f} d (2000 km+), late rate {dist.late_pct.iloc[0]:.1f}% -> {dist.late_pct.iloc[-1]:.1f}%.
4. **Revenue and sellers are concentrated.** Top 10% of sellers = **{sconc.revenue_share_pct.iloc[0]:.1f}%** of revenue; top 10% of customers = **{cdec.share_pct.iloc[0]:.1f}%**; SP alone = {S('q51_state_revenue_ranking').share_pct.iloc[0]:.1f}%; {int((pr.cumulative_share_pct<80).sum()+1)} of {len(pr)} categories make 80% of revenue.
5. **Retention is structurally low.** Only {rep.repeat_rate_pct:.1f}% of customers repurchase ({rep.repeat_revenue_share_pct:.1f}% of revenue); month-1 cohort return <1%.
6. **Multi-seller orders have poor reviews despite few late flags**: {ms.loc['multi-seller','avg_review']:.2f} vs {ms.loc['single-seller','avg_review']:.2f} stars, late {ms.loc['multi-seller','late_pct']:.1f}% vs {ms.loc['single-seller','late_pct']:.1f}%. Hypothesis (untested): orders are marked delivered on first-parcel arrival, so partial delivery is invisible to the late metric. Consistent with the "incomplete delivery" complaint theme.
7. **Weak categories by customer experience** (>=500 orders): highest low-review share - {', '.join(f"{r.category} ({r.low_review_pct:.0f}%)" for r in cat.head(3).itertuples())}; among high-volume categories (>=5,000 orders): {', '.join(f"{r.category} ({r.low_review_pct:.0f}%, freight {r.freight_pct_of_price:.0f}% of price)" for r in heavy.itertuples())}.
8. **Seller operational weakness.** Among sellers with >=50 delivered orders the worst late rates reach {sel.late_pct.iloc[0]:.0f}% (top-5: {', '.join(f"{r.seller_id[:8]} {r.late_pct:.0f}%" for r in sel.head(5).itertuples())}); the worst also have the slowest hand-over to carrier (up to {sel.avg_days_to_carrier.max():.0f} days).
9. **Freight burden**: freight is {100*k.freight/k.revenue:.1f}% of revenue overall and rises with basket size (SQL q06) and in remote states.
10. **Demand baseline is flat in 2018.** No tested method (incl. ETS and ML) beats "last week" (MAPE ~13%); the 8-week projection is ~{fo.forecast:,.0f} orders/week (80% interval {fo.lo80:,.0f}-{fo.hi80:,.0f} for week 1; wider later) - unvalidated and not a current-market forecast.

## Recommendations register
| # | Recommendation | Supporting finding | How to measure (no benefit estimated) |
|---|---|---|---|
| R1 | Proactive status alerts and re-promise for in-transit orders scored high-risk by Model A2 (threshold tuned to cheap actions) | A2 test ROC-AUC {a2.roc_auc:.2f}, top-10% capture {a2.top_decile_capture:.0%}; late orders rate {lt.loc['late','avg_review']:.2f} stars | A/B test; track low-review rate of alerted vs control orders |
| R2 | Fix "not received/still waiting": tracking visibility, auto-escalation when no scan after N days | Top complaint theme ({pd.read_csv(TABLES/'nlp_complaint_themes.csv').iloc[0].negative_pct:.0f}% of negative text reviews) | complaint-theme share, refund rate |
| R3 | Put sellers above a late-rate/handover-time threshold on an improvement plan; define seller SLAs (key-account reviews for the top decile) | Finding 8 and 4 | seller late rate, days to carrier |
| R4 | Regional logistics review for AL, MA, BA, RJ, PA (carrier mix, regional hubs, realistic promises) | Findings 3; q38, q55 | late %, delivery days, review rank per state |
| R5 | Set state/route-specific promise buffers instead of uniform optimism; monitor promise tightness | A1 drift (promise window shrank ~25 -> ~18 d, short promises most missed) | late rate vs promise slack |
| R6 | Investigate multi-seller fulfilment (partial deliveries, per-parcel tracking, delivery definition) | Finding 6 | review score of multi-seller orders; incomplete-delivery theme share |
| R7 | Category quality programme for high-volume weak categories (bed_bath_table, furniture_decor, office_furniture): packaging/assembly info, seller audits | Finding 7 | low-review share by category |
| R8 | Retention pilots: 2nd-purchase journey for **active** one-time buyers; win-back for **inactive high-spend** buyers, always with a holdout group | Segments below; finding 5 | repeat rate, incremental revenue vs holdout |
| R9 | Rebase operational planning on the 2018 level (~flat); do not assume 2017 growth; keep contingency capacity for promotional peaks (Nov-2017 spike) | Finding 10, EDA 1 | weekly forecast bias, MAPE |
| R10 | Data & measurement improvements: capture partial-delivery events, true carrier scans, cost/margin, longer history to enable seasonality and churn definitions | Limitations | coverage of new fields |

### Segment actions (from customer segmentation)
{md(seg[['segment','customer_pct','revenue_pct','strategy']], 1)}

## What cannot be concluded
Causality; financial impact; current-market behaviour; churn; seasonality beyond the Nov-2017 observation; sentiment accuracy beyond agreement with star ratings.
""")

def powerbi_guides():
    ref = pd.read_csv(PBI / "BI_Reference_Values.csv")
    guide = f"""# Power BI Implementation Guide

> **STATUS: Power BI Desktop is not available in the build environment, so NO `.pbix` file was created or verified.** This package contains everything required to build it: 20 BI-ready CSV tables (`data/`), 20 Power Query scripts (`power_query/`), 60+ DAX measures (`measures.dax`), relationship specification (`model_relationships.md`) and independently computed reference values (`BI_Reference_Values.csv`). DAX/M syntax was written by hand and not executed in Desktop.

## 1. Build steps (about 2-3 hours)
1. Power BI Desktop -> **Transform data -> New parameter** `DataFolder` (Text) = full path of `dashboards/powerbi/data\\` (with trailing backslash).
2. For each file in `power_query/*.pq`: **New source -> Blank query -> Advanced editor**, paste the script, rename the query to the file name (no extension).
3. Close & apply. Mark `DimDate[full_date]` as the date table; sort `month_name` by `month`, `day_name` by `day_of_week`.
4. Create relationships exactly as in `model_relationships.md` (3 inactive date relationships).
5. Create an empty table `_Measures` (Enter data) and paste measures from `measures.dax` (one per measure).
6. Build pages below. Apply a consistent theme; place a text box with `[Data Coverage Note]` on every page.
7. **Validate**: put each measure in a card and compare to the reference table below (tolerance 0.01).

## 2. Reference values (computed in SQL, independent of DAX)
{md(ref[['measure','expected_value']], 4)}

## 3. Report pages
Global: slicers (synced) - Year/Quarter/Month (DimDate), Customer state (DimCustomers), Product category (DimProducts). Navigation: page navigator + 6 buttons. Cross-filter default; edit interactions so KPI cards ignore the forecast visuals.

### Page 1 - Executive Overview
Cards: [Total Revenue], [Total Orders], [Average Order Value], [Average Freight per Order], [Delivered Orders], [Late Delivery Rate], [Avg Review Score]. Line: DimDate[year_month] x [Total Revenue] (+ [Revenue Rolling 3M]). Column: orders by month. Tooltip page: revenue, orders, AOV, MoM %, late rate for hovered month. Drill-through target: **Month detail**.
### Page 2 - Sales & Product Performance
Bar: DimProducts[category_en] x [Item Revenue] (Top N 15) with [Revenue Share of Total]; table: product_id, category, [Items Sold], [Item Revenue]; line: monthly [Total Orders]; donut: FactPayments[payment_type] x [Payment Value Share]; filled map / bar by DimCustomers[state] x [Total Revenue]. Drill-through: **Category detail** (price band, reviews, freight %). Use `[Item Revenue]` (not order revenue) with category/seller dimensions.
### Page 3 - Customer Intelligence
Segment donut/bar: BI_CustomerSegments[segment] x [Segment Customers], [Segment Revenue Share]; matrix R x M quintile heatmap with [Segment Customers]; cards [Repeat Customer Rate], [Inactive >180d %], [Avg Recency Days]; cohort matrix: build from SQL output `reports/tables/sql/q31_cohort_retention.csv` (import as table `Cohorts`; rows cohort, columns months_since_first, value retention_pct, conditional formatting); map of customers by DimGeography latitude/longitude (bubble). Table `BI_SegmentProfiles` for strategies. Caption: *inactive != churned*.
### Page 4 - Seller & Logistics Performance
Scatter: BI_SellerPerformance[orders] x [late_rate], size revenue; table of sellers (conditional formatting on late_rate); cards [Avg Delivery Days], [Avg Days to Carrier], [Late Delivery Rate]; bar by DimCustomers[state] x [Avg Delivery Days] with [Avg Promised Days]; freight analysis: [Freight % of Revenue] by state; map shading by late rate. Drill-through: **Seller detail**.
### Page 5 - Predictive Analytics
Slicer: BI_DeliveryPredictions[prediction_point] (**must be single-select**). Visuals: risk-band counts ([Flagged Orders], [Predicted High-Risk Orders]); [Realised Precision], [Realised Recall]; table BI_ModelMetrics filtered to the chosen task; forecast line chart on BI_Forecast[week]: [Forecast Actual], [Forecast Backtest], [Forecast Projection] with error band from [Forecast Lower 95]/[Forecast Upper 95]; slicer `target` (orders/revenue, single-select). Add a visible warning: *projection is unvalidated and beyond the dataset end*.
### Page 6 - Customer Experience
Column: review score distribution; line: monthly [Avg Review Score] and [Low Review Rate]; donut: BI_ReviewSentiment[lex_label]; bar: BI_ReviewThemes (kind = complaint) x pct_in_group; table BI_SentimentByScore; scatter late days vs review via FactOrders. Note: text sentiment covers ~41% of reviews.

## 4. Interactivity checklist
Slicers synced across pages; 3 drill-through pages (Month, Category, Seller) with back buttons; 2 report-page tooltips; bookmarks for "Predictive: purchase vs handover"; role-playing date via `USERELATIONSHIP` (see `Delivered Revenue by Delivery Date`).

## 5. Known limitations
No PBIX verification; cohort heatmap requires importing the SQL result; `BI_DeliveryPredictions` has two rows per order (one per prediction point) - always filter; geographic visuals use zip-prefix centroids; data are 2016-2018.
"""
    (PBI / "IMPLEMENTATION_GUIDE.md").write_text(guide)
    W("powerbi_user_guide.md", """# Power BI User Guide (business users)

**Status:** the dashboards are specified and fully supported by data/DAX/Power Query in `dashboards/powerbi/`, but the `.pbix` must be assembled by a BI developer (see `dashboards/powerbi/IMPLEMENTATION_GUIDE.md`). No PBIX has been produced or verified.

## How to read the six pages (once built)
| Page | Use it to... | Watch out for |
|---|---|---|
| 1 Executive Overview | Track revenue, orders, AOV, late rate, rating | 2016 and Sep-Oct 2018 are sparse months |
| 2 Sales & Product | Find leading categories, payment mix, regions | Category revenue is item-level |
| 3 Customer Intelligence | See segments, repeat rate, cohorts | "Inactive" is not "churned" |
| 4 Seller & Logistics | Spot slow sellers and regions | Small sellers have noisy rates (use >=30-50 orders) |
| 5 Predictive Analytics | Review delivery-risk scores and forecasts | Models are weak/unvalidated for current use; projection is illustrative |
| 6 Customer Experience | Understand ratings and complaint themes | Text covers ~41% of reviews; sentiment validated only against stars |

## Slicers & drill-through
Use the Year/Quarter/Month, State and Category slicers (synced). Right-click a month/category/seller -> **Drill through** for detail pages. Hover for tooltips.

## Definitions
Revenue = item price on non-cancelled orders. Late = delivered after the promised date. Low review = 1-2 stars. All measures: `dashboards/powerbi/measures.dax`.
""")

def run():
    d = load()
    for f in (model_cards, evaluation_report, segmentation_report, review_report, insights): f(d)
    powerbi_guides()
