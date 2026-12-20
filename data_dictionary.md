# Data Dictionary

Auto-generated from the live warehouse schema and analytic outputs (`src/dictionary.py`); generation fails if any column is undocumented.

## DimCustomers  _( warehouse )_

| Column | Type | Key | Description |
|---|---|---|---|
| `customer_unique_id` | TEXT | PK | Stable person-level customer identifier; the true customer grain. |
| `zip_code_prefix` | INTEGER |  | Zip prefix of the customer's latest order. |
| `city` | TEXT |  | City of the customer's latest order (normalised). |
| `state` | TEXT |  | State (UF). |
| `first_purchase_ts` | TEXT |  | Customer's first purchase timestamp (any status). |
| `last_purchase_ts` | TEXT |  | Customer's last purchase timestamp (any status). |
| `n_orders_all_status` | INTEGER |  | Orders placed by the customer regardless of status. |

## DimDate  _( warehouse )_

| Column | Type | Key | Description |
|---|---|---|---|
| `date_key` | INTEGER | PK | Surrogate date key YYYYMMDD (primary key). |
| `full_date` | TEXT |  | Calendar date. |
| `year` | INTEGER |  | Calendar year. |
| `quarter` | INTEGER |  | Calendar quarter 1-4. |
| `month` | INTEGER |  | Month number 1-12. |
| `month_name` | TEXT |  | Month name. |
| `year_month` | TEXT |  | YYYY-MM. |
| `year_quarter` | TEXT |  | YYYY-Qn. |
| `week_start` | TEXT |  | Monday of the week (YYYY-MM-DD); weekly forecasting grain. |
| `iso_week` | INTEGER |  | ISO week number. |
| `day_of_week` | INTEGER |  | Day of week 1=Monday..7=Sunday. |
| `day_name` | TEXT |  | Day name. |
| `is_weekend` | INTEGER |  | 1 for Saturday/Sunday. |

## DimGeography  _( warehouse )_

| Column | Type | Key | Description |
|---|---|---|---|
| `zip_code_prefix` | INTEGER | PK | 5-digit zip-code prefix (primary key of DimGeography). |
| `latitude` | REAL |  | Median latitude of source geolocation points for the prefix (points outside Brazil excluded). |
| `longitude` | REAL |  | Median longitude for the prefix. |
| `city` | TEXT |  | City name normalised (lower-case, accents removed). |
| `state` | TEXT |  | State (UF) of the zip prefix (modal). |
| `n_source_points` | INTEGER |  | Number of raw geolocation rows aggregated into this zip prefix. |

## DimProducts  _( warehouse )_

| Column | Type | Key | Description |
|---|---|---|---|
| `product_id` | TEXT | PK | Product identifier. |
| `category_pt` | TEXT |  | Product category (Portuguese, source). |
| `category_en` | TEXT |  | Product category (English); 'unknown' if missing, Portuguese name if no translation exists. |
| `name_length` | REAL |  | Characters in product name (source field 'product_name_lenght'). |
| `description_length` | REAL |  | Characters in product description (source field 'product_description_lenght'). |
| `photos_qty` | REAL |  | Number of product photos. |
| `weight_g` | REAL |  | Product weight in grams (0 treated as unreliable). |
| `length_cm` | REAL |  | Product length (cm). |
| `height_cm` | REAL |  | Product height (cm). |
| `width_cm` | REAL |  | Product width (cm). |
| `volume_cm3` | REAL |  | length x height x width (cm3). |

## DimSellers  _( warehouse )_

| Column | Type | Key | Description |
|---|---|---|---|
| `seller_id` | TEXT | PK | Seller identifier. |
| `zip_code_prefix` | INTEGER |  | 5-digit zip-code prefix (primary key of DimGeography). |
| `city` | TEXT |  | Seller city (normalised). |
| `state` | TEXT |  | State (UF). |

## FactOrderItems  _( warehouse )_

