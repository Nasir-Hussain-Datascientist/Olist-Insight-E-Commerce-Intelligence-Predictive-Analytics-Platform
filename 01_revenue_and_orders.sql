-- Revenue definition: revenue = SUM(item price) on orders NOT IN ('canceled','unavailable'); GMV = price + freight.
-- Grain notes are stated per query. Order-level measures come from FactOrders (1 row per order) to avoid fan-out.

-- name: q01_kpi_summary
-- purpose: Headline KPIs at the correct grain (orders / items / customers).
SELECT COUNT(*) AS valid_orders, COUNT(DISTINCT customer_unique_id) AS customers,
       ROUND(SUM(items_revenue),2) AS revenue, ROUND(SUM(freight_total),2) AS freight,
       ROUND(SUM(items_revenue)/COUNT(*),2) AS avg_order_value, ROUND(SUM(freight_total)/COUNT(*),2) AS avg_freight_per_order,
       SUM(is_delivered) AS delivered_orders,
       ROUND(1.0*SUM(CASE WHEN is_late=1 THEN 1 ELSE 0 END)/NULLIF(SUM(has_valid_delivery),0),4) AS late_delivery_rate,
       ROUND(AVG(review_score),3) AS avg_review_score
FROM FactOrders WHERE order_status NOT IN ('canceled','unavailable') AND item_count>0;

-- name: q02_monthly_revenue_orders_aov
-- purpose: Monthly revenue, order volume, AOV with month-over-month growth (LAG).
WITH m AS (
  SELECT d.year_month, COUNT(*) AS orders, SUM(o.items_revenue) AS revenue
  FROM FactOrders o JOIN DimDate d ON d.date_key=o.purchase_date_key
  WHERE o.order_status NOT IN ('canceled','unavailable') AND o.item_count>0 GROUP BY d.year_month)
SELECT year_month, orders, ROUND(revenue,2) AS revenue, ROUND(revenue/orders,2) AS aov,
       ROUND(100.0*(revenue-LAG(revenue) OVER (ORDER BY year_month))/LAG(revenue) OVER (ORDER BY year_month),2) AS revenue_mom_pct,
       ROUND(100.0*(orders-LAG(orders) OVER (ORDER BY year_month))/LAG(orders) OVER (ORDER BY year_month),2) AS orders_mom_pct
FROM m ORDER BY year_month;

-- name: q03_quarterly_performance
-- purpose: Quarterly revenue/orders with QoQ growth.
WITH q AS (
  SELECT d.year_quarter, COUNT(*) AS orders, SUM(o.items_revenue) AS revenue, SUM(o.freight_total) AS freight
  FROM FactOrders o JOIN DimDate d ON d.date_key=o.purchase_date_key
  WHERE o.order_status NOT IN ('canceled','unavailable') AND o.item_count>0 GROUP BY d.year_quarter)
SELECT year_quarter, orders, ROUND(revenue,2) AS revenue, ROUND(freight,2) AS freight,
       ROUND(100.0*(revenue-LAG(revenue) OVER (ORDER BY year_quarter))/LAG(revenue) OVER (ORDER BY year_quarter),2) AS revenue_qoq_pct
FROM q ORDER BY year_quarter;

-- name: q04_yoy_jan_aug_2017_vs_2018
-- purpose: Like-for-like YoY comparison (Jan-Aug only: 2018 data ends in Aug/Sep, 2016 is sparse).
WITH m AS (
  SELECT d.year, d.month, COUNT(*) AS orders, SUM(o.items_revenue) AS revenue
  FROM FactOrders o JOIN DimDate d ON d.date_key=o.purchase_date_key
  WHERE o.order_status NOT IN ('canceled','unavailable') AND o.item_count>0 AND d.year IN (2017,2018) AND d.month<=8 GROUP BY d.year,d.month)
SELECT a.month, a.orders AS orders_2017, b.orders AS orders_2018, ROUND(100.0*(b.orders-a.orders)/a.orders,1) AS orders_yoy_pct,
       ROUND(a.revenue,2) AS revenue_2017, ROUND(b.revenue,2) AS revenue_2018, ROUND(100.0*(b.revenue-a.revenue)/a.revenue,1) AS revenue_yoy_pct
FROM m a JOIN m b ON a.month=b.month AND a.year=2017 AND b.year=2018 ORDER BY a.month;

-- name: q05_running_total_revenue
-- purpose: Cumulative revenue by month (running total window).
WITH m AS (SELECT d.year_month, SUM(o.items_revenue) AS revenue FROM FactOrders o JOIN DimDate d ON d.date_key=o.purchase_date_key
           WHERE o.order_status NOT IN ('canceled','unavailable') AND o.item_count>0 GROUP BY d.year_month)
