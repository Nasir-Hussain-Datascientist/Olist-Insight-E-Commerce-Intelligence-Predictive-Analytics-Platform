-- Each validation returns a single column "failures" (0 = pass).
-- name: v01_item_revenue_reconciles_order_to_item
SELECT ABS(ROUND((SELECT SUM(items_revenue) FROM FactOrders)-(SELECT SUM(price) FROM FactOrderItems),2)) AS failures;
-- name: v02_freight_reconciles
SELECT ABS(ROUND((SELECT SUM(freight_total) FROM FactOrders)-(SELECT SUM(freight_value) FROM FactOrderItems),2)) AS failures;
-- name: v03_payments_reconcile
SELECT ABS(ROUND((SELECT SUM(payment_total) FROM FactOrders)-(SELECT SUM(payment_value) FROM FactPayments),2)) AS failures;
-- name: v04_one_row_per_order
SELECT (SELECT COUNT(*) FROM FactOrders)-(SELECT COUNT(DISTINCT order_id) FROM FactOrders) AS failures;
-- name: v05_review_latest_unique
SELECT COUNT(*) AS failures FROM (SELECT order_id FROM FactReviews WHERE is_latest_for_order=1 GROUP BY order_id HAVING COUNT(*)>1);
-- name: v06_no_orphan_items
SELECT COUNT(*) AS failures FROM FactOrderItems i LEFT JOIN FactOrders o ON o.order_id=i.order_id WHERE o.order_id IS NULL;
-- name: v07_late_only_when_valid
SELECT COUNT(*) AS failures FROM FactOrders WHERE is_late IS NOT NULL AND has_valid_delivery=0;
-- name: v08_delivery_days_nonnegative
SELECT COUNT(*) AS failures FROM FactOrders WHERE delivery_days<0;
-- name: v09_item_count_matches
SELECT COUNT(*) AS failures FROM FactOrders o WHERE o.item_count<>(SELECT COUNT(*) FROM FactOrderItems i WHERE i.order_id=o.order_id);
-- name: v10_customer_dim_covers_orders
SELECT COUNT(*) AS failures FROM FactOrders o LEFT JOIN DimCustomers c ON c.customer_unique_id=o.customer_unique_id WHERE c.customer_unique_id IS NULL;
