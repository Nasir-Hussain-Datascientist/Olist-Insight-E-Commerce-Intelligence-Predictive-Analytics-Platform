# Customer Segmentation & Retention Report

![segments](../reports/figures/21_customer_segments.png)
![geo](../reports/figures/22_customer_geography.png)

## Method
RFM at `customer_unique_id` grain on revenue orders; snapshot **2018-09-04** (day after last purchase). Segments: repeat buyers (frequency>=2) + K-Means on standardised log(recency), log(monetary) for one-time buyers. K compared 2-8 on silhouette (15k sample), inertia, Calinski-Harabasz, Davies-Bouldin and smallest-cluster share (`kmeans_k_selection.csv`).

## Key facts
- 94,983 customers; only **3.04%** ever ordered twice (2,887); median gap between repeat orders 29 days; 16.2% of repeat gaps exceed 180 days.
- **Inactivity vs churn.** We define *inactive* = no purchase in the 180 days before the snapshot: **60.44%** of customers. This is **not churn**: ~97% of customers never repurchase, the platform shows no repurchase habit, the data window is 20 months, and most customers were acquired >180 days before the snapshot simply because of when they joined. Without contractual/subscription information or a longer history, a true churn event cannot be defined.
- Why the K-Means design differs from the naive version: frequency is almost constant, so all-customer clustering only splits repeat/one-time (k=2 silhouette 0.71 is inflated by this).

## Segments
| segment | customers | customer_pct | revenue_pct | recency_days_median | frequency_mean | monetary_median | monetary_mean |
|---|---|---|---|---|---|---|---|
| Inactive high-spend one-time buyers (C2) | 37809 | 39.8 | 67.0 | 269.0 | 1.0 | 152.0 | 239.1 |
| Active mid-spend one-time buyers (C3) | 17631 | 18.6 | 15.2 | 45.0 | 1.0 | 84.0 | 116.4 |
| Inactive low-spend one-time buyers (C1) | 36656 | 38.6 | 12.2 | 276.0 | 1.0 | 45.0 | 45.0 |
| Repeat buyers | 2887 | 3.0 | 5.6 | 206.0 | 2.1 | 182.0 | 259.9 |

## Business interpretation and strategy
**Inactive high-spend one-time buyers (C2)** - 39.8% of customers, 67.0% of revenue (median spend R$152, median recency 269 d). Strategy: Priority win-back: personalised offers on previously bought categories, test with a holdout group to measure incremental effect.

**Active mid-spend one-time buyers (C3)** - 18.6% of customers, 15.2% of revenue (median spend R$84, median recency 45 d). Strategy: Second-purchase nudge within 30-60 days (category-relevant recommendations, free-shipping threshold); request review.

**Inactive low-spend one-time buyers (C1)** - 38.6% of customers, 12.2% of revenue (median spend R$45, median recency 276 d). Strategy: Low-cost reactivation only; deprioritise paid media; monitor but do not discount heavily.

**Repeat buyers** - 3.0% of customers, 5.6% of revenue (median spend R$182, median recency 206 d). Strategy: Loyalty programme, early access and replenishment reminders; split inactive repeat buyers into a win-back track. Protect service quality (they are the most valuable relationship).


**Caveats.** Revenue share is *historical spend*, not future value. Strategies are hypotheses to A/B test with holdout groups; no uplift or financial benefit is estimated because campaign cost/response data do not exist. The repeat segment is small (n=2,887) so its profile is less stable. 57.67% of repeat buyers are themselves inactive >180 days.

## Cohorts & repeat purchase
See SQL q29-q31, q34, q37 and EDA figure 9: month-1 return is well below 1% in every cohort, i.e. retention is structurally low rather than a recent decline.
