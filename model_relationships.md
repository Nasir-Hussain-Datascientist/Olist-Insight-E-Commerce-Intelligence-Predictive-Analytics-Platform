# Power BI model: relationships (all single-direction, many-to-one, unless noted)

| From (many) | To (one) | Active | Notes |
|---|---|---|---|
| FactOrders[purchase_date_key] | DimDate[date_key] | Yes | Primary date axis (mark DimDate[full_date] as date table) |
| FactOrders[estimated_delivery_date_key] | DimDate[date_key] | No | USERELATIONSHIP in measures |
| FactOrders[delivered_date_key] | DimDate[date_key] | No | USERELATIONSHIP in measures |
| FactOrders[customer_unique_id] | DimCustomers[customer_unique_id] | Yes | |
| FactOrders[customer_zip_code_prefix] | DimGeography[zip_code_prefix] | Yes | NULL for ~0.3% of orders (no coordinates) |
| DimCustomers[zip_code_prefix] | DimGeography[zip_code_prefix] | No (avoid ambiguity) | Use only if geography is needed from customer side |
| FactOrderItems[order_id] | FactOrders[order_id] | Yes | Filter flows FactOrders -> FactOrderItems |
| FactOrderItems[product_id] | DimProducts[product_id] | Yes | |
| FactOrderItems[seller_id] | DimSellers[seller_id] | Yes | |
| FactOrderItems[purchase_date_key] | DimDate[date_key] | Yes | Lets item revenue use the same date slicer |
| FactPayments[order_id] | FactOrders[order_id] | Yes | |
| FactReviews[order_id] | FactOrders[order_id] | Yes | |
| BI_CustomerSegments[customer_unique_id] | DimCustomers[customer_unique_id] | Yes | one-to-one in practice |
| BI_DeliveryPredictions[order_id] | FactOrders[order_id] | Yes | many-to-one (two prediction points per order) -> always slice by prediction_point |
| BI_ReviewSentiment[order_id] | FactOrders[order_id] | Yes | |
| BI_SellerPerformance[seller_id] | DimSellers[seller_id] | Yes | one-to-one |
| DimSellers[zip_code_prefix] | DimGeography[zip_code_prefix] | No | |

Disconnected tables (no relationships): BI_Forecast (own `week` axis), BI_ModelMetrics, BI_ForecastMetrics, BI_ReviewThemes, BI_SegmentProfiles, BI_DataQuality, BI_SentimentByScore.

Role-playing dates: FactOrders has three date keys; only purchase is active.
Row-level caution: FactOrders.items_revenue is order-level; do NOT place it in a visual together with item-level dimensions (category, seller) - use FactOrderItems[price] ([Item Revenue]) there.