| Column | Type | Key | Description |
|---|---|---|---|
| `order_id` | TEXT | PK | Order identifier (source: orders.order_id). Primary key of FactOrders. |
| `order_item_id` | INTEGER | PK | Sequence number of the item within the order (1..n). |
| `product_id` | TEXT |  | Product identifier. |
| `seller_id` | TEXT |  | Seller identifier. |
| `purchase_date_key` | INTEGER |  | Purchase date as integer YYYYMMDD; FK to DimDate. |
| `shipping_limit_ts` | TEXT |  | Seller's deadline to hand the item to the carrier. |
| `price` | REAL |  | Item price (BRL). |
| `freight_value` | REAL |  | Freight charged for the item (BRL). |

## FactOrders  _( warehouse )_

| Column | Type | Key | Description |
|---|---|---|---|
| `order_id` | TEXT | PK | Order identifier (source: orders.order_id). Primary key of FactOrders. |
| `customer_id` | TEXT |  | Per-order customer key in source data (changes for each order of the same person). |
| `customer_unique_id` | TEXT |  | Stable person-level customer identifier; the true customer grain. |
| `customer_zip_code_prefix` | INTEGER |  | First 5 digits of customer zip code; links to DimGeography (NULL if no coordinates exist). |
| `customer_state` | TEXT |  | Brazilian state (UF) of the customer for that order. |
| `purchase_date_key` | INTEGER |  | Purchase date as integer YYYYMMDD; FK to DimDate. |
| `estimated_delivery_date_key` | INTEGER |  | Promised delivery date key (YYYYMMDD). |
| `delivered_date_key` | INTEGER |  | Actual customer delivery date key (YYYYMMDD); NULL if not delivered. |
| `order_status` | TEXT |  | Order lifecycle status: delivered, shipped, canceled, unavailable, invoiced, processing, created, approved. |
| `purchase_ts` | TEXT |  | Order purchase timestamp (local platform time). |
| `approved_ts` | TEXT |  | Payment approval timestamp. |
| `carrier_ts` | TEXT |  | Timestamp the seller handed the order to the logistics carrier. |
| `delivered_ts` | TEXT |  | Timestamp the customer received the order. |
| `estimated_delivery_ts` | TEXT |  | Promised (estimated) delivery date shown to the customer at purchase. |
| `item_count` | INTEGER |  | Number of item lines in the order (0 for orders without items). |
| `seller_count` | INTEGER |  | Distinct sellers in the order. |
| `product_count` | INTEGER |  | Distinct products in the order. |
| `items_revenue` | REAL |  | Order-level sum of item prices (BRL), excluding freight. Revenue measure when is_revenue_order=1. |
| `freight_total` | REAL |  | Order-level sum of freight charges (BRL). |
| `order_total` | REAL |  | items_revenue + freight_total (BRL). |
| `payment_total` | REAL |  | Sum of all payment records of the order (BRL); can differ from order_total (vouchers, instalment interest). |
| `payment_count` | INTEGER |  | Number of payment records for the order. |
| `primary_payment_type` | TEXT |  | Payment type of the largest payment record in the order. |
| `max_installments` | INTEGER |  | Maximum number of instalments across the order's payments. |
| `review_score` | INTEGER |  | Review score 1-5; at order level it is the most recent review (by answer timestamp). |
| `review_count` | INTEGER |  | Number of reviews linked to the order. |
| `is_timestamp_anomaly` | INTEGER |  | 1 if timestamps are out of logical order (e.g. carrier before purchase, delivery before carrier). |
| `is_delivered` | INTEGER |  | 1 if order_status = delivered. |
| `has_valid_delivery` | INTEGER |  | 1 if delivered AND delivery timestamps are coherent; population for all delivery KPIs/models. |
| `delivery_days` | REAL |  | Days from purchase to customer delivery (valid deliveries only). |
| `estimated_days` | REAL |  | Days from purchase to the promised delivery date. |
| `delay_days` | REAL |  | Delivery date minus promised date in whole days (positive = late); valid deliveries only. |
| `approval_hours` | REAL |  | Hours from purchase to payment approval. |
| `carrier_handover_days` | REAL |  | Days from purchase to carrier handover. |
| `is_late` | INTEGER |  | 1 if delivered date is after promised date (day level); NULL when delivery invalid/unknown. |

