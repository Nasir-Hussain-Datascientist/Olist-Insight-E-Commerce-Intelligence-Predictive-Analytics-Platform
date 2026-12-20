-- Customer grain = customer_unique_id (customer_id changes per order in the source).
-- name: q28_purchase_frequency_distribution
-- purpose: How many orders customers placed.
WITH c AS (SELECT customer_unique_id, COUNT(*) AS n FROM FactOrders WHERE order_status NOT IN ('canceled','unavailable') AND item_count>0 GROUP BY 1)
SELECT CASE WHEN n>=5 THEN '5+' ELSE CAST(n AS TEXT) END AS orders_placed, COUNT(*) AS customers, ROUND(100.0*COUNT(*)/SUM(COUNT(*)) OVER (),2) AS pct FROM c GROUP BY 1 ORDER BY 1;

-- name: q29_repeat_purchase_rate
-- purpose: Share of customers with >=2 valid orders, and share of revenue they generate.
WITH c AS (SELECT customer_unique_id, COUNT(*) AS n, SUM(items_revenue) AS rev FROM FactOrders WHERE order_status NOT IN ('canceled','unavailable') AND item_count>0 GROUP BY 1)
SELECT COUNT(*) AS customers, SUM(n>=2) AS repeat_customers, ROUND(100.0*SUM(n>=2)/COUNT(*),2) AS repeat_rate_pct,
       ROUND(100.0*SUM(CASE WHEN n>=2 THEN rev END)/SUM(rev),2) AS repeat_revenue_share_pct FROM c;

-- name: q30_new_vs_returning_monthly
-- purpose: Monthly orders from first-time vs returning customers (CTE + window to identify first order).
WITH o AS (SELECT customer_unique_id, purchase_ts, purchase_date_key, items_revenue,
                  ROW_NUMBER() OVER (PARTITION BY customer_unique_id ORDER BY purchase_ts) AS seq
           FROM FactOrders WHERE order_status NOT IN ('canceled','unavailable') AND item_count>0)
SELECT d.year_month, SUM(seq=1) AS new_customer_orders, SUM(seq>1) AS returning_customer_orders,
       ROUND(100.0*SUM(seq>1)/COUNT(*),2) AS returning_pct, ROUND(SUM(CASE WHEN seq>1 THEN items_revenue END),2) AS returning_revenue
FROM o JOIN DimDate d ON d.date_key=o.purchase_date_key GROUP BY d.year_month ORDER BY d.year_month;

-- name: q31_cohort_retention
-- purpose: Monthly acquisition cohorts: customers active k months after first purchase (months 0-6), cohorts since 2017-01.
WITH o AS (SELECT customer_unique_id, substr(purchase_ts,1,7) AS ym FROM FactOrders WHERE order_status NOT IN ('canceled','unavailable') AND item_count>0 GROUP BY 1,2),
f AS (SELECT customer_unique_id, MIN(ym) AS cohort FROM o GROUP BY 1),
x AS (SELECT f.cohort, (CAST(substr(o.ym,1,4) AS INT)-CAST(substr(f.cohort,1,4) AS INT))*12 + CAST(substr(o.ym,6,2) AS INT)-CAST(substr(f.cohort,6,2) AS INT) AS k, o.customer_unique_id
      FROM o JOIN f USING (customer_unique_id)),
sz AS (SELECT cohort, COUNT(*) AS cohort_size FROM f GROUP BY 1)
SELECT x.cohort, sz.cohort_size, x.k AS months_since_first, COUNT(DISTINCT x.customer_unique_id) AS active_customers,
       ROUND(100.0*COUNT(DISTINCT x.customer_unique_id)/sz.cohort_size,3) AS retention_pct
FROM x JOIN sz USING (cohort) WHERE x.cohort>='2017-01' AND x.cohort<='2018-03' AND x.k BETWEEN 0 AND 6 GROUP BY x.cohort, x.k ORDER BY x.cohort, x.k;

-- name: q32_customer_state_summary
-- purpose: Customer base and spend by state (customer grain on latest-order state in DimCustomers).
SELECT c.state, COUNT(DISTINCT c.customer_unique_id) AS customers, COUNT(*) AS orders, ROUND(SUM(o.items_revenue),2) AS revenue,
       ROUND(SUM(o.items_revenue)/COUNT(*),2) AS aov, ROUND(1.0*COUNT(*)/COUNT(DISTINCT c.customer_unique_id),3) AS orders_per_customer,
       ROUND(100.0*SUM(o.items_revenue)/SUM(SUM(o.items_revenue)) OVER (),2) AS revenue_share_pct
FROM FactOrders o JOIN DimCustomers c ON c.customer_unique_id=o.customer_unique_id
WHERE o.order_status NOT IN ('canceled','unavailable') AND o.item_count>0 GROUP BY c.state ORDER BY revenue DESC;

