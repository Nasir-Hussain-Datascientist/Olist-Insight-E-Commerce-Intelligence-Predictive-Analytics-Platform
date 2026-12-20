# Model Evaluation Report

## 1. Delivery delay - purchase point (A1)
![A1](../reports/figures/30_delivery_model_evaluation_purchase.png)
| model | split | operating_point | threshold | precision | recall | f1 | roc_auc | pr_auc | tp | fp | fn | tn |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Logistic Regression | validation | val-F1-optimal threshold | 0.801 | 0.165 | 0.279 | 0.207 | 0.759 | 0.129 | 175 | 886 | 453 | 12928 |
| Logistic Regression | test | val-F1-optimal threshold | 0.801 | 0.076 | 0.153 | 0.101 | 0.571 | 0.071 | 95 | 1163 | 524 | 12661 |
| Logistic Regression | test | default 0.5 | 0.500 | 0.047 | 0.342 | 0.083 | 0.571 | 0.071 | 212 | 4260 | 407 | 9564 |
| Random Forest | validation | val-F1-optimal threshold | 0.691 | 0.146 | 0.331 | 0.203 | 0.748 | 0.133 | 208 | 1218 | 420 | 12596 |
| Random Forest | test | val-F1-optimal threshold | 0.691 | 0.031 | 0.036 | 0.033 | 0.553 | 0.046 | 22 | 682 | 597 | 13142 |
| Random Forest | test | default 0.5 | 0.500 | 0.040 | 0.236 | 0.069 | 0.553 | 0.046 | 146 | 3485 | 473 | 10339 |
| Gradient Boosting (HistGB) | validation | val-F1-optimal threshold | 0.690 | 0.166 | 0.396 | 0.234 | 0.774 | 0.139 | 249 | 1248 | 379 | 12566 |
| Gradient Boosting (HistGB) | test | val-F1-optimal threshold | 0.690 | 0.053 | 0.082 | 0.065 | 0.576 | 0.050 | 51 | 911 | 568 | 12913 |
| Gradient Boosting (HistGB) | test | default 0.5 | 0.500 | 0.043 | 0.226 | 0.073 | 0.576 | 0.050 | 140 | 3102 | 479 | 10722 |

![A1 imp](../reports/figures/31_delivery_feature_importance_purchase.png)

## 2. Delivery delay - handover point (A2)
![A2](../reports/figures/30_delivery_model_evaluation_handover.png)
| model | split | operating_point | threshold | precision | recall | f1 | roc_auc | pr_auc | tp | fp | fn | tn |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Logistic Regression | validation | val-F1-optimal threshold | 0.837 | 0.266 | 0.306 | 0.284 | 0.828 | 0.239 | 192 | 531 | 436 | 13283 |
| Logistic Regression | test | val-F1-optimal threshold | 0.837 | 0.151 | 0.236 | 0.184 | 0.729 | 0.163 | 146 | 822 | 473 | 13002 |
| Logistic Regression | test | default 0.5 | 0.500 | 0.086 | 0.582 | 0.149 | 0.729 | 0.163 | 360 | 3840 | 259 | 9984 |
| Random Forest | validation | val-F1-optimal threshold | 0.723 | 0.221 | 0.389 | 0.282 | 0.825 | 0.211 | 244 | 861 | 384 | 12953 |
| Random Forest | test | val-F1-optimal threshold | 0.723 | 0.256 | 0.220 | 0.237 | 0.785 | 0.205 | 136 | 395 | 483 | 13429 |
| Random Forest | test | default 0.5 | 0.500 | 0.097 | 0.690 | 0.170 | 0.785 | 0.205 | 427 | 3974 | 192 | 9850 |
| Gradient Boosting (HistGB) | validation | val-F1-optimal threshold | 0.740 | 0.283 | 0.377 | 0.324 | 0.837 | 0.289 | 237 | 599 | 391 | 13215 |
| Gradient Boosting (HistGB) | test | val-F1-optimal threshold | 0.740 | 0.389 | 0.452 | 0.418 | 0.833 | 0.484 | 280 | 440 | 339 | 13384 |
| Gradient Boosting (HistGB) | test | default 0.5 | 0.500 | 0.138 | 0.687 | 0.230 | 0.833 | 0.484 | 425 | 2659 | 194 | 11165 |