## FactPayments  _( warehouse )_

| Column | Type | Key | Description |
|---|---|---|---|
| `order_id` | TEXT | PK | Order identifier (source: orders.order_id). Primary key of FactOrders. |
| `payment_sequential` | INTEGER | PK | Sequence number of the payment within an order. |
| `payment_type` | TEXT |  | Payment method: credit_card, boleto, voucher, debit_card, not_defined. |
| `payment_installments` | INTEGER |  | Number of instalments chosen for this payment. |
| `payment_value` | REAL |  | Payment amount (BRL). |
| `purchase_date_key` | INTEGER |  | Purchase date as integer YYYYMMDD; FK to DimDate. |

## FactReviews  _( warehouse )_

| Column | Type | Key | Description |
|---|---|---|---|
| `review_id` | TEXT | PK | Review identifier (re-used across orders in the source; unique only together with order_id). |
| `order_id` | TEXT | PK | Order identifier (source: orders.order_id). Primary key of FactOrders. |
| `review_score` | INTEGER |  | Review score 1-5 (this review). |
| `comment_title` | TEXT |  | Review title text (Portuguese, free text; NULL for ~88%). Excluded from the Power BI export. |
| `comment_message` | TEXT |  | Review message text (Portuguese, free text; NULL for ~59%). Excluded from the Power BI export. |
| `has_comment` | INTEGER |  | 1 if the review has a text message. |
| `comment_length` | INTEGER |  | Character length of the review message. |
| `creation_date_key` | INTEGER |  | Review request creation date key. |
| `creation_ts` | TEXT |  | Timestamp the review survey was created/sent. |
| `answer_ts` | TEXT |  | Timestamp the customer answered the survey. |
| `is_latest_for_order` | INTEGER |  | 1 for the most recent review of the order (used to keep one score per order). |

## BI_CustomerSegments  _( analytics )_

| Column | Type | Key | Description |
|---|---|---|---|
| `customer_unique_id` | str |  | Stable person-level customer identifier; the true customer grain. |
| `recency_days` | int64 |  | Days between customer's last revenue order and snapshot date (day after last purchase in data). |
| `frequency` | int64 |  | Number of revenue orders placed by the customer. |
| `monetary` | float64 |  | Total item revenue of the customer (BRL). |
| `tenure_days` | int64 |  | Days since customer's first revenue order. |
| `R` | int64 |  | Recency quintile score 1(worst)-5(best). |
| `F` | int64 |  | Frequency score: 1, 2 or 3+ orders (frequency is degenerate: ~97% single-order). |
| `M` | int64 |  | Monetary quintile score 1-5. |
| `cluster` | int64 |  | K-Means cluster id (0 = repeat buyers). |
| `segment` | str |  | Business-language segment label. |
| `is_inactive_180d` | int64 |  | 1 if no purchase in the last 180 days before snapshot. INACTIVE, not 'churned' (insufficient history to define churn). |

## BI_DataQuality  _( analytics )_

| Column | Type | Key | Description |
|---|---|---|---|
| `check` | str |  | Data quality check name. |
| `table` | str |  | Source table checked. |
| `records_examined` | int64 |  | Records examined. |
| `failures` | int64 |  | Records failing the check. |
| `failure_pct` | float64 |  | Failures as % of examined. |
| `severity` | str |  | Severity (Critical/High/Medium/Low/Info/None). |
| `resolution` | str |  | Treatment applied. |
| `remaining_limitations` | str |  | Residual limitation after treatment. |

## BI_DeliveryPredictions  _( analytics )_

