# Data Quality Report

Framework: `src/quality.py`, run on the **raw** data before any transformation. **70 checks**; **39 flagged records**; 0 Critical failures; 3 High.
No record was silently removed: exact-key duplicates were the only rows dropped (listed below); all other issues are flagged, NULLed or excluded from specific metrics via flags.

## Checks with failures
| check | table | records_examined | failures | failure_pct | severity | resolution | remaining_limitations |
|---|---|---|---|---|---|---|---|
| timestamp_order:carrier<purchase | orders | 97658 | 166 | 0.1700 | High | Flagged (is_timestamp_anomaly); excluded from delivery-time stats | nan |
| timestamp_order:customer_delivery<carrier | orders | 96476 | 23 | 0.0238 | High | Flagged; excluded from delivery-time stats | nan |
| referential_integrity:products.category->translation | products | 32341 | 13 | 0.0402 | High | Unmatched categories mapped to original Portuguese name | nan |
| duplicate_rows:reviews.review_id (reused across orders) | reviews | 99224 | 814 | 0.8204 | Medium | Warehouse key is (review_id, order_id); exact duplicate pairs dropped | review_id alone is not a unique identifier in the source |
| orders_without_items | orders | 99441 | 775 | 0.7794 | Medium | Retained; revenue metrics exclude them naturally | Mostly unavailable/cancelled orders |
| missing_values:products.product_category_name | products | 32951 | 610 | 1.8512 | Medium | Category set to 'unknown'; dimensions left NULL (no imputation in warehouse) | Products without category cannot be analysed by category |
| missing_values:products.product_name_lenght | products | 32951 | 610 | 1.8512 | Medium | Category set to 'unknown'; dimensions left NULL (no imputation in warehouse) | Products without category cannot be analysed by category |
| missing_values:products.product_description_lenght | products | 32951 | 610 | 1.8512 | Medium | Category set to 'unknown'; dimensions left NULL (no imputation in warehouse) | Products without category cannot be analysed by category |
| missing_values:products.product_photos_qty | products | 32951 | 610 | 1.8512 | Medium | Category set to 'unknown'; dimensions left NULL (no imputation in warehouse) | Products without category cannot be analysed by category |
| orders_with_multiple_reviews | reviews | 98673 | 547 | 0.5544 | Medium | All reviews kept in FactReviews; FactOrders uses the most recent review (by answer timestamp) to keep order grain | Order-level review score reflects the latest review only |
| geo_zip_with_inconsistent_city_spelling | geolocation | 19010 | 547 | 2.8774 | Medium | City normalised (accents/case removed) then modal value used | Residual misspellings may remain |
| customer_zip_not_in_geolocation | customers | 99441 | 279 | 0.2806 | Medium | Customer retained without coordinates | Maps exclude these customers |
| payment_total != items_price+freight (>1 BRL) | orders | 98665 | 249 | 0.2524 | Medium | Revenue defined from items (price); payments analysed separately; no forced reconciliation | Differences stem from vouchers/instalment interest; payment-level and item-level revenue differ |
| geo_lng_outside_brazil | geolocation | 1000163 | 37 | 0.0037 | Medium | Excluded from zip centroid aggregation | nan |
| geo_lat_outside_brazil | geolocation | 1000163 | 31 | 0.0031 | Medium | Excluded from zip centroid aggregation | nan |
| zero_payment_value | payments | 103886 | 9 | 0.0087 | Medium | Retained, flagged | nan |
| delivered_without_customer_date | orders | 96478 | 8 | 0.0083 | Medium | Retained; excluded from delivery-time and late-rate calculations | Delivered status without date cannot be classified as on-time/late |
| geo_zip_with_multiple_states | geolocation | 19010 | 8 | 0.0421 | Medium | Modal state used | nan |
| seller_zip_not_in_geolocation | sellers | 3095 | 7 | 0.2262 | Medium | Seller retained without coordinates | nan |
| non_delivered_with_customer_date | orders | 2963 | 6 | 0.2025 | Medium | Retained; status kept as source of truth | nan |
| product_weight_zero | products | 32949 | 4 | 0.0121 | Medium | Weight treated as missing in models | nan |
| payment_type=not_defined | payments | 103886 | 3 | 0.0029 | Medium | Retained as 'not_defined'; all have value 0 | nan |
| missing_values:products.product_weight_g | products | 32951 | 2 | 0.0061 | Medium | Category set to 'unknown'; dimensions left NULL (no imputation in warehouse) | Products without category cannot be analysed by category |
| missing_values:products.product_length_cm | products | 32951 | 2 | 0.0061 | Medium | Category set to 'unknown'; dimensions left NULL (no imputation in warehouse) | Products without category cannot be analysed by category |
| missing_values:products.product_height_cm | products | 32951 | 2 | 0.0061 | Medium | Category set to 'unknown'; dimensions left NULL (no imputation in warehouse) | Products without category cannot be analysed by category |
| missing_values:products.product_width_cm | products | 32951 | 2 | 0.0061 | Medium | Category set to 'unknown'; dimensions left NULL (no imputation in warehouse) | Products without category cannot be analysed by category |
| invalid_installments(<1) | payments | 103886 | 2 | 0.0019 | Medium | Retained, flagged | nan |
| orders_without_payments | orders | 99441 | 1 | 0.0010 | Medium | Retained | nan |
| duplicate_rows:geolocation (full-row) | geolocation | 1000163 | 261831 | 26.1788 | Low | Aggregated to one row per zip prefix (median coordinates, modal city/state) | Zip-prefix centroid, not exact address |
| freight_outlier(>Q3+3IQR=45) | items | 112650 | 5538 | 4.9161 | Low | Retained; reported | nan |
| price_outlier(>p99.9=2110) | items | 112650 | 105 | 0.0932 | Low | Retained; reported, not removed | Extreme values influence mean revenue metrics |
| customer_unique_id with >1 state | customers | 96096 | 39 | 0.0406 | Low | Customer geography taken from latest order | nan |
| missing_values:reviews.review_comment_title | reviews | 99224 | 87656 | 88.3415 | Info | Retained as NULL; most customers leave no text | Text analytics covers only reviewers who wrote comments |
| missing_values:reviews.review_comment_message | reviews | 99224 | 58247 | 58.7025 | Info | Retained as NULL; most customers leave no text | Text analytics covers only reviewers who wrote comments |
| missing_values:orders.order_delivered_customer_date | orders | 99441 | 2965 | 2.9817 | Info | Retained as NULL; nulls are expected for undelivered/cancelled orders (validated separately) | nan |
| missing_values:orders.order_delivered_carrier_date | orders | 99441 | 1783 | 1.7930 | Info | Retained as NULL; nulls are expected for undelivered/cancelled orders (validated separately) | nan |
| orders_without_reviews | orders | 99441 | 768 | 0.7723 | Info | Retained; review_score NULL | nan |
| zero_freight | items | 112650 | 383 | 0.3400 | Info | Retained (free shipping plausible) | nan |
| missing_values:orders.order_approved_at | orders | 99441 | 160 | 0.1609 | Info | Retained as NULL; nulls are expected for undelivered/cancelled orders (validated separately) | nan |

