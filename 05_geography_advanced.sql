-- name: q51_state_revenue_ranking
-- purpose: State ranking with revenue share and cumulative share.
SELECT RANK() OVER (ORDER BY SUM(items_revenue) DESC) AS rnk, customer_state, COUNT(*) AS orders, ROUND(SUM(items_revenue),2) AS revenue,
       ROUND(100.0*SUM(items_revenue)/SUM(SUM(items_revenue)) OVER (),2) AS share_pct,
       ROUND(100.0*SUM(SUM(items_revenue)) OVER (ORDER BY SUM(items_revenue) DESC ROWS UNBOUNDED PRECEDING)/SUM(SUM(items_revenue)) OVER (),2) AS cumulative_share_pct
FROM FactOrders WHERE order_status NOT IN ('canceled','unavailable') AND item_count>0 GROUP BY customer_state ORDER BY rnk;

-- name: q52_top_cities
-- purpose: Top 15 customer cities by revenue.
SELECT c.city, c.state, COUNT(*) AS orders, ROUND(SUM(o.items_revenue),2) AS revenue, ROUND(AVG(o.review_score),2) AS avg_review
FROM FactOrders o JOIN DimCustomers c ON c.customer_unique_id=o.customer_unique_id WHERE o.order_status NOT IN ('canceled','unavailable') AND o.item_count>0
GROUP BY c.city, c.state ORDER BY revenue DESC LIMIT 15;

-- name: q53_seller_customer_flow
-- purpose: Top 15 seller-state -> customer-state flows by item revenue.
SELECT s.state AS seller_state, o.customer_state, COUNT(*) AS items, ROUND(SUM(i.price),2) AS revenue, ROUND(AVG(i.freight_value),2) AS avg_freight_per_item
FROM FactOrderItems i JOIN DimSellers s ON s.seller_id=i.seller_id JOIN FactOrders o ON o.order_id=i.order_id WHERE o.order_status NOT IN ('canceled','unavailable')
GROUP BY 1,2 ORDER BY revenue DESC LIMIT 15;

-- name: q54_delivery_by_distance_band
-- purpose: Delivery time & lateness by great-circle distance between seller and customer zip centroids (haversine, first item's seller).
WITH d AS (
  SELECT o.delivery_days, o.is_late, o.freight_total, o.review_score,
         6371*2*asin(sqrt(power(sin(radians(g2.latitude-g1.latitude)/2),2)+cos(radians(g1.latitude))*cos(radians(g2.latitude))*power(sin(radians(g2.longitude-g1.longitude)/2),2))) AS km
  FROM FactOrders o JOIN FactOrderItems i ON i.order_id=o.order_id AND i.order_item_id=1 JOIN DimSellers s ON s.seller_id=i.seller_id
  JOIN DimGeography g1 ON g1.zip_code_prefix=s.zip_code_prefix JOIN DimGeography g2 ON g2.zip_code_prefix=o.customer_zip_code_prefix WHERE o.has_valid_delivery=1)
SELECT CASE WHEN km<100 THEN '1:<100km' WHEN km<500 THEN '2:100-499km' WHEN km<1000 THEN '3:500-999km' WHEN km<2000 THEN '4:1000-1999km' ELSE '5:2000km+' END AS distance_band,
       COUNT(*) AS orders, ROUND(AVG(delivery_days),1) AS avg_delivery_days, ROUND(100.0*AVG(is_late),2) AS late_pct, ROUND(AVG(freight_total),2) AS avg_freight, ROUND(AVG(review_score),3) AS avg_review
FROM d GROUP BY 1 ORDER BY 1;

-- name: q55_state_scorecard
-- purpose: Combined state scorecard (CTEs): revenue, delivery, satisfaction and rank on each.
WITH s AS (SELECT customer_state AS st, COUNT(*) AS orders, SUM(items_revenue) AS revenue, AVG(review_score) AS avg_review,
                  AVG(CASE WHEN has_valid_delivery=1 THEN delivery_days END) AS dd, AVG(CASE WHEN has_valid_delivery=1 THEN is_late END) AS late
           FROM FactOrders WHERE order_status NOT IN ('canceled','unavailable') AND item_count>0 GROUP BY customer_state)
SELECT st AS customer_state, orders, ROUND(revenue,2) AS revenue, ROUND(avg_review,3) AS avg_review, ROUND(dd,1) AS avg_delivery_days, ROUND(100*late,2) AS late_pct,
       RANK() OVER (ORDER BY revenue DESC) AS revenue_rank, RANK() OVER (ORDER BY dd) AS speed_rank, RANK() OVER (ORDER BY avg_review DESC) AS review_rank
FROM s WHERE orders>=200 ORDER BY revenue_rank;

-- name: q56_geo_coverage_check
-- purpose: Share of orders whose customer/seller zip resolves to coordinates (map reliability).
SELECT ROUND(100.0*AVG(customer_zip_code_prefix IS NOT NULL),3) AS orders_with_customer_coords_pct, COUNT(*) AS orders FROM FactOrders;