| Column | Type | Key | Description |
|---|---|---|---|
| `order_id` | str |  | Order identifier (source: orders.order_id). Primary key of FactOrders. |
| `purchase_ts` | str |  | Order purchase timestamp (local platform time). |
| `customer_state` | str |  | Brazilian state (UF) of the customer for that order. |
| `seller_state` | str |  | State of the (first-item) seller. |
| `actual_late` | float64 |  | Observed late flag (outcome). |
| `split` | str |  | Chronological split the prediction belongs to (validation/test). |
| `late_probability` | float64 |  | Model-estimated probability the order will be late. |
| `predicted_late` | int64 |  | 1 if late_probability >= validation-selected threshold. |
| `risk_band` | str |  | Low (<0.33), Medium, High (>0.66) probability band. |
| `prediction_point` | str |  | purchase = at order placement; handover = when order handed to carrier. |

## BI_Forecast  _( analytics )_

| Column | Type | Key | Description |
|---|---|---|---|
| `week` | str |  | Week start (Monday). |
| `target` | str |  | Forecast target: orders or revenue. |
| `value` | float64 |  | Weekly orders (count) or revenue (BRL) depending on `target`. |
| `series_type` | str |  | Actual, Backtest forecast (1w ahead) or Projection (unvalidated). |
| `method` | float64 |  | Forecasting method. |
| `lo80` | float64 |  | Lower 80% empirical interval. |
| `hi80` | float64 |  | Upper 80% empirical interval. |
| `lo95` | float64 |  | Lower 95% empirical interval. |
| `hi95` | float64 |  | Upper 95% empirical interval. |

## BI_ForecastMetrics  _( analytics )_

| Column | Type | Key | Description |
|---|---|---|---|
| `method` | str |  | Forecasting method. |
| `h` | int64 |  | Forecast horizon in weeks. |
| `n` | float64 |  | Number of evaluation forecasts. |
| `MAE` | float64 |  | Mean absolute error. |
| `RMSE` | float64 |  | Root mean squared error. |
| `MAPE_pct` | float64 |  | Mean absolute percentage error (%). |
| `bias` | float64 |  | Mean (forecast - actual). |
| `bias_pct` | float64 |  | Sum of errors / sum of actuals (%). |
| `target` | str |  | Forecast target: orders or revenue. |

## BI_ModelMetrics  _( analytics )_

| Column | Type | Key | Description |
|---|---|---|---|
| `task` | str |  | Modelling task. |
| `model` | str |  | Model name. |
| `split` | str |  | Chronological split the prediction belongs to (validation/test). |
| `operating_point` | str |  | Threshold rule used. |
| `threshold` | float64 |  | Probability threshold. |
| `precision` | float64 |  | Precision. |
| `recall` | float64 |  | Recall. |
| `f1` | float64 |  | F1-score. |
| `roc_auc` | float64 |  | ROC-AUC. |
| `pr_auc` | float64 |  | Average precision (PR-AUC). |
| `base_rate` | float64 |  | Prevalence of the positive class in the split. |
| `tn` | int64 |  | True negatives. |
| `fp` | int64 |  | False positives. |
| `fn` | int64 |  | False negatives. |
| `tp` | int64 |  | True positives. |
| `top_decile_capture` | float64 |  | Share of all positives found in the 10% highest-scored orders. |
| `top_decile_precision` | float64 |  | Positive rate among the 10% highest-scored orders. |

## BI_ReviewSentiment  _( analytics )_

