-- name: q13_payment_type_mix
-- purpose: Payment mix at PAYMENT grain (an order may have several payments, so shares are of payment value, not orders).
SELECT p.payment_type, COUNT(*) AS payments, COUNT(DISTINCT p.order_id) AS orders, ROUND(SUM(p.payment_value),2) AS payment_value,
       ROUND(100.0*SUM(p.payment_value)/SUM(SUM(p.payment_value)) OVER (),2) AS value_share_pct, ROUND(AVG(p.payment_value),2) AS avg_payment
FROM FactPayments p JOIN FactOrders o ON o.order_id=p.order_id WHERE o.order_status NOT IN ('canceled','unavailable')
GROUP BY p.payment_type ORDER BY payment_value DESC;

-- name: q14_installments_distribution
-- purpose: Credit-card instalment behaviour.
SELECT CASE WHEN payment_installments>=10 THEN '10+' ELSE CAST(payment_installments AS TEXT) END AS installments, COUNT(*) AS payments,
       ROUND(AVG(payment_value),2) AS avg_value, ROUND(100.0*COUNT(*)/SUM(COUNT(*)) OVER (),2) AS pct_of_card_payments
FROM FactPayments WHERE payment_type='credit_card' GROUP BY 1 ORDER BY MIN(payment_installments);

-- name: q15_aov_by_primary_payment_type
-- purpose: Order-grain AOV by primary payment method (largest payment of the order).
SELECT primary_payment_type, COUNT(*) AS orders, ROUND(AVG(order_total),2) AS avg_order_total, ROUND(AVG(max_installments),2) AS avg_max_installments
FROM FactOrders WHERE order_status NOT IN ('canceled','unavailable') AND item_count>0 AND primary_payment_type IS NOT NULL GROUP BY 1 ORDER BY orders DESC;

-- name: q16_multi_payment_orders
-- purpose: Share of orders paid with multiple payment records / methods.
SELECT CASE WHEN payment_count>=3 THEN '3+' ELSE CAST(payment_count AS TEXT) END AS payments_per_order, COUNT(*) AS orders,
       ROUND(100.0*COUNT(*)/SUM(COUNT(*)) OVER (),2) AS pct
FROM FactOrders WHERE payment_count IS NOT NULL GROUP BY 1 ORDER BY 1;

-- name: q17_category_revenue_pareto
-- purpose: Category revenue with rank, share and cumulative share (Pareto) - item grain.
WITH c AS (
  SELECT p.category_en AS category, COUNT(*) AS items, COUNT(DISTINCT i.order_id) AS orders, SUM(i.price) AS revenue, AVG(i.price) AS avg_price
  FROM FactOrderItems i JOIN FactOrders o ON o.order_id=i.order_id JOIN DimProducts p ON p.product_id=i.product_id
  WHERE o.order_status NOT IN ('canceled','unavailable') GROUP BY p.category_en)
SELECT RANK() OVER (ORDER BY revenue DESC) AS rnk, category, items, orders, ROUND(revenue,2) AS revenue, ROUND(avg_price,2) AS avg_price,
       ROUND(100.0*revenue/SUM(revenue) OVER (),2) AS revenue_share_pct,
       ROUND(100.0*SUM(revenue) OVER (ORDER BY revenue DESC ROWS UNBOUNDED PRECEDING)/SUM(revenue) OVER (),2) AS cumulative_share_pct
FROM c ORDER BY rnk;

-- name: q18_top_products
-- purpose: Top 20 products by revenue (item grain).
SELECT i.product_id, p.category_en, COUNT(*) AS units, ROUND(SUM(i.price),2) AS revenue, ROUND(AVG(i.price),2) AS avg_price,
       ROUND(AVG(o.review_score),2) AS avg_review
FROM FactOrderItems i JOIN FactOrders o ON o.order_id=i.order_id JOIN DimProducts p ON p.product_id=i.product_id
WHERE o.order_status NOT IN ('canceled','unavailable') GROUP BY i.product_id, p.category_en ORDER BY revenue DESC LIMIT 20;

