# Model Cards

All models: historical Olist data 2016-2018, seed 42, chronological validation. Metrics are read from `reports/tables/`. **None of these models should be deployed without re-validation on current data.**

---
## Model A1 - Delivery delay, prediction point = ORDER PLACEMENT
| | |
|---|---|
| Objective | Predict `is_late` (delivered date after promised date) when the order is placed |
| Population | 96,282 delivered orders with coherent timestamps |
| Split (chronological, 70/15/15 by order count, fixed in advance) | train 2016-09-15..2018-04-15 (late 7.8%); validation ..2018-06-20 (late 4.3%); test ..2018-08-29 (late 4.3%) |
| Features (96) | promised window, calendar, basket composition, product weight/volume, freight, seller->customer distance, same-state flag, shipping-limit slack, payment choice, category/state dummies, **as-of** seller/state/route historical late rate and delivery days, **promise tightness vs route history**, trailing-14-day system-wide late rate |
| Excluded (leakage) | approval time, carrier handover, actual dates, review data, calendar month (non-stationary) |
| Imbalance | `class_weight='balanced'` (LR/HistGB), `balanced_subsample` (RF); threshold chosen on validation by max F1 |
| Models | Logistic Regression, Random Forest, HistGradientBoosting (XGBoost unavailable) |
| Selection rule | highest validation PR-AUC -> Gradient Boosting (HistGB) |
| **Test result (HistGB)** | ROC-AUC **0.576**, PR-AUC **0.050** (base rate 0.043); precision 0.053, recall 0.082, F1 0.065; validation ROC-AUC 0.774 |
| **Verdict** | **Weak out-of-time skill.** Not decision-grade. |

**Why it is weak (diagnosed, not hidden).** The initial run (kept in `delivery_model_metrics_v1_initial.csv`) had test ROC-AUC 0.47-0.62. Diagnosis showed concept drift: the mean promised window fell from ~25 days (train/validation) to ~18.5 days (test) and short promises became the most-often-missed, inverting the distance/state relationships learned in training. We added drift-robust features (promise tightness vs as-of route history, trailing system-wide late rate) and removed calendar month; skill improved only marginally. *Disclosure:* this diagnosis used test-period statistics, so the A1 test figures are not a fully untouched hold-out. We stopped iterating to avoid fitting to the test set.

**Limitations.** Late deliveries are dominated by episodic disruptions (Nov-2017, Feb-Mar 2018 late rate 12-19% vs roughly 3-5% in most other months, SQL q39) that static order attributes cannot anticipate.

---
## Model A2 - Delivery delay, prediction point = CARRIER HANDOVER
Same population/splits as A1; adds approval hours, days to handover, **remaining promised days** (promised - handover), handover vs shipping limit, remaining vs route-history. Outcome and review data still excluded.

| | Validation | Test |
|---|---|---|
| ROC-AUC (HistGB) | 0.837 | **0.833** |
| PR-AUC (base rate 0.043) | 0.289 | **0.484** |
| Precision / Recall / F1 @ validation-F1 threshold | 0.283 / 0.377 / 0.324 | 0.389 / 0.452 / 0.418 |
| Top-10% risk capture of all late orders | 51.6% | 55.7% |

Top permutation-importance features: remaining_promised_days, remaining_vs_route_days, handover_after_ship_limit_days, handover_days. **Caveat:** test PR-AUC exceeds validation PR-AUC because test-period promises were shorter, making remaining slack more informative; this is regime-dependent, not evidence of better generalisation. Usable as a ranking tool for proactive customer communication on in-transit orders; re-validate before use.

---
## Model B - Customer segmentation (RFM + K-Means)
Snapshot 2018-09-04; 94,983 customers; repeat rate 3.04%. Because 96.96% of customers bought once, **frequency has no variance**: clustering all customers on log R/F/M gives k=2 silhouette 0.711, but that only separates repeat from one-time buyers. Production design: repeat buyers = their own segment; one-time buyers clustered on log-recency and log-monetary with k in 3-6 compared by silhouette/Calinski-Harabasz/Davies-Bouldin/minimum cluster size (k=3 chosen: silhouette 0.381; k=2 was 0.385, statistically near-tied, so k>=3 was chosen on actionability). See `docs/customer_segmentation_report.md`.

---
## Model C - Weekly demand forecasting (orders & revenue)
85 complete weeks (2017-01-02..2018-08-13); rolling-origin expanding window from week 52, horizons 1-8 (scored at h=1 and h=4). Methods: naive, seasonal naive (52w), 4w moving average, drift, SES, damped-Holt ETS, Ridge AR(4) and gradient-boosting AR(4) (ML). Selection rule: lowest h=1 RMSE -> **Naive** (orders), **Naive** (revenue).

| Method (h=1, orders) | MAE | RMSE | MAPE % | Bias |
|---|---|---|---|---|
| Naive | 184 | 268 | 12.9 | -30 |
| Drift (26w) | 189 | 268 | 13.2 | -17 |
| ETS damped Holt | 185 | 271 | 13.0 | -28 |
| SES | 184 | 271 | 12.9 | -37 |
| Ridge AR(4) [ML] | 203 | 275 | 13.7 | -107 |
| Gradient boosting AR(4) [ML] | 224 | 293 | 15.1 | 7 |
| Moving average (4w) | 226 | 311 | 15.7 | -62 |
| Seasonal naive (52w) | 948 | 1016 | 58.0 | -948 |

**Verdict.** No method materially beats the naive baseline; with ~1.6 years of history there is no usable annual seasonality (seasonal naive has ~-60% bias because 2018 volumes far exceed 2017). The Black Friday spike (Nov 2017) cannot be anticipated from a single year. Intervals in the forward projection are empirical quantiles of rolling-origin errors (26-33 samples; indicative only) and the projection extends **beyond the dataset end (Aug 2018), is unvalidated and does not represent current market conditions.**

---
## Model D - Low-review prediction (score <= 2) at delivery
Prediction point: order delivered. Features: handover-stage set + realised delivery outcome (delay, days early, >7d late). Review text/score/timestamps excluded. Note 5.2% of review surveys were created before the delivery date.

| Model (test) | ROC-AUC | PR-AUC (base 0.096) | Precision | Recall | F1 |
|---|---|---|---|---|---|
| Baseline: delay-only Logistic Regression | 0.622 | 0.241 | 0.427 | 0.212 | 0.283 |
| Logistic Regression (all features) | 0.694 | 0.282 | 0.364 | 0.327 | 0.345 |
| Gradient Boosting (HistGB) | 0.698 | 0.320 | 0.457 | 0.289 | 0.354 |

Top drivers (permutation): delay_days, item_count, seller_count, delivery_days, approval_hours. Delivery delay is the strongest single driver, but items/sellers per order also matter. **Associations only - no causal claim.** Modest skill (HistGB test ROC-AUC 0.698).

---
## NLP models (Portuguese reviews)
Lexicon sentiment: Spearman 0.67 with stars, binary agreement 85.4%. TF-IDF(1-2gram)+Logistic Regression, chronological split: test accuracy 94.3% / macro-F1 0.926 vs majority baseline 75.7%. **Validated only against star ratings as weak labels** (no human annotation); "accuracy" = agreement with the star proxy, 3-star reviews excluded from the binary task. No translation is performed, so no translation-accuracy claim is made.
