"""Data dictionary generator. Introspects the real warehouse + analytic outputs and FAILS if any column lacks a description."""
import sqlite3, re
import pandas as pd
from .config import DB_PATH, PBI, DOCS, TABLES

D = {  # generic column descriptions (apply wherever the column name appears unless overridden in T)
 "order_id": "Order identifier (source: orders.order_id). Primary key of FactOrders.", "customer_id": "Per-order customer key in source data (changes for each order of the same person).",
 "customer_unique_id": "Stable person-level customer identifier; the true customer grain.", "customer_zip_code_prefix": "First 5 digits of customer zip code; links to DimGeography (NULL if no coordinates exist).",
 "customer_state": "Brazilian state (UF) of the customer for that order.", "purchase_date_key": "Purchase date as integer YYYYMMDD; FK to DimDate.", "estimated_delivery_date_key": "Promised delivery date key (YYYYMMDD).",
 "delivered_date_key": "Actual customer delivery date key (YYYYMMDD); NULL if not delivered.", "order_status": "Order lifecycle status: delivered, shipped, canceled, unavailable, invoiced, processing, created, approved.",
 "purchase_ts": "Order purchase timestamp (local platform time).", "approved_ts": "Payment approval timestamp.", "carrier_ts": "Timestamp the seller handed the order to the logistics carrier.", "delivered_ts": "Timestamp the customer received the order.",
 "estimated_delivery_ts": "Promised (estimated) delivery date shown to the customer at purchase.", "item_count": "Number of item lines in the order (0 for orders without items).", "seller_count": "Distinct sellers in the order.", "product_count": "Distinct products in the order.",
 "items_revenue": "Order-level sum of item prices (BRL), excluding freight. Revenue measure when is_revenue_order=1.", "freight_total": "Order-level sum of freight charges (BRL).", "order_total": "items_revenue + freight_total (BRL).",
 "payment_total": "Sum of all payment records of the order (BRL); can differ from order_total (vouchers, instalment interest).", "payment_count": "Number of payment records for the order.", "primary_payment_type": "Payment type of the largest payment record in the order.",
 "max_installments": "Maximum number of instalments across the order's payments.", "review_score": "Review score 1-5; at order level it is the most recent review (by answer timestamp).", "review_count": "Number of reviews linked to the order.",
 "is_timestamp_anomaly": "1 if timestamps are out of logical order (e.g. carrier before purchase, delivery before carrier).", "is_delivered": "1 if order_status = delivered.", "has_valid_delivery": "1 if delivered AND delivery timestamps are coherent; population for all delivery KPIs/models.",
 "delivery_days": "Days from purchase to customer delivery (valid deliveries only).", "estimated_days": "Days from purchase to the promised delivery date.", "delay_days": "Delivery date minus promised date in whole days (positive = late); valid deliveries only.",
 "approval_hours": "Hours from purchase to payment approval.", "carrier_handover_days": "Days from purchase to carrier handover.", "is_late": "1 if delivered date is after promised date (day level); NULL when delivery invalid/unknown.",
 "is_revenue_order": "1 if order is not canceled/unavailable and has at least one item; revenue-recognition filter used by all revenue KPIs.",
 "order_item_id": "Sequence number of the item within the order (1..n).", "product_id": "Product identifier.", "seller_id": "Seller identifier.", "shipping_limit_ts": "Seller's deadline to hand the item to the carrier.", "price": "Item price (BRL).", "freight_value": "Freight charged for the item (BRL).",
 "payment_sequential": "Sequence number of the payment within an order.", "payment_type": "Payment method: credit_card, boleto, voucher, debit_card, not_defined.", "payment_installments": "Number of instalments chosen for this payment.", "payment_value": "Payment amount (BRL).",
 "review_id": "Review identifier (re-used across orders in the source; unique only together with order_id).", "has_comment": "1 if the review has a text message.", "comment_length": "Character length of the review message.", "creation_date_key": "Review request creation date key.",
 "creation_ts": "Timestamp the review survey was created/sent.", "answer_ts": "Timestamp the customer answered the survey.", "is_latest_for_order": "1 for the most recent review of the order (used to keep one score per order).",
 "date_key": "Surrogate date key YYYYMMDD (primary key).", "full_date": "Calendar date.", "year": "Calendar year.", "quarter": "Calendar quarter 1-4.", "month": "Month number 1-12.", "month_name": "Month name.", "year_month": "YYYY-MM.", "year_quarter": "YYYY-Qn.",
 "week_start": "Monday of the week (YYYY-MM-DD); weekly forecasting grain.", "iso_week": "ISO week number.", "day_of_week": "Day of week 1=Monday..7=Sunday.", "day_name": "Day name.", "is_weekend": "1 for Saturday/Sunday.",
 "zip_code_prefix": "5-digit zip-code prefix (primary key of DimGeography).", "latitude": "Median latitude of source geolocation points for the prefix (points outside Brazil excluded).", "longitude": "Median longitude for the prefix.", "city": "City name normalised (lower-case, accents removed).",
 "state": "State (UF).", "n_source_points": "Number of raw geolocation rows aggregated into this zip prefix.", "first_purchase_ts": "Customer's first purchase timestamp (any status).", "last_purchase_ts": "Customer's last purchase timestamp (any status).",
 "n_orders_all_status": "Orders placed by the customer regardless of status.", "category_pt": "Product category (Portuguese, source).", "category_en": "Product category (English); 'unknown' if missing, Portuguese name if no translation exists.",
 "name_length": "Characters in product name (source field 'product_name_lenght').", "description_length": "Characters in product description (source field 'product_description_lenght').", "photos_qty": "Number of product photos.", "weight_g": "Product weight in grams (0 treated as unreliable).",
 "length_cm": "Product length (cm).", "height_cm": "Product height (cm).", "width_cm": "Product width (cm).", "volume_cm3": "length x height x width (cm3).",
 # analytics outputs
 "recency_days": "Days between customer's last revenue order and snapshot date (day after last purchase in data).", "frequency": "Number of revenue orders placed by the customer.", "monetary": "Total item revenue of the customer (BRL).", "tenure_days": "Days since customer's first revenue order.",
 "R": "Recency quintile score 1(worst)-5(best).", "F": "Frequency score: 1, 2 or 3+ orders (frequency is degenerate: ~97% single-order).", "M": "Monetary quintile score 1-5.", "cluster": "K-Means cluster id (0 = repeat buyers; 1..k = clusters of one-time buyers).",
 "segment": "Business-language segment label.", "is_inactive_180d": "1 if no purchase in the last 180 days before snapshot. INACTIVE, not 'churned' (insufficient history to define churn).",
 "split": "Chronological split the prediction belongs to (validation/test).", "late_probability": "Model-estimated probability the order will be late.", "predicted_late": "1 if late_probability >= validation-selected threshold.", "actual_late": "Observed late flag (outcome).",
 "risk_band": "Low (<0.33), Medium, High (>0.66) probability band.", "prediction_point": "purchase = at order placement; handover = when order handed to carrier.", "seller_state": "State of the (first-item) seller.",
 "orders": "Order count.", "revenue": "Revenue (BRL).", "items": "Item count.", "reviewed_orders": "Orders with a review score.", "avg_review": "Average review score.", "delivered_orders": "Orders with valid delivery.", "late_rate": "Share of valid deliveries that were late.",
 "avg_delivery_days": "Average delivery days.", "avg_days_to_carrier": "Average days from purchase to carrier handover.",
 "proxy": "Weak sentiment label from stars: negative (1-2), neutral (3), positive (4-5).", "lex_score": "Lexicon sentiment score (positive minus negative term hits, with negation handling).", "lex_label": "Lexicon polarity label.", "p_negative": "TF-IDF logistic-regression P(negative); in-sample for model_split=train/validation.",
 "model_split": "Split used to train/evaluate the text classifier (train/validation/test/not_binary_labelled).",
 "theme": "Keyword-regex review theme.", "pct_in_group": "% of reviews in the focus group (1-2 star for complaints, 4-5 star for praise) mentioning the theme.", "pct_in_other": "% in the opposite group.", "reviews_in_group": "Number of reviews in the focus group mentioning the theme.", "ratio": "pct_in_group / pct_in_other (lift).", "kind": "complaint or praise.",
 "week": "Week start (Monday).", "target": "Forecast target: orders or revenue.", "value": "Value of the series.", "series_type": "Actual, Backtest forecast (1w ahead) or Projection (unvalidated).", "method": "Forecasting method.", "lo80": "Lower 80% empirical interval.", "hi80": "Upper 80% empirical interval.", "lo95": "Lower 95% empirical interval.", "hi95": "Upper 95% empirical interval.",
 "h": "Forecast horizon in weeks.", "n": "Number of evaluation forecasts.", "MAE": "Mean absolute error.", "RMSE": "Root mean squared error.", "MAPE_pct": "Mean absolute percentage error (%).", "bias": "Mean (forecast - actual).", "bias_pct": "Sum of errors / sum of actuals (%).",
 "task": "Modelling task.", "model": "Model name.", "operating_point": "Threshold rule used.", "threshold": "Probability threshold.", "precision": "Precision.", "recall": "Recall.", "f1": "F1-score.", "roc_auc": "ROC-AUC.", "pr_auc": "Average precision (PR-AUC).", "base_rate": "Prevalence of the positive class in the split.",
 "tn": "True negatives.", "fp": "False positives.", "fn": "False negatives.", "tp": "True positives.", "top_decile_capture": "Share of all positives found in the 10% highest-scored orders.", "top_decile_precision": "Positive rate among the 10% highest-scored orders.",
 "check": "Data quality check name.", "table": "Source table checked.", "records_examined": "Records examined.", "failures": "Records failing the check.", "failure_pct": "Failures as % of examined.", "severity": "Severity (Critical/High/Medium/Low/Info/None).", "resolution": "Treatment applied.", "remaining_limitations": "Residual limitation after treatment.",
 "reviews": "Number of reviews.", "mean_lexicon_score": "Mean lexicon score.", "pct_lexicon_negative": "% reviews labelled negative by lexicon.", "pct_lexicon_positive": "% labelled positive by lexicon.", "mean_model_p_negative": "Mean classifier P(negative).",
 "customers": "Customer count.", "recency_days_median": "Median recency (days).", "frequency_mean": "Mean orders per customer.", "monetary_median": "Median customer spend.", "monetary_mean": "Mean customer spend.", "customer_pct": "% of customers.", "revenue_pct": "% of revenue.", "strategy": "Recommended action for the segment.",
}
OVERRIDE = {("DimGeography", "state"): "State (UF) of the zip prefix (modal).", ("DimCustomers", "zip_code_prefix"): "Zip prefix of the customer's latest order.", ("DimCustomers", "city"): "City of the customer's latest order (normalised).",
            ("DimSellers", "city"): "Seller city (normalised).", ("FactReviews", "comment_title"): "Review title text (Portuguese, free text; NULL for ~88%). Excluded from the Power BI export.", ("FactReviews", "comment_message"): "Review message text (Portuguese, free text; NULL for ~59%). Excluded from the Power BI export.", ("FactReviews", "review_score"): "Review score 1-5 (this review).", ("BI_Forecast", "value"): "Weekly orders (count) or revenue (BRL) depending on `target`.",
            ("BI_CustomerSegments", "cluster"): "K-Means cluster id (0 = repeat buyers).", ("FactOrderItems", "customer_state"): "Customer state (denormalised from FactOrders for slicing)."}
