"""Power BI deliverables: BI-ready tables, Power Query (M) scripts, DAX measures, model spec, reference values.
NOTE: Power BI Desktop is not available in this environment -> NO .pbix is produced. Everything here is source material to assemble one."""
import json, logging, sqlite3, shutil
import numpy as np, pandas as pd
from .config import DB_PATH, PBI, PROCESSED, TABLES, DOCS

log = logging.getLogger(__name__)
DATA = PBI / "data"; MDIR = PBI / "power_query"; (DATA).mkdir(parents=True, exist_ok=True); MDIR.mkdir(exist_ok=True)

def export_tables():
    con = sqlite3.connect(DB_PATH); out = {}
    fo = pd.read_sql_query("SELECT * FROM FactOrders", con)
    fo["is_revenue_order"] = ((~fo.order_status.isin(["canceled", "unavailable"])) & (fo.item_count > 0)).astype(int); out["FactOrders"] = fo
    foi = pd.read_sql_query("SELECT * FROM FactOrderItems", con).merge(fo[["order_id", "is_revenue_order", "customer_state"]], on="order_id"); out["FactOrderItems"] = foi
    out["FactPayments"] = pd.read_sql_query("SELECT p.*, o.is_revenue_order FROM FactPayments p JOIN (SELECT order_id, CASE WHEN order_status IN ('canceled','unavailable') OR item_count=0 THEN 0 ELSE 1 END AS is_revenue_order FROM FactOrders) o USING(order_id)", con)
    out["FactReviews"] = pd.read_sql_query("SELECT review_id, order_id, review_score, has_comment, comment_length, creation_date_key, creation_ts, answer_ts, is_latest_for_order FROM FactReviews", con)
    for t in ["DimDate", "DimGeography", "DimCustomers", "DimProducts", "DimSellers"]: out[t] = pd.read_sql_query(f"SELECT * FROM {t}", con)
    out["BI_SellerPerformance"] = pd.read_sql_query("""
      WITH so AS (SELECT DISTINCT seller_id, order_id FROM FactOrderItems),
      rev AS (SELECT i.seller_id, SUM(i.price) AS revenue, COUNT(*) AS items FROM FactOrderItems i JOIN FactOrders o ON o.order_id=i.order_id WHERE o.order_status NOT IN ('canceled','unavailable') GROUP BY 1)
      SELECT s.seller_id, ds.state AS seller_state, COUNT(DISTINCT so.order_id) AS orders, rev.revenue, rev.items, COUNT(o.review_score) AS reviewed_orders, AVG(o.review_score) AS avg_review,
             SUM(o.has_valid_delivery) AS delivered_orders, AVG(CASE WHEN o.has_valid_delivery=1 THEN o.is_late END) AS late_rate, AVG(CASE WHEN o.has_valid_delivery=1 THEN o.delivery_days END) AS avg_delivery_days,
             AVG(CASE WHEN o.has_valid_delivery=1 THEN o.carrier_handover_days END) AS avg_days_to_carrier
      FROM (SELECT DISTINCT seller_id FROM FactOrderItems) s JOIN DimSellers ds ON ds.seller_id=s.seller_id JOIN so ON so.seller_id=s.seller_id JOIN FactOrders o ON o.order_id=so.order_id JOIN rev ON rev.seller_id=s.seller_id
      GROUP BY s.seller_id, ds.state, rev.revenue, rev.items""", con)
    seg = pd.read_csv(PROCESSED / "customer_rfm_segments.csv"); out["BI_CustomerSegments"] = seg
    prof = pd.read_csv(TABLES / "customer_segment_profiles.csv"); out["BI_SegmentProfiles"] = prof
    dp = []
    for pt in ["purchase", "handover"]:
        d = pd.read_csv(PROCESSED / f"delivery_predictions_{pt}.csv"); d["prediction_point"] = pt; dp.append(d)
    out["BI_DeliveryPredictions"] = pd.concat(dp)
    rs = pd.read_csv(PROCESSED / "review_sentiment.csv"); out["BI_ReviewSentiment"] = rs.drop(columns=["review_id"], errors="ignore")
    ct = pd.read_csv(TABLES / "nlp_complaint_themes.csv").assign(kind="complaint").rename(columns={"negative_pct": "pct_in_group", "positive_pct": "pct_in_other", "negative_reviews": "reviews_in_group"})
    pt = pd.read_csv(TABLES / "nlp_praise_themes.csv").assign(kind="praise").rename(columns={"positive_pct": "pct_in_group", "negative_pct": "pct_in_other", "positive_reviews": "reviews_in_group"})
    out["BI_ReviewThemes"] = pd.concat([ct, pt])
    wk = pd.read_csv(PROCESSED / "weekly_series.csv", parse_dates=["week"]).rename(columns={"value": "value"}); wk["series_type"] = "Actual"
    bt = pd.read_csv(PROCESSED / "forecast_backtest_h1.csv", parse_dates=["week"]); btl = bt.rename(columns={"forecast_h1": "value"}).assign(series_type="Backtest forecast (1w ahead)")[["week", "target", "value", "series_type", "method"]]
    fw = pd.read_csv(TABLES / "forecast_forward_projection.csv", parse_dates=["week"]).rename(columns={"forecast": "value"}).assign(series_type="Projection (unvalidated)")
    out["BI_Forecast"] = pd.concat([wk[["week", "target", "value", "series_type"]], btl, fw[["week", "target", "value", "series_type", "method", "lo80", "hi80", "lo95", "hi95"]]], ignore_index=True)
    mm = []
    for pt_ in ["purchase", "handover"]:
        m = pd.read_csv(TABLES / f"delivery_model_metrics_{pt_}.csv"); m.insert(0, "task", f"Delivery delay ({pt_} point)"); mm.append(m)
    sm = pd.read_csv(TABLES / "satisfaction_model_metrics.csv"); sm.insert(0, "task", "Low review (<=2) at delivery"); mm.append(sm)
    out["BI_ModelMetrics"] = pd.concat(mm, ignore_index=True)
    out["BI_ForecastMetrics"] = pd.read_csv(TABLES / "forecast_metrics.csv")
    out["BI_DataQuality"] = pd.read_csv(TABLES / "data_quality_report.csv")
    out["BI_SentimentByScore"] = pd.read_csv(TABLES / "nlp_sentiment_by_score.csv")
    for k, df in out.items(): df.to_csv(DATA / f"{k}.csv", index=False); log.info("BI table %-24s %8d rows %3d cols", k, len(df), df.shape[1])
    return out