![A2 imp](../reports/figures/31_delivery_feature_importance_handover.png)

### Business meaning of errors (A2, test, validation threshold, HistGB)
- **False positives (440)**: on-time orders flagged late. Cost = unnecessary proactive messages/expedite effort and possible customer alarm. Cheap if the action is an informational message; costly if it triggers expediting.
- **False negatives (339)**: late orders missed (55% of late orders). Cost = unmanaged bad experience (late orders average a far lower review than on-time ones, SQL q43).
- With precision 0.39 and recall 0.45, roughly 39% of flags are truly late. Lower the threshold to raise recall when the action is cheap (notifications); raise it when the action is costly. Cost per error type is **not in the data**, so no optimal threshold or financial benefit is claimed.
- A1 at placement: precision 0.05, recall 0.08, ROC-AUC 0.58: too weak to act on.

## 3. Low-review prediction (D)
![D](../reports/figures/32_satisfaction_model.png)
| model | split | threshold | precision | recall | f1 | roc_auc | pr_auc | tp | fp | fn | tn |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Baseline: delay-only Logistic Regression | validation | 0.511 | 0.395 | 0.241 | 0.299 | 0.631 | 0.279 | 371 | 568 | 1171 | 12235 |
| Baseline: delay-only Logistic Regression | test | 0.511 | 0.427 | 0.212 | 0.283 | 0.622 | 0.241 | 291 | 391 | 1081 | 12583 |
| Logistic Regression (all features) | validation | 0.540 | 0.377 | 0.399 | 0.388 | 0.726 | 0.337 | 616 | 1019 | 926 | 11784 |
| Logistic Regression (all features) | test | 0.540 | 0.364 | 0.327 | 0.345 | 0.694 | 0.282 | 449 | 784 | 923 | 12190 |
| Gradient Boosting (HistGB) | validation | 0.617 | 0.401 | 0.391 | 0.396 | 0.723 | 0.362 | 603 | 900 | 939 | 11903 |
| Gradient Boosting (HistGB) | test | 0.617 | 0.457 | 0.289 | 0.354 | 0.698 | 0.320 | 396 | 470 | 976 | 12504 |