-- name: q19_category_top5_each_quarter
-- purpose: Top-5 categories per quarter (RANK within partition) to detect shifts in mix.
WITH c AS (
  SELECT d.year_quarter AS q, p.category_en AS category, SUM(i.price) AS revenue
  FROM FactOrderItems i JOIN FactOrders o ON o.order_id=i.order_id JOIN DimProducts p ON p.product_id=i.product_id JOIN DimDate d ON d.date_key=i.purchase_date_key
  WHERE o.order_status NOT IN ('canceled','unavailable') AND d.year_quarter>='2017-Q1' AND d.year_quarter<='2018-Q2' GROUP BY q, category),
r AS (SELECT *, RANK() OVER (PARTITION BY q ORDER BY revenue DESC) AS rnk FROM c)
SELECT q AS year_quarter, rnk, category, ROUND(revenue,2) AS revenue FROM r WHERE rnk<=5 ORDER BY q, rnk;

-- name: q20_category_quality_and_freight
-- purpose: Category service-quality scorecard (>=500 orders). Review joined at ORDER grain via distinct orders per category.
WITH oc AS (SELECT DISTINCT i.order_id, p.category_en AS category FROM FactOrderItems i JOIN DimProducts p ON p.product_id=i.product_id),
fr AS (SELECT p.category_en AS category, SUM(i.freight_value)/SUM(i.price) AS freight_ratio FROM FactOrderItems i JOIN DimProducts p ON p.product_id=i.product_id GROUP BY 1)
SELECT oc.category, COUNT(*) AS orders, ROUND(AVG(o.review_score),3) AS avg_review, ROUND(100.0*AVG(CASE WHEN o.review_score<=2 THEN 1.0 ELSE 0 END),2) AS low_review_pct,
       ROUND(100.0*AVG(o.is_late),2) AS late_pct, ROUND(100*fr.freight_ratio,2) AS freight_pct_of_price
FROM oc JOIN FactOrders o ON o.order_id=oc.order_id JOIN fr ON fr.category=oc.category
WHERE o.order_status='delivered' GROUP BY oc.category HAVING COUNT(*)>=500 ORDER BY low_review_pct DESC;

-- name: q21_price_band_analysis
-- purpose: Revenue & freight burden by price band.
SELECT CASE WHEN price<50 THEN '1:<50' WHEN price<100 THEN '2:50-99' WHEN price<200 THEN '3:100-199' WHEN price<500 THEN '4:200-499' ELSE '5:500+' END AS price_band,
       COUNT(*) AS items, ROUND(SUM(price),2) AS revenue, ROUND(100.0*SUM(freight_value)/SUM(price),2) AS freight_pct_of_price
FROM FactOrderItems GROUP BY 1 ORDER BY 1;

-- name: q22_seller_performance
-- purpose: Seller scorecard (>=30 distinct orders). Revenue at item grain, review/late at order grain (distinct orders per seller).
WITH s_rev AS (SELECT i.seller_id, SUM(i.price) AS revenue, COUNT(*) AS items, COUNT(DISTINCT i.order_id) AS orders
               FROM FactOrderItems i JOIN FactOrders o ON o.order_id=i.order_id WHERE o.order_status NOT IN ('canceled','unavailable') GROUP BY i.seller_id),
so AS (SELECT DISTINCT i.seller_id, i.order_id FROM FactOrderItems i)
SELECT r.seller_id, s.state, r.orders, r.items, ROUND(r.revenue,2) AS revenue,
       ROUND(AVG(o.review_score),2) AS avg_review, ROUND(100.0*AVG(o.is_late),2) AS late_pct, ROUND(AVG(o.delivery_days),1) AS avg_delivery_days