def mtype(col, s):
    if col.endswith("_ts") or col in ("purchase_ts",): return "type datetime"
    if col in ("full_date", "week", "week_start"): return "type date"
    if pd.api.types.is_integer_dtype(s): return "Int64.Type"
    if pd.api.types.is_float_dtype(s): return "type number"
    return "type text"

def write_m(out):
    for t, df in out.items():
        cols = []
        for c in df.columns:
            ty = mtype(c, df[c])
            if ty == "Int64.Type" and df[c].isna().any(): ty = "Int64.Type"
            cols.append(f'{{"{c}", {ty}}}')
        m = f'''// Power Query (M) - {t}
// Requires a text parameter named DataFolder, e.g. "C:\\\\path\\\\to\\\\olist\\\\dashboards\\\\powerbi\\\\data\\\\"  (trailing backslash)
let
    Source   = Csv.Document(File.Contents(DataFolder & "{t}.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Promoted, {{{", ".join(cols)}}}, "en-US")
in
    Typed
'''
        (MDIR / f"{t}.pq").write_text(m)
    (MDIR / "_parameters.pq").write_text('// Create a Power Query parameter: Name = DataFolder, Type = Text, Current value = full path to dashboards/powerbi/data/ ending with a backslash\n"C:\\\\olist\\\\dashboards\\\\powerbi\\\\data\\\\" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]\n')

