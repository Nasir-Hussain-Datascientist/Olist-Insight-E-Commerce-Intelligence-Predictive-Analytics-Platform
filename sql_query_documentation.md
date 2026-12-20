# SQL Query Documentation

**56 analytical queries** in 5 files, all executed against the real warehouse (56 OK, 0 errors); total runtime 10.8s. Plus 10 reconciliation validations (10 PASS).

Revenue = item price on non-cancelled/unavailable orders. Order-level metrics come from FactOrders; item-level (category/seller) metrics from FactOrderItems. Every query's result is saved to `reports/tables/sql/<name>.csv`.

Constructs covered: CTEs, window functions (RANK, ROW_NUMBER, NTILE, LAG, running SUM/AVG, PARTITION BY), cohort analysis, Pareto cumulative shares, haversine distance, median via window ranking, YoY/QoQ/MoM.

## `sql/01_revenue_and_orders.sql`

| query | purpose | rows_returned | seconds |
|---|---|---|---|
| q01_kpi_summary | Headline KPIs at the correct grain (orders / items / customers). | 1 | 0.125 |
| q02_monthly_revenue_orders_aov | Monthly revenue, order volume, AOV with month-over-month growth (LAG). | 24 | 0.119 |
| q03_quarterly_performance | Quarterly revenue/orders with QoQ growth. | 9 | 0.119 |
| q04_yoy_jan_aug_2017_vs_2018 | Like-for-like YoY comparison (Jan-Aug only: 2018 data ends in Aug/Sep, 2016 is sparse). | 8 | 0.093 |
| q05_running_total_revenue | Cumulative revenue by month (running total window). | 24 | 0.113 |
| q06_aov_by_basket_size | Order value by number of items per order (order grain). | 4 | 0.043 |
| q07_order_status_distribution | Order lifecycle distribution incl. cancellations. | 8 | 0.020 |
| q08_weekday_pattern | Orders and revenue by day of week. | 7 | 0.123 |
| q09_hourly_pattern | Purchase timing by hour (platform local time as recorded). | 24 | 0.058 |
| q10_moving_average_orders | 3-month moving average of orders and revenue (smooths volatility). | 24 | 0.116 |
| q11_peak_days | Top 10 days by orders (identifies promotional peaks such as Black Friday). | 10 | 0.105 |
| q12_freight_share_monthly | Freight as share of item revenue per month. | 24 | 0.117 |

## `sql/02_payments_products_sellers.sql`

| query | purpose | rows_returned | seconds |
|---|---|---|---|
| q13_payment_type_mix | Payment mix at PAYMENT grain (an order may have several payments, so shares are of payment value, not orders). | 4 | 0.350 |
| q14_installments_distribution | Credit-card instalment behaviour. | 11 | 0.033 |
| q15_aov_by_primary_payment_type | Order-grain AOV by primary payment method (largest payment of the order). | 4 | 0.042 |
| q16_multi_payment_orders | Share of orders paid with multiple payment records / methods. | 3 | 0.032 |
| q17_category_revenue_pareto | Category revenue with rank, share and cumulative share (Pareto) - item grain. | 74 | 0.504 |
| q18_top_products | Top 20 products by revenue (item grain). | 20 | 0.478 |
| q19_category_top5_each_quarter | Top-5 categories per quarter (RANK within partition) to detect shifts in mix. | 30 | 0.365 |
| q20_category_quality_and_freight | Category service-quality scorecard (>=500 orders). Review joined at ORDER grain via distinct orders per category. | 26 | 0.583 |
| q21_price_band_analysis | Revenue & freight burden by price band. | 5 | 0.040 |
| q22_seller_performance | Seller scorecard (>=30 distinct orders). Revenue at item grain, review/late at order grain (distinct orders per seller). | 50 | 0.581 |
| q23_seller_concentration | Revenue concentration: share of revenue by seller decile. | 10 | 0.279 |
| q24_worst_sellers_late_rate | Sellers with >=50 delivered orders ranked by late-delivery rate (operational weakness). | 20 | 0.368 |
| q25_seller_state_summary | Seller base by state. | 23 | 0.300 |
| q26_listing_quality_vs_review | Photo count vs review score (order grain via first-item product). | 6 | 0.285 |
| q27_seller_monthly_activity | Active sellers per month and revenue per active seller. | 24 | 0.199 |

## `sql/03_customers.sql`