-- name: q33_top_customers_by_spend
-- purpose: Top 20 customers by lifetime spend.
SELECT customer_unique_id, COUNT(*) AS orders, ROUND(SUM(items_revenue),2) AS lifetime_revenue, ROUND(AVG(items_revenue),2) AS aov,
       MIN(substr(purchase_ts,1,10)) AS first_order, MAX(substr(purchase_ts,1,10)) AS last_order,
       RANK() OVER (ORDER BY SUM(items_revenue) DESC) AS rnk
FROM FactOrders WHERE order_status NOT IN ('canceled','unavailable') AND item_count>0 GROUP BY customer_unique_id ORDER BY lifetime_revenue DESC LIMIT 20;

-- name: q34_days_between_orders
-- purpose: Inter-purchase interval for repeat customers (LAG).
WITH o AS (SELECT customer_unique_id, purchase_ts, LAG(purchase_ts) OVER (PARTITION BY customer_unique_id ORDER BY purchase_ts) AS prev_ts
           FROM FactOrders WHERE order_status NOT IN ('canceled','unavailable') AND item_count>0),
g AS (SELECT julianday(purchase_ts)-julianday(prev_ts) AS gap FROM o WHERE prev_ts IS NOT NULL)
SELECT CASE WHEN gap<1 THEN '0:same day' WHEN gap<30 THEN '1:1-29d' WHEN gap<90 THEN '2:30-89d' WHEN gap<180 THEN '3:90-179d' WHEN gap<365 THEN '4:180-364d' ELSE '5:365d+' END AS gap_bucket,
       COUNT(*) AS repeat_orders, ROUND(100.0*COUNT(*)/SUM(COUNT(*)) OVER (),2) AS pct FROM g GROUP BY 1 ORDER BY 1;

-- name: q35_rfm_scores_sql
-- purpose: RFM quintile scoring in pure SQL (NTILE). Snapshot date = day after last purchase in data.
WITH s AS (SELECT DATE(MAX(purchase_ts),'+1 day') AS snap FROM FactOrders),
b AS (SELECT o.customer_unique_id, CAST(julianday((SELECT snap FROM s))-julianday(MAX(o.purchase_ts)) AS INT) AS recency_days,
             COUNT(*) AS frequency, SUM(o.items_revenue) AS monetary
      FROM FactOrders o WHERE o.order_status NOT IN ('canceled','unavailable') AND o.item_count>0 GROUP BY 1),
sc AS (SELECT *, NTILE(5) OVER (ORDER BY recency_days DESC) AS r, NTILE(5) OVER (ORDER BY monetary) AS m,
              CASE WHEN frequency>=3 THEN 5 WHEN frequency=2 THEN 4 ELSE 1 END AS f FROM b)
SELECT r, f, COUNT(*) AS customers, ROUND(AVG(recency_days),1) AS avg_recency, ROUND(AVG(monetary),2) AS avg_monetary, ROUND(SUM(monetary),2) AS revenue
FROM sc GROUP BY r, f ORDER BY r DESC, f DESC;

-- name: q36_customer_lifetime_buckets
-- purpose: Revenue contribution by customer spend decile (Pareto of customers).
WITH c AS (SELECT customer_unique_id, SUM(items_revenue) AS rev FROM FactOrders WHERE order_status NOT IN ('canceled','unavailable') AND item_count>0 GROUP BY 1),
t AS (SELECT *, NTILE(10) OVER (ORDER BY rev DESC) AS decile FROM c)
SELECT decile, COUNT(*) AS customers, ROUND(MIN(rev),2) AS min_rev, ROUND(SUM(rev),2) AS revenue, ROUND(100.0*SUM(rev)/SUM(SUM(rev)) OVER (),2) AS share_pct FROM t GROUP BY decile ORDER BY decile;

-- name: q37_second_order_category_switch
-- purpose: For repeat customers, categories of first order (first item) and share who repeat, by first-order category (>=1000 customers).
WITH f AS (SELECT o.customer_unique_id, o.order_id, ROW_NUMBER() OVER (PARTITION BY o.customer_unique_id ORDER BY o.purchase_ts) AS seq
           FROM FactOrders o WHERE o.order_status NOT IN ('canceled','unavailable') AND o.item_count>0),
n AS (SELECT customer_unique_id, MAX(seq) AS orders FROM f GROUP BY 1),
fo AS (SELECT f.customer_unique_id, p.category_en AS first_category FROM f JOIN FactOrderItems i ON i.order_id=f.order_id AND i.order_item_id=1 JOIN DimProducts p ON p.product_id=i.product_id WHERE f.seq=1)
SELECT fo.first_category, COUNT(*) AS customers, ROUND(100.0*AVG(n.orders>=2),2) AS repeat_rate_pct
FROM fo JOIN n USING (customer_unique_id) GROUP BY fo.first_category HAVING COUNT(*)>=1000 ORDER BY repeat_rate_pct DESC;
