-- Delivery metrics use only orders with has_valid_delivery=1 (delivered, coherent timestamps).
-- Late = delivered DATE later than promised (estimated) DATE.
-- name: q38_delivery_time_by_state
-- purpose: Delivery performance by customer state.
SELECT customer_state, COUNT(*) AS delivered_orders, ROUND(AVG(delivery_days),1) AS avg_delivery_days, ROUND(AVG(estimated_days),1) AS avg_promised_days,
       ROUND(100.0*AVG(is_late),2) AS late_pct, ROUND(AVG(freight_total),2) AS avg_freight
FROM FactOrders WHERE has_valid_delivery=1 GROUP BY customer_state ORDER BY avg_delivery_days DESC;

-- name: q39_late_rate_monthly
-- purpose: Late-delivery rate and delivery time by purchase month.
SELECT d.year_month, COUNT(*) AS delivered_orders, ROUND(100.0*AVG(o.is_late),2) AS late_pct, ROUND(AVG(o.delivery_days),1) AS avg_delivery_days, ROUND(AVG(o.estimated_days),1) AS avg_promised_days
FROM FactOrders o JOIN DimDate d ON d.date_key=o.purchase_date_key WHERE o.has_valid_delivery=1 GROUP BY d.year_month ORDER BY d.year_month;

-- name: q40_delay_severity
-- purpose: Distribution of delivery delay relative to promise.
SELECT CASE WHEN delay_days<=-15 THEN '1:>=15d early' WHEN delay_days<=-7 THEN '2:7-14d early' WHEN delay_days<=0 THEN '3:on time (0-6d early)'
            WHEN delay_days<=3 THEN '4:1-3d late' WHEN delay_days<=7 THEN '5:4-7d late' ELSE '6:>7d late' END AS bucket,
       COUNT(*) AS orders, ROUND(100.0*COUNT(*)/SUM(COUNT(*)) OVER (),2) AS pct, ROUND(AVG(review_score),2) AS avg_review
FROM FactOrders WHERE has_valid_delivery=1 GROUP BY 1 ORDER BY 1;

-- name: q41_median_delivery_days_by_state
-- purpose: Median (robust to outliers) delivery time by state via window-ranking.
WITH r AS (SELECT customer_state AS st, delivery_days, ROW_NUMBER() OVER (PARTITION BY customer_state ORDER BY delivery_days) AS rn, COUNT(*) OVER (PARTITION BY customer_state) AS n
           FROM FactOrders WHERE has_valid_delivery=1)
SELECT st AS customer_state, n AS delivered_orders, ROUND(AVG(delivery_days),1) AS median_delivery_days FROM r WHERE rn IN ((n+1)/2, (n+2)/2) GROUP BY st, n ORDER BY median_delivery_days DESC;

-- name: q42_review_score_distribution
-- purpose: Distribution of ORDER-level latest review score.
SELECT review_score, COUNT(*) AS orders, ROUND(100.0*COUNT(*)/SUM(COUNT(*)) OVER (),2) AS pct FROM FactOrders WHERE review_score IS NOT NULL GROUP BY 1 ORDER BY 1;

-- name: q43_review_vs_lateness
-- purpose: Association between late delivery and review score.
SELECT CASE WHEN is_late=1 THEN 'late' ELSE 'on time' END AS delivery, COUNT(*) AS orders, ROUND(AVG(review_score),3) AS avg_review,
       ROUND(100.0*AVG(CASE WHEN review_score<=2 THEN 1.0 ELSE 0 END),2) AS low_review_pct, ROUND(100.0*AVG(CASE WHEN review_score=5 THEN 1.0 ELSE 0 END),2) AS five_star_pct
FROM FactOrders WHERE has_valid_delivery=1 AND review_score IS NOT NULL GROUP BY 1;

-- name: q44_review_by_delay_bucket
-- purpose: Review score by days late.
SELECT CASE WHEN delay_days<=0 THEN '1:on time' WHEN delay_days<=3 THEN '2:1-3d late' WHEN delay_days<=7 THEN '3:4-7d late' WHEN delay_days<=14 THEN '4:8-14d late' ELSE '5:15d+ late' END AS lateness,
       COUNT(*) AS orders, ROUND(AVG(review_score),3) AS avg_review, ROUND(100.0*AVG(CASE WHEN review_score<=2 THEN 1.0 ELSE 0 END),2) AS low_review_pct