DAX = r'''// ============================================================================
//  OLIST ANALYTICS - DAX MEASURES  (table: _Measures; create an empty table "_Measures" and add these)
//  Revenue definition: SUM of item price on orders that are not canceled/unavailable and have >=1 item (flag is_revenue_order = 1).
//  GRAIN WARNING: order-level measures use FactOrders (1 row/order). Item-level measures use FactOrderItems. Never sum FactOrders[items_revenue]
//  across rows after joining to items (fan-out). Payment measures use FactPayments.
//  STATUS: syntax written by hand, NOT validated in Power BI Desktop (unavailable). Reference values in BI_Reference_Values.csv.
// ============================================================================

// ---------- Core volume & revenue
Total Revenue = CALCULATE ( SUM ( FactOrders[items_revenue] ), FactOrders[is_revenue_order] = 1 )
Total Freight = CALCULATE ( SUM ( FactOrders[freight_total] ), FactOrders[is_revenue_order] = 1 )
Total GMV = [Total Revenue] + [Total Freight]
Total Orders = CALCULATE ( COUNTROWS ( FactOrders ), FactOrders[is_revenue_order] = 1 )
Average Order Value = DIVIDE ( [Total Revenue], [Total Orders] )
Average Freight per Order = DIVIDE ( [Total Freight], [Total Orders] )
Freight % of Revenue = DIVIDE ( [Total Freight], [Total Revenue] )
Items Sold = CALCULATE ( COUNTROWS ( FactOrderItems ), FactOrderItems[is_revenue_order] = 1 )
Item Revenue = CALCULATE ( SUM ( FactOrderItems[price] ), FactOrderItems[is_revenue_order] = 1 )
Unique Customers = CALCULATE ( DISTINCTCOUNT ( FactOrders[customer_unique_id] ), FactOrders[is_revenue_order] = 1 )
Orders per Customer = DIVIDE ( [Total Orders], [Unique Customers] )
Cancellation Rate = DIVIDE ( CALCULATE ( COUNTROWS ( FactOrders ), FactOrders[order_status] = "canceled" ), COUNTROWS ( FactOrders ) )

// ---------- Time intelligence (DimDate marked as date table on full_date; relationship on purchase_date_key)
Revenue MoM % = VAR _prev = CALCULATE ( [Total Revenue], DATEADD ( DimDate[full_date], -1, MONTH ) ) RETURN DIVIDE ( [Total Revenue] - _prev, _prev )
Revenue YoY % = VAR _prev = CALCULATE ( [Total Revenue], SAMEPERIODLASTYEAR ( DimDate[full_date] ) ) RETURN DIVIDE ( [Total Revenue] - _prev, _prev )
Orders YoY % = VAR _prev = CALCULATE ( [Total Orders], SAMEPERIODLASTYEAR ( DimDate[full_date] ) ) RETURN DIVIDE ( [Total Orders] - _prev, _prev )
Revenue YTD = TOTALYTD ( [Total Revenue], DimDate[full_date] )
Revenue Rolling 3M = CALCULATE ( [Total Revenue], DATESINPERIOD ( DimDate[full_date], MAX ( DimDate[full_date] ), -3, MONTH ) )
Revenue Share of Total = DIVIDE ( [Total Revenue], CALCULATE ( [Total Revenue], ALLSELECTED () ) )

// ---------- Delivery & logistics (only orders with has_valid_delivery = 1)
Delivered Orders = CALCULATE ( COUNTROWS ( FactOrders ), FactOrders[order_status] = "delivered" )
Valid Delivered Orders = CALCULATE ( COUNTROWS ( FactOrders ), FactOrders[has_valid_delivery] = 1 )
Late Deliveries = CALCULATE ( COUNTROWS ( FactOrders ), FactOrders[is_late] = 1 )
Late Delivery Rate = DIVIDE ( [Late Deliveries], [Valid Delivered Orders] )
Avg Delivery Days = CALCULATE ( AVERAGE ( FactOrders[delivery_days] ), FactOrders[has_valid_delivery] = 1 )
Avg Promised Days = CALCULATE ( AVERAGE ( FactOrders[estimated_days] ), FactOrders[has_valid_delivery] = 1 )
Avg Days Late (late orders) = CALCULATE ( AVERAGE ( FactOrders[delay_days] ), FactOrders[is_late] = 1 )
Avg Approval Hours = AVERAGE ( FactOrders[approval_hours] )
Avg Days to Carrier = CALCULATE ( AVERAGE ( FactOrders[carrier_handover_days] ), FactOrders[has_valid_delivery] = 1 )
Delivered Revenue by Delivery Date = CALCULATE ( [Total Revenue], USERELATIONSHIP ( FactOrders[delivered_date_key], DimDate[date_key] ) )

// ---------- Customer experience
Avg Review Score = CALCULATE ( AVERAGE ( FactOrders[review_score] ), FactOrders[is_revenue_order] = 1 )
Reviewed Orders = CALCULATE ( COUNTROWS ( FactOrders ), NOT ISBLANK ( FactOrders[review_score] ), FactOrders[is_revenue_order] = 1 )
Low Review Rate = DIVIDE ( CALCULATE ( COUNTROWS ( FactOrders ), FactOrders[review_score] <= 2, FactOrders[is_revenue_order] = 1 ), [Reviewed Orders] )
Five Star Rate = DIVIDE ( CALCULATE ( COUNTROWS ( FactOrders ), FactOrders[review_score] = 5, FactOrders[is_revenue_order] = 1 ), [Reviewed Orders] )
Reviews With Comment % = DIVIDE ( CALCULATE ( COUNTROWS ( FactReviews ), FactReviews[is_latest_for_order] = 1, FactReviews[has_comment] = 1 ), CALCULATE ( COUNTROWS ( FactReviews ), FactReviews[is_latest_for_order] = 1 ) )
Negative Sentiment % (lexicon) = DIVIDE ( CALCULATE ( COUNTROWS ( BI_ReviewSentiment ), BI_ReviewSentiment[lex_label] = "negative" ), COUNTROWS ( BI_ReviewSentiment ) )
Positive Sentiment % (lexicon) = DIVIDE ( CALCULATE ( COUNTROWS ( BI_ReviewSentiment ), BI_ReviewSentiment[lex_label] = "positive" ), COUNTROWS ( BI_ReviewSentiment ) )
Theme Prevalence % = AVERAGE ( BI_ReviewThemes[pct_in_group] )

// ---------- Customers (BI_CustomerSegments is at customer grain)
Segment Customers = DISTINCTCOUNT ( BI_CustomerSegments[customer_unique_id] )
Segment Revenue = SUM ( BI_CustomerSegments[monetary] )
Segment Revenue Share = DIVIDE ( [Segment Revenue], CALCULATE ( [Segment Revenue], ALL ( BI_CustomerSegments[segment] ) ) )
Repeat Customer Rate = DIVIDE ( CALCULATE ( DISTINCTCOUNT ( BI_CustomerSegments[customer_unique_id] ), BI_CustomerSegments[frequency] >= 2 ), [Segment Customers] )
Avg Recency Days = AVERAGE ( BI_CustomerSegments[recency_days] )
Inactive >180d % = DIVIDE ( CALCULATE ( [Segment Customers], BI_CustomerSegments[is_inactive_180d] = 1 ), [Segment Customers] )

// ---------- Payments (FactPayments grain = payment record)
Payment Value = CALCULATE ( SUM ( FactPayments[payment_value] ), FactPayments[is_revenue_order] = 1 )
Payment Value Share = DIVIDE ( [Payment Value], CALCULATE ( [Payment Value], ALLSELECTED ( FactPayments[payment_type] ) ) )
Avg Installments = CALCULATE ( AVERAGE ( FactPayments[payment_installments] ), FactPayments[payment_type] = "credit_card" )

// ---------- Sellers (BI_SellerPerformance at seller grain)
Seller Count = DISTINCTCOUNT ( FactOrderItems[seller_id] )
Seller Late Rate = AVERAGEX ( VALUES ( BI_SellerPerformance[seller_id] ), BI_SellerPerformance[late_rate] )
Revenue per Seller = DIVIDE ( [Item Revenue], [Seller Count] )

// ---------- Predictive analytics
Predicted High-Risk Orders = CALCULATE ( DISTINCTCOUNT ( BI_DeliveryPredictions[order_id] ), BI_DeliveryPredictions[risk_band] = "High" )
Avg Late Probability = AVERAGE ( BI_DeliveryPredictions[late_probability] )
Actual Late Rate (scored orders) = AVERAGE ( BI_DeliveryPredictions[actual_late] )
Flagged Orders = CALCULATE ( COUNTROWS ( BI_DeliveryPredictions ), BI_DeliveryPredictions[predicted_late] = 1 )
Realised Precision = DIVIDE ( CALCULATE ( COUNTROWS ( BI_DeliveryPredictions ), BI_DeliveryPredictions[predicted_late] = 1, BI_DeliveryPredictions[actual_late] = 1 ), [Flagged Orders] )
Realised Recall = DIVIDE ( CALCULATE ( COUNTROWS ( BI_DeliveryPredictions ), BI_DeliveryPredictions[predicted_late] = 1, BI_DeliveryPredictions[actual_late] = 1 ), CALCULATE ( COUNTROWS ( BI_DeliveryPredictions ), BI_DeliveryPredictions[actual_late] = 1 ) )
Forecast Actual = CALCULATE ( SUM ( BI_Forecast[value] ), BI_Forecast[series_type] = "Actual" )
Forecast Backtest = CALCULATE ( SUM ( BI_Forecast[value] ), BI_Forecast[series_type] = "Backtest forecast (1w ahead)" )
Forecast Projection = CALCULATE ( SUM ( BI_Forecast[value] ), BI_Forecast[series_type] = "Projection (unvalidated)" )
Forecast Lower 95 = CALCULATE ( SUM ( BI_Forecast[lo95] ), BI_Forecast[series_type] = "Projection (unvalidated)" )
Forecast Upper 95 = CALCULATE ( SUM ( BI_Forecast[hi95] ), BI_Forecast[series_type] = "Projection (unvalidated)" )
Forecast Error % (backtest) = DIVIDE ( [Forecast Backtest] - [Forecast Actual], [Forecast Actual] )

// ---------- Helper: dynamic title / disclaimer
Data Coverage Note = "Data: Olist 2016-2018. Continuous trading Jan-2017 to Aug-2018. Historical only - not current market conditions."
'''