THEME_RE = re.compile(r"^theme_")

def describe(table, col):
    if (table, col) in OVERRIDE: return OVERRIDE[(table, col)]
    if THEME_RE.match(col): return f"1 if review text matches the '{col[6:].replace('_', ' ')}' keyword theme."
    return D.get(col)

def build():
    con = sqlite3.connect(DB_PATH); rows, missing = [], []
    for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY 1"):
        for _, c, ty, nn, _, pk in con.execute(f"PRAGMA table_info({t})"):
            d = describe(t, c); rows.append(dict(layer="warehouse", table=t, column=c, data_type=ty, nullable="NO" if nn or pk else "YES", key="PK" if pk else "", description=d))
            if d is None: missing.append((t, c))
    for p in sorted((PBI / "data").glob("BI_*.csv")):
        df = pd.read_csv(p, nrows=5)
        for c in df.columns:
            d = describe(p.stem, c); rows.append(dict(layer="analytics", table=p.stem, column=c, data_type=str(df[c].dtype), nullable="", key="", description=d))
            if d is None: missing.append((p.stem, c))
    if missing: raise ValueError(f"Undocumented columns: {missing}")
    dd = pd.DataFrame(rows); dd.to_csv(TABLES / "data_dictionary.csv", index=False)
    L = ["# Data Dictionary", "", "Auto-generated from the live warehouse schema and analytic outputs (`src/dictionary.py`); generation fails if any column is undocumented.", ""]
    for (layer, t), g in dd.groupby(["layer", "table"], sort=False):
        L += [f"## {t}  _( {layer} )_", "", "| Column | Type | Key | Description |", "|---|---|---|---|"] + [f"| `{r.column}` | {r.data_type} | {r.key} | {r.description} |" for r in g.itertuples()] + [""]
    (DOCS / "data_dictionary.md").write_text("\n".join(L)); return dd