FROM FactOrders WHERE has_valid_delivery=1 AND review_score IS NOT NULL GROUP BY 1 ORDER BY 1;

-- name: q45_monthly_review_trend
-- purpose: Average review and low-review share per purchase month with 3-month moving average.
WITH m AS (SELECT d.year_month, COUNT(*) AS reviewed, AVG(o.review_score) AS avg_review, AVG(CASE WHEN o.review_score<=2 THEN 1.0 ELSE 0 END) AS low
           FROM FactOrders o JOIN DimDate d ON d.date_key=o.purchase_date_key WHERE o.review_score IS NOT NULL GROUP BY d.year_month)
SELECT year_month, reviewed, ROUND(avg_review,3) AS avg_review, ROUND(100*low,2) AS low_review_pct, ROUND(AVG(avg_review) OVER (ORDER BY year_month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW),3) AS avg_review_ma3
FROM m ORDER BY year_month;

-- name: q46_freight_by_state
-- purpose: Freight burden by customer state (order grain).
SELECT customer_state, COUNT(*) AS orders, ROUND(AVG(freight_total),2) AS avg_freight, ROUND(100.0*SUM(freight_total)/SUM(items_revenue),2) AS freight_pct_of_revenue
FROM FactOrders WHERE order_status NOT IN ('canceled','unavailable') AND item_count>0 GROUP BY customer_state ORDER BY avg_freight DESC;

-- name: q47_seller_handover_and_approval
-- purpose: Operational stage timings (order approval, hand-over to carrier, carrier-to-customer).
SELECT ROUND(AVG(approval_hours),2) AS avg_approval_hours, ROUND(AVG(carrier_handover_days),2) AS avg_days_to_carrier,
       ROUND(AVG(delivery_days-carrier_handover_days),2) AS avg_days_in_transit, ROUND(AVG(delivery_days),2) AS avg_total_days
FROM FactOrders WHERE has_valid_delivery=1;

-- name: q48_review_response_time
-- purpose: Time from review request to answer, by score.
SELECT review_score, COUNT(*) AS reviews, ROUND(AVG(julianday(answer_ts)-julianday(creation_ts)),2) AS avg_days_to_answer, ROUND(AVG(has_comment)*100,2) AS pct_with_comment, ROUND(AVG(comment_length),1) AS avg_comment_length
FROM FactReviews WHERE answer_ts IS NOT NULL GROUP BY 1 ORDER BY 1;

-- name: q49_multi_seller_orders_delivery
-- purpose: Do multi-seller orders deliver later / get worse reviews?
SELECT CASE WHEN seller_count>=2 THEN 'multi-seller' ELSE 'single-seller' END AS type, COUNT(*) AS orders, ROUND(AVG(delivery_days),2) AS avg_delivery_days,
       ROUND(100.0*AVG(is_late),2) AS late_pct, ROUND(AVG(review_score),3) AS avg_review
FROM FactOrders WHERE has_valid_delivery=1 AND item_count>0 GROUP BY 1;

-- name: q50_interstate_vs_intrastate
-- purpose: Delivery speed when seller and customer are in the same state (first item's seller).
SELECT CASE WHEN s.state=o.customer_state THEN 'same state' ELSE 'different state' END AS route, COUNT(*) AS orders, ROUND(AVG(o.delivery_days),2) AS avg_delivery_days,
       ROUND(100.0*AVG(o.is_late),2) AS late_pct, ROUND(AVG(o.freight_total),2) AS avg_freight, ROUND(AVG(o.review_score),3) AS avg_review
FROM FactOrders o JOIN FactOrderItems i ON i.order_id=o.order_id AND i.order_item_id=1 JOIN DimSellers s ON s.seller_id=i.seller_id
WHERE o.has_valid_delivery=1 GROUP BY 1;