SELECT year_month, ROUND(revenue,2) AS revenue, ROUND(SUM(revenue) OVER (ORDER BY year_month ROWS UNBOUNDED PRECEDING),2) AS cumulative_revenue,
       ROUND(100.0*SUM(revenue) OVER (ORDER BY year_month ROWS UNBOUNDED PRECEDING)/SUM(revenue) OVER (),2) AS cumulative_pct
FROM m ORDER BY year_month;

-- name: q06_aov_by_basket_size
-- purpose: Order value by number of items per order (order grain).
SELECT CASE WHEN item_count>=4 THEN '4+' ELSE CAST(item_count AS TEXT) END AS items_in_order, COUNT(*) AS orders,
       ROUND(AVG(items_revenue),2) AS avg_revenue, ROUND(AVG(freight_total),2) AS avg_freight,
       ROUND(100.0*SUM(freight_total)/SUM(items_revenue),2) AS freight_pct_of_revenue
FROM FactOrders WHERE order_status NOT IN ('canceled','unavailable') AND item_count>0 GROUP BY 1 ORDER BY 1;

-- name: q07_order_status_distribution
-- purpose: Order lifecycle distribution incl. cancellations.
SELECT order_status, COUNT(*) AS orders, ROUND(100.0*COUNT(*)/SUM(COUNT(*)) OVER (),3) AS pct, ROUND(SUM(order_total),2) AS gmv
FROM FactOrders GROUP BY order_status ORDER BY orders DESC;

-- name: q08_weekday_pattern
-- purpose: Orders and revenue by day of week.
SELECT d.day_of_week, d.day_name, COUNT(*) AS orders, ROUND(SUM(o.items_revenue),2) AS revenue, ROUND(AVG(o.items_revenue),2) AS aov
FROM FactOrders o JOIN DimDate d ON d.date_key=o.purchase_date_key
WHERE o.order_status NOT IN ('canceled','unavailable') AND o.item_count>0 GROUP BY d.day_of_week, d.day_name ORDER BY d.day_of_week;

-- name: q09_hourly_pattern
-- purpose: Purchase timing by hour (platform local time as recorded).
SELECT CAST(strftime('%H',purchase_ts) AS INTEGER) AS hour, COUNT(*) AS orders, ROUND(SUM(items_revenue),2) AS revenue
FROM FactOrders WHERE order_status NOT IN ('canceled','unavailable') AND item_count>0 GROUP BY 1 ORDER BY 1;

-- name: q10_moving_average_orders
-- purpose: 3-month moving average of orders and revenue (smooths volatility).
WITH m AS (SELECT d.year_month, COUNT(*) AS orders, SUM(o.items_revenue) AS revenue FROM FactOrders o JOIN DimDate d ON d.date_key=o.purchase_date_key
           WHERE o.order_status NOT IN ('canceled','unavailable') AND o.item_count>0 GROUP BY d.year_month)
SELECT year_month, orders, ROUND(AVG(orders) OVER (ORDER BY year_month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW),1) AS orders_ma3,
       ROUND(AVG(revenue) OVER (ORDER BY year_month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW),2) AS revenue_ma3
FROM m ORDER BY year_month;

-- name: q11_peak_days
-- purpose: Top 10 days by orders (identifies promotional peaks such as Black Friday).
SELECT d.full_date, d.day_name, COUNT(*) AS orders, ROUND(SUM(o.items_revenue),2) AS revenue,
       RANK() OVER (ORDER BY COUNT(*) DESC) AS rnk
FROM FactOrders o JOIN DimDate d ON d.date_key=o.purchase_date_key
WHERE o.order_status NOT IN ('canceled','unavailable') AND o.item_count>0 GROUP BY d.full_date, d.day_name ORDER BY orders DESC LIMIT 10;

-- name: q12_freight_share_monthly
-- purpose: Freight as share of item revenue per month.
SELECT d.year_month, ROUND(SUM(o.freight_total),2) AS freight, ROUND(SUM(o.items_revenue),2) AS revenue,
       ROUND(100.0*SUM(o.freight_total)/SUM(o.items_revenue),2) AS freight_pct_of_revenue
FROM FactOrders o JOIN DimDate d ON d.date_key=o.purchase_date_key
WHERE o.order_status NOT IN ('canceled','unavailable') AND o.item_count>0 GROUP BY d.year_month ORDER BY d.year_month;