| query | purpose | rows_returned | seconds |
|---|---|---|---|
| q28_purchase_frequency_distribution | How many orders customers placed. | 5 | 0.123 |
| q29_repeat_purchase_rate | Share of customers with >=2 valid orders, and share of revenue they generate. | 1 | 0.119 |
| q30_new_vs_returning_monthly | Monthly orders from first-time vs returning customers (CTE + window to identify first order). | 24 | 0.303 |
| q31_cohort_retention | Monthly acquisition cohorts: customers active k months after first purchase (months 0-6), cohorts since 2017-01. | 104 | 0.329 |
| q32_customer_state_summary | Customer base and spend by state (customer grain on latest-order state in DimCustomers). | 27 | 0.267 |
| q33_top_customers_by_spend | Top 20 customers by lifetime spend. | 20 | 0.294 |
| q34_days_between_orders | Inter-purchase interval for repeat customers (LAG). | 6 | 0.217 |
| q35_rfm_scores_sql | RFM quintile scoring in pure SQL (NTILE). Snapshot date = day after last purchase in data. | 15 | 0.410 |
| q36_customer_lifetime_buckets | Revenue contribution by customer spend decile (Pareto of customers). | 10 | 0.265 |
| q37_second_order_category_switch | For repeat customers, categories of first order (first item) and share who repeat, by first-order category (>=1000 customers). | 21 | 0.759 |

## `sql/04_delivery_and_reviews.sql`

| query | purpose | rows_returned | seconds |
|---|---|---|---|
| q38_delivery_time_by_state | Delivery performance by customer state. | 27 | 0.070 |
| q39_late_rate_monthly | Late-delivery rate and delivery time by purchase month. | 23 | 0.064 |
| q40_delay_severity | Distribution of delivery delay relative to promise. | 6 | 0.044 |
| q41_median_delivery_days_by_state | Median (robust to outliers) delivery time by state via window-ranking. | 27 | 0.194 |
| q42_review_score_distribution | Distribution of ORDER-level latest review score. | 5 | 0.026 |
| q43_review_vs_lateness | Association between late delivery and review score. | 2 | 0.035 |
| q44_review_by_delay_bucket | Review score by days late. | 5 | 0.036 |
| q45_monthly_review_trend | Average review and low-review share per purchase month with 3-month moving average. | 25 | 0.100 |
| q46_freight_by_state | Freight burden by customer state (order grain). | 27 | 0.058 |
| q47_seller_handover_and_approval | Operational stage timings (order approval, hand-over to carrier, carrier-to-customer). | 1 | 0.020 |
| q48_review_response_time | Time from review request to answer, by score. | 5 | 0.048 |
| q49_multi_seller_orders_delivery | Do multi-seller orders deliver later / get worse reviews? | 2 | 0.038 |
| q50_interstate_vs_intrastate | Delivery speed when seller and customer are in the same state (first item's seller). | 2 | 0.260 |

## `sql/05_geography_advanced.sql`

| query | purpose | rows_returned | seconds |
|---|---|---|---|
| q51_state_revenue_ranking | State ranking with revenue share and cumulative share. | 27 | 0.054 |
| q52_top_cities | Top 15 customer cities by revenue. | 15 | 0.215 |
| q53_seller_customer_flow | Top 15 seller-state -> customer-state flows by item revenue. | 15 | 0.331 |
| q54_delivery_by_distance_band | Delivery time & lateness by great-circle distance between seller and customer zip centroids (haversine, first item's seller). | 5 | 0.408 |
| q55_state_scorecard | Combined state scorecard (CTEs): revenue, delivery, satisfaction and rank on each. | 23 | 0.065 |
| q56_geo_coverage_check | Share of orders whose customer/seller zip resolves to coordinates (map reliability). | 1 | 0.009 |

## Reconciliation validations (`sql/validation/`)

| validation | failures | status |
|---|---|---|
| v01_item_revenue_reconciles_order_to_item | 0.00 | PASS |
| v02_freight_reconciles | 0.00 | PASS |
| v03_payments_reconcile | 0.00 | PASS |
| v04_one_row_per_order | 0.00 | PASS |
| v05_review_latest_unique | 0.00 | PASS |
| v06_no_orphan_items | 0.00 | PASS |
| v07_late_only_when_valid | 0.00 | PASS |
| v08_delivery_days_nonnegative | 0.00 | PASS |
| v09_item_count_matches | 0.00 | PASS |
| v10_customer_dim_covers_orders | 0.00 | PASS |