RELS = """# Power BI model: relationships (all single-direction, many-to-one, unless noted)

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
"""

def reference_values(out):
    con = sqlite3.connect(DB_PATH)
    q = {"Total Revenue": "SELECT SUM(items_revenue) FROM FactOrders WHERE order_status NOT IN ('canceled','unavailable') AND item_count>0",
         "Total Freight": "SELECT SUM(freight_total) FROM FactOrders WHERE order_status NOT IN ('canceled','unavailable') AND item_count>0",
         "Total Orders": "SELECT COUNT(*) FROM FactOrders WHERE order_status NOT IN ('canceled','unavailable') AND item_count>0",
         "Average Order Value": "SELECT SUM(items_revenue)*1.0/COUNT(*) FROM FactOrders WHERE order_status NOT IN ('canceled','unavailable') AND item_count>0",
         "Unique Customers": "SELECT COUNT(DISTINCT customer_unique_id) FROM FactOrders WHERE order_status NOT IN ('canceled','unavailable') AND item_count>0",
         "Delivered Orders": "SELECT COUNT(*) FROM FactOrders WHERE order_status='delivered'",
         "Valid Delivered Orders": "SELECT COUNT(*) FROM FactOrders WHERE has_valid_delivery=1",
         "Late Delivery Rate": "SELECT AVG(is_late) FROM FactOrders WHERE has_valid_delivery=1",
         "Avg Delivery Days": "SELECT AVG(delivery_days) FROM FactOrders WHERE has_valid_delivery=1",
         "Avg Review Score": "SELECT AVG(review_score) FROM FactOrders WHERE order_status NOT IN ('canceled','unavailable') AND item_count>0",
         "Low Review Rate": "SELECT AVG(CASE WHEN review_score<=2 THEN 1.0 ELSE 0 END) FROM FactOrders WHERE review_score IS NOT NULL AND order_status NOT IN ('canceled','unavailable') AND item_count>0",
         "Item Revenue": "SELECT SUM(i.price) FROM FactOrderItems i JOIN FactOrders o USING(order_id) WHERE o.order_status NOT IN ('canceled','unavailable') AND o.item_count>0",
         "Payment Value (revenue orders)": "SELECT SUM(p.payment_value) FROM FactPayments p JOIN FactOrders o USING(order_id) WHERE o.order_status NOT IN ('canceled','unavailable') AND o.item_count>0",
         "Repeat Customer Rate": "SELECT AVG(n>=2) FROM (SELECT COUNT(*) n FROM FactOrders WHERE order_status NOT IN ('canceled','unavailable') AND item_count>0 GROUP BY customer_unique_id)"}
    rows = [dict(measure=k, expected_value=con.execute(v).fetchone()[0], computed_by="SQL on warehouse (independent of DAX)") for k, v in q.items()]
    pd.DataFrame(rows).to_csv(PBI / "BI_Reference_Values.csv", index=False)
    # cross-check against the exported CSV the report will actually load
    fo = out["FactOrders"]; rv = fo[fo.is_revenue_order == 1]
    chk = dict(Total_Revenue=rv.items_revenue.sum(), Total_Orders=len(rv), Late_rate=fo[fo.has_valid_delivery == 1].is_late.mean())
    assert abs(chk["Total_Revenue"] - rows[0]["expected_value"]) < 0.01 and chk["Total_Orders"] == rows[2]["expected_value"]
    return rows

def run():
    out = export_tables(); write_m(out)
    (PBI / "measures.dax").write_text(DAX); (PBI / "model_relationships.md").write_text(RELS)
    ref = reference_values(out)
    # data size report
    sizes = {p.name: round(p.stat().st_size / 1e6, 2) for p in sorted(DATA.glob("*.csv"))}
    json.dump(sizes, open(PBI / "data_file_sizes_mb.json", "w"), indent=1)
    return out, ref

if __name__ == "__main__":
    from .logging_setup import setup; setup(); run()