FROM s_rev r JOIN DimSellers s ON s.seller_id=r.seller_id JOIN so ON so.seller_id=r.seller_id JOIN FactOrders o ON o.order_id=so.order_id AND o.order_status='delivered'
WHERE r.orders>=30 GROUP BY r.seller_id, s.state, r.orders, r.items, r.revenue ORDER BY r.revenue DESC LIMIT 50;

-- name: q23_seller_concentration
-- purpose: Revenue concentration: share of revenue by seller decile.
WITH s AS (SELECT i.seller_id, SUM(i.price) AS revenue FROM FactOrderItems i JOIN FactOrders o ON o.order_id=i.order_id
           WHERE o.order_status NOT IN ('canceled','unavailable') GROUP BY i.seller_id),
t AS (SELECT *, NTILE(10) OVER (ORDER BY revenue DESC) AS decile FROM s)
SELECT decile, COUNT(*) AS sellers, ROUND(SUM(revenue),2) AS revenue, ROUND(100.0*SUM(revenue)/SUM(SUM(revenue)) OVER (),2) AS revenue_share_pct FROM t GROUP BY decile ORDER BY decile;

-- name: q24_worst_sellers_late_rate
-- purpose: Sellers with >=50 delivered orders ranked by late-delivery rate (operational weakness).
WITH so AS (SELECT DISTINCT i.seller_id, i.order_id FROM FactOrderItems i)
SELECT so.seller_id, s.state, COUNT(*) AS delivered_orders, ROUND(100.0*AVG(o.is_late),2) AS late_pct, ROUND(AVG(o.review_score),2) AS avg_review,
       ROUND(AVG(o.carrier_handover_days),2) AS avg_days_to_carrier
FROM so JOIN DimSellers s ON s.seller_id=so.seller_id JOIN FactOrders o ON o.order_id=so.order_id AND o.has_valid_delivery=1
GROUP BY so.seller_id, s.state HAVING COUNT(*)>=50 ORDER BY late_pct DESC LIMIT 20;

-- name: q25_seller_state_summary
-- purpose: Seller base by state.
SELECT s.state, COUNT(DISTINCT s.seller_id) AS sellers, COUNT(*) AS items, ROUND(SUM(i.price),2) AS revenue,
       ROUND(100.0*SUM(i.price)/SUM(SUM(i.price)) OVER (),2) AS revenue_share_pct
FROM FactOrderItems i JOIN DimSellers s ON s.seller_id=i.seller_id JOIN FactOrders o ON o.order_id=i.order_id
WHERE o.order_status NOT IN ('canceled','unavailable') GROUP BY s.state ORDER BY revenue DESC;

-- name: q26_listing_quality_vs_review
-- purpose: Photo count vs review score (order grain via first-item product).
WITH fi AS (SELECT order_id, product_id FROM FactOrderItems WHERE order_item_id=1)
SELECT CASE WHEN p.photos_qty IS NULL THEN 'unknown' WHEN p.photos_qty>=5 THEN '5+' ELSE CAST(CAST(p.photos_qty AS INTEGER) AS TEXT) END AS photos,
       COUNT(*) AS orders, ROUND(AVG(o.review_score),3) AS avg_review
FROM fi JOIN DimProducts p ON p.product_id=fi.product_id JOIN FactOrders o ON o.order_id=fi.order_id WHERE o.review_score IS NOT NULL GROUP BY 1 ORDER BY 1;

-- name: q27_seller_monthly_activity
-- purpose: Active sellers per month and revenue per active seller.
SELECT d.year_month, COUNT(DISTINCT i.seller_id) AS active_sellers, ROUND(SUM(i.price),2) AS revenue, ROUND(SUM(i.price)/COUNT(DISTINCT i.seller_id),2) AS revenue_per_seller
FROM FactOrderItems i JOIN FactOrders o ON o.order_id=i.order_id JOIN DimDate d ON d.date_key=i.purchase_date_key
WHERE o.order_status NOT IN ('canceled','unavailable') GROUP BY d.year_month ORDER BY d.year_month;