## All checks passing (no failures)
`duplicate_pk:orders.order_id`, `duplicate_pk:customers.customer_id`, `duplicate_pk:items(order_id,order_item_id)`, `duplicate_pk:payments(order_id,payment_sequential)`, `duplicate_pk:products.product_id`, `duplicate_pk:sellers.seller_id`, `duplicate_rows:reviews(review_id,order_id)`, `invalid_timestamp:order_purchase_timestamp`, `invalid_timestamp:order_approved_at`, `invalid_timestamp:order_delivered_carrier_date`, `invalid_timestamp:order_delivered_customer_date`, `invalid_timestamp:order_estimated_delivery_date`, `timestamp_order:approved<purchase`, `impossible_delivery:delivery<purchase`, `impossible_estimate:estimate<purchase`, `unexpected_status_value`, `unexpected_payment_type`, `invalid_review_score_range`, `invalid_state_code:customers`, `invalid_state_code:sellers`, `negative_price`, `zero_price`, `negative_freight`, `negative_payment_value`, `referential_integrity:orders.customer_id->customers`, `referential_integrity:items.order_id->orders`, `referential_integrity:items.product_id->products`, `referential_integrity:items.seller_id->sellers`, `referential_integrity:payments.order_id->orders`, `referential_integrity:reviews.order_id->orders`, `customer_state != geolocation_state for zip`

## Interpretation
- **No critical integrity problems** (no duplicate primary keys, no orphan foreign keys other than product-category translations, no negative prices/freight/payments, no impossible purchase->delivery sequences beyond the flagged ones).
- **Timestamps:** 166 orders show carrier handover before purchase and 23 show delivery before handover; these (189 orders incl. other violations) are flagged `is_timestamp_anomaly` and excluded from delivery KPIs and delivery models.
- **Reviews:** `review_id` is re-used across orders, and 547 orders have several reviews; the latest review defines the order score (limitation: earlier scores are visible only in FactReviews).
- **Products:** 610 products (1.9%) lack category and descriptive attributes -> category `unknown`; no imputation.
- **Geography:** 547 zip prefixes had inconsistent city spellings; resolved by accent/case normalisation + mode. 279 customers (0.28%) have no coordinates and are absent from maps.
- **Payments vs items:** 249 orders differ by >1 BRL between payment total and items+freight (vouchers/instalment interest); revenue is therefore defined from items, not payments.
- **Outliers** (price >p99.9, freight > Q3+3IQR) are retained and reported, not removed.