## 4. Forecasting (C)
![bt](../reports/figures/40_forecast_backtest.png)
![fw](../reports/figures/41_forecast_projection.png)
| target | h | method | n | MAE | RMSE | MAPE_pct | bias | bias_pct |
|---|---|---|---|---|---|---|---|---|
| orders | 1 | Naive | 33.00 | 184.48 | 268.02 | 12.95 | -29.70 | -1.87 |
| orders | 1 | Drift (26w) | 33.00 | 189.26 | 268.30 | 13.23 | -17.15 | -1.08 |
| orders | 1 | ETS damped Holt | 33.00 | 185.08 | 270.76 | 12.99 | -27.90 | -1.76 |
| orders | 1 | SES | 33.00 | 184.18 | 270.93 | 12.87 | -36.67 | -2.31 |
| orders | 1 | Ridge AR(4) [ML] | 33.00 | 202.75 | 275.28 | 13.73 | -106.97 | -6.74 |
| orders | 1 | Gradient boosting AR(4) [ML] | 33.00 | 223.90 | 293.43 | 15.15 | 6.78 | 0.43 |
| orders | 1 | Moving average (4w) | 33.00 | 226.11 | 310.92 | 15.67 | -61.62 | -3.88 |
| orders | 1 | Seasonal naive (52w) | 33.00 | 948.24 | 1,015.66 | 58.04 | -948.24 | -59.77 |
| orders | 4 | Gradient boosting AR(4) [ML] | 30.00 | 228.13 | 298.32 | 16.30 | -41.10 | -2.60 |
| orders | 4 | Moving average (4w) | 30.00 | 268.89 | 330.84 | 17.95 | -64.29 | -4.06 |
| orders | 4 | ETS damped Holt | 30.00 | 311.42 | 393.80 | 21.40 | -30.44 | -1.92 |
| orders | 4 | SES | 30.00 | 311.91 | 395.22 | 21.23 | -62.70 | -3.96 |
| orders | 4 | Ridge AR(4) [ML] | 30.00 | 349.87 | 396.68 | 22.38 | -221.21 | -13.98 |
| orders | 4 | Naive | 30.00 | 322.03 | 409.62 | 21.99 | -57.63 | -3.64 |
| orders | 4 | Drift (26w) | 30.00 | 350.67 | 457.94 | 24.31 | -7.17 | -0.45 |
| orders | 4 | Seasonal naive (52w) | 30.00 | 891.17 | 949.58 | 54.48 | -891.17 | -56.31 |
| revenue | 1 | Naive | 33.00 | 27,001.61 | 37,407.64 | 13.52 | -4,341.84 | -1.99 |
| revenue | 1 | Drift (26w) | 33.00 | 27,532.70 | 37,503.61 | 13.79 | -2,461.37 | -1.13 |
| revenue | 1 | SES | 33.00 | 26,952.59 | 37,947.15 | 13.37 | -5,942.36 | -2.72 |
| revenue | 1 | Gradient boosting AR(4) [ML] | 33.00 | 30,014.27 | 38,603.16 | 14.80 | -10,136.24 | -4.64 |
| revenue | 1 | Ridge AR(4) [ML] | 33.00 | 28,447.55 | 39,109.70 | 13.69 | -16,407.51 | -7.52 |
| revenue | 1 | ETS damped Holt | 33.00 | 30,474.92 | 41,105.85 | 15.19 | -3,000.58 | -1.37 |
| revenue | 1 | Moving average (4w) | 33.00 | 31,326.61 | 42,341.47 | 15.26 | -9,097.48 | -4.17 |
| revenue | 1 | Seasonal naive (52w) | 33.00 | 131,431.53 | 138,542.76 | 59.13 | -131,431.53 | -60.21 |
| revenue | 4 | Moving average (4w) | 30.00 | 37,193.81 | 45,755.52 | 17.64 | -10,822.46 | -4.95 |
| revenue | 4 | Gradient boosting AR(4) [ML] | 30.00 | 39,321.36 | 47,211.14 | 18.82 | -13,907.11 | -6.36 |
| revenue | 4 | ETS damped Holt | 30.00 | 41,760.17 | 50,924.45 | 20.13 | -4,818.97 | -2.20 |
| revenue | 4 | SES | 30.00 | 41,241.90 | 51,738.70 | 19.55 | -10,446.57 | -4.78 |
| revenue | 4 | Ridge AR(4) [ML] | 30.00 | 48,355.52 | 55,519.93 | 21.84 | -33,204.95 | -15.18 |
| revenue | 4 | Naive | 30.00 | 44,881.80 | 56,496.69 | 21.45 | -9,675.07 | -4.42 |
| revenue | 4 | Drift (26w) | 30.00 | 46,608.00 | 61,939.09 | 22.76 | -2,464.83 | -1.13 |
| revenue | 4 | Seasonal naive (52w) | 30.00 | 124,489.15 | 130,556.80 | 55.65 | -124,489.15 | -56.92 |

MAPE is mathematically appropriate here (weekly orders/revenue far from zero). Bias = mean(forecast - actual): negative = under-forecast. **Historical 2016-2018 data does not represent current market conditions.**

## 5. Segmentation (B)
![k](../reports/figures/20_kmeans_k_selection.png)
| k | inertia | silhouette | calinski_harabasz | davies_bouldin | smallest_cluster_pct |
|---|---|---|---|---|---|
| 2 | 121,590.617 | 0.385 | 47,416.016 | 1.101 | 25.923 |
| 3 | 74,502.163 | 0.381 | 67,794.801 | 0.878 | 19.140 |
| 4 | 59,939.016 | 0.341 | 63,636.152 | 0.934 | 14.689 |
| 5 | 49,419.518 | 0.339 | 62,786.703 | 0.874 | 12.341 |
| 6 | 41,794.878 | 0.345 | 62,751.687 | 0.875 | 7.410 |
| 7 | 36,216.634 | 0.335 | 62,711.102 | 0.902 | 7.092 |
| 8 | 31,455.595 | 0.339 | 63,878.904 | 0.864 | 6.295 |

## 6. Reproducibility & leakage checks
Automated: splits strictly ordered and disjoint; purchase-time feature list free of outcome fields; as-of history proven not to use later deliveries (unit tests); predictions exported only for validation/test; seeded-model determinism. See `docs/test_results.md`.