| Column | Type | Key | Description |
|---|---|---|---|
| `order_id` | str |  | Order identifier (source: orders.order_id). Primary key of FactOrders. |
| `review_score` | int64 |  | Review score 1-5; at order level it is the most recent review (by answer timestamp). |
| `creation_ts` | str |  | Timestamp the review survey was created/sent. |
| `proxy` | str |  | Weak sentiment label from stars: negative (1-2), neutral (3), positive (4-5). |
| `lex_score` | int64 |  | Lexicon sentiment score (positive minus negative term hits, with negation handling). |
| `lex_label` | str |  | Lexicon polarity label. |
| `p_negative` | float64 |  | TF-IDF logistic-regression P(negative); in-sample for model_split=train/validation. |
| `model_split` | str |  | Split used to train/evaluate the text classifier (train/validation/test/not_binary_labelled). |
| `theme_not_received_still_waiting` | int64 |  | 1 if review text matches the 'not received still waiting' keyword theme. |
| `theme_late_slow_delivery` | int64 |  | 1 if review text matches the 'late slow delivery' keyword theme. |
| `theme_wrong_different_item` | int64 |  | 1 if review text matches the 'wrong different item' keyword theme. |
| `theme_defective_damaged` | int64 |  | 1 if review text matches the 'defective damaged' keyword theme. |
| `theme_incomplete_partial_delivery` | int64 |  | 1 if review text matches the 'incomplete partial delivery' keyword theme. |
| `theme_seller_customer_service` | int64 |  | 1 if review text matches the 'seller customer service' keyword theme. |
| `theme_refund_cancellation_return` | int64 |  | 1 if review text matches the 'refund cancellation return' keyword theme. |
| `theme_poor_quality_misdescribed` | int64 |  | 1 if review text matches the 'poor quality misdescribed' keyword theme. |
| `theme_packaging` | int64 |  | 1 if review text matches the 'packaging' keyword theme. |

## BI_ReviewThemes  _( analytics )_

| Column | Type | Key | Description |
|---|---|---|---|
| `theme` | str |  | Keyword-regex review theme. |
| `pct_in_group` | float64 |  | % of reviews in the focus group (1-2 star for complaints, 4-5 star for praise) mentioning the theme. |
| `pct_in_other` | float64 |  | % in the opposite group. |
| `reviews_in_group` | int64 |  | Number of reviews in the focus group mentioning the theme. |
| `ratio` | float64 |  | pct_in_group / pct_in_other (lift). |
| `kind` | str |  | complaint or praise. |

## BI_SegmentProfiles  _( analytics )_

| Column | Type | Key | Description |
|---|---|---|---|
| `cluster` | int64 |  | K-Means cluster id (0 = repeat buyers; 1..k = clusters of one-time buyers). |
| `customers` | int64 |  | Customer count. |
| `recency_days_median` | float64 |  | Median recency (days). |
| `frequency_mean` | float64 |  | Mean orders per customer. |
| `monetary_median` | float64 |  | Median customer spend. |
| `monetary_mean` | float64 |  | Mean customer spend. |
| `revenue` | float64 |  | Revenue (BRL). |
| `customer_pct` | float64 |  | % of customers. |
| `revenue_pct` | float64 |  | % of revenue. |
| `segment` | str |  | Business-language segment label. |
| `strategy` | str |  | Recommended action for the segment. |

## BI_SellerPerformance  _( analytics )_

| Column | Type | Key | Description |
|---|---|---|---|
| `seller_id` | str |  | Seller identifier. |
| `seller_state` | str |  | State of the (first-item) seller. |
| `orders` | int64 |  | Order count. |
| `revenue` | float64 |  | Revenue (BRL). |
| `items` | int64 |  | Item count. |
| `reviewed_orders` | int64 |  | Orders with a review score. |
| `avg_review` | float64 |  | Average review score. |
| `delivered_orders` | int64 |  | Orders with valid delivery. |
| `late_rate` | float64 |  | Share of valid deliveries that were late. |
| `avg_delivery_days` | float64 |  | Average delivery days. |
| `avg_days_to_carrier` | float64 |  | Average days from purchase to carrier handover. |

## BI_SentimentByScore  _( analytics )_

| Column | Type | Key | Description |
|---|---|---|---|
| `review_score` | int64 |  | Review score 1-5; at order level it is the most recent review (by answer timestamp). |
| `reviews` | int64 |  | Number of reviews. |
| `mean_lexicon_score` | float64 |  | Mean lexicon score. |
| `pct_lexicon_negative` | float64 |  | % reviews labelled negative by lexicon. |
| `pct_lexicon_positive` | float64 |  | % labelled positive by lexicon. |
| `mean_model_p_negative` | float64 |  | Mean classifier P(negative). |
