"""Leakage-safe feature engineering.
PREDICTION POINT (Model A): the moment the order is placed/paid (purchase timestamp). Only information known then is used:
order composition, product/seller attributes, route geography, promised delivery window, payment choice, calendar, and
*historical* seller/state/route late rates computed strictly from orders DELIVERED BEFORE this order's purchase time.
Excluded (post-purchase): approval time, carrier handover, actual delivery dates, review data."""
import sqlite3
import numpy as np, pandas as pd
from .config import DB_PATH

LEAKY = {"approved_ts", "carrier_ts", "delivered_ts", "delivery_days", "delay_days", "approval_hours", "carrier_handover_days",
         "review_score", "is_late", "has_valid_delivery", "delivered_date_key", "order_status", "is_delivered", "is_timestamp_anomaly"}

def past_rate(keys, purchase_ts, delivered_ts, late, prior, strength=20):
    """Smoothed late rate for each row using only rows of the same key delivered strictly before this row's purchase_ts.
    Rows without a delivery (late NaN) never contribute. Returns (rate, n_prior)."""
    df = pd.DataFrame({"k": keys, "p": purchase_ts, "d": delivered_ts, "late": late})
    rate = np.full(len(df), prior, dtype=float); n = np.zeros(len(df))
    ev = df.dropna(subset=["d", "late"])
    for k, idx in df.groupby("k").groups.items():
        e = ev[ev.k == k].sort_values("d")
        if e.empty: continue
        dd = e.d.values; cl = np.cumsum(e.late.values.astype(float))
        pos = np.searchsorted(dd, df.loc[idx, "p"].values, side="left")      # deliveries strictly before purchase
        cnt = pos; lt = np.where(pos > 0, cl[np.maximum(pos - 1, 0)], 0.0)
        rate[df.index.get_indexer(idx)] = (lt + strength * prior) / (cnt + strength); n[df.index.get_indexer(idx)] = cnt
    return rate, n

def recent_window_mean(purchase_ts, delivered_ts, value, days, prior):
    """Mean of `value` over ALL orders delivered in [purchase-days, purchase) as-of each row (system-wide regime signal)."""
    ev = pd.DataFrame({"d": delivered_ts, "v": value}).dropna().sort_values("d")
    dd = ev.d.values; cs = np.concatenate([[0.0], np.cumsum(ev.v.values.astype(float))])
    p = purchase_ts.values; hi = np.searchsorted(dd, p, side="left"); lo = np.searchsorted(dd, p - np.timedelta64(days, "D"), side="left")
    cnt = hi - lo
    return np.where(cnt >= 30, (cs[hi] - cs[lo]) / np.maximum(cnt, 1), prior)

def haversine(lat1, lon1, lat2, lon2):
    p = np.pi / 180
    a = np.sin((lat2 - lat1) * p / 2) ** 2 + np.cos(lat1 * p) * np.cos(lat2 * p) * np.sin((lon2 - lon1) * p / 2) ** 2
    return 12742 * np.arcsin(np.sqrt(a))

def build_order_base(con=None):
    con = con or sqlite3.connect(DB_PATH)
    q = """
    SELECT o.order_id, o.customer_unique_id, o.customer_state, o.purchase_ts, o.delivered_ts, o.estimated_delivery_ts, o.estimated_days, o.is_late, o.has_valid_delivery,
           o.item_count, o.seller_count, o.product_count, o.items_revenue, o.freight_total, o.primary_payment_type, o.max_installments, o.payment_count, o.review_score,
           o.delivery_days, o.delay_days, o.approval_hours, o.carrier_handover_days, o.carrier_ts,
           fi.seller_id, s.state AS seller_state, gs.latitude AS s_lat, gs.longitude AS s_lng, gc.latitude AS c_lat, gc.longitude AS c_lng,
           fi.product_id, p.category_en AS first_category, p.photos_qty, p.description_length,
           a.total_weight_g, a.max_volume_cm3, a.min_ship_limit_ts
    FROM FactOrders o
    LEFT JOIN FactOrderItems fi ON fi.order_id=o.order_id AND fi.order_item_id=1
    LEFT JOIN DimSellers s ON s.seller_id=fi.seller_id
    LEFT JOIN DimGeography gs ON gs.zip_code_prefix=s.zip_code_prefix
    LEFT JOIN DimGeography gc ON gc.zip_code_prefix=o.customer_zip_code_prefix
    LEFT JOIN DimProducts p ON p.product_id=fi.product_id
    LEFT JOIN (SELECT i.order_id, SUM(dp.weight_g) AS total_weight_g, MAX(dp.volume_cm3) AS max_volume_cm3, MIN(i.shipping_limit_ts) AS min_ship_limit_ts
               FROM FactOrderItems i JOIN DimProducts dp ON dp.product_id=i.product_id GROUP BY i.order_id) a ON a.order_id=o.order_id
    WHERE o.item_count>0 AND o.order_status NOT IN ('canceled','unavailable')"""
    d = pd.read_sql_query(q, con, parse_dates=["purchase_ts", "delivered_ts", "estimated_delivery_ts", "min_ship_limit_ts", "carrier_ts"])
    return d

def delivery_features(d: pd.DataFrame, prior_rate: float, prior_days: float = 12.0, point: str = "purchase"):
    """Return (X, meta) for Model A. `prior_rate` must come from TRAINING data only."""
    d = d.sort_values("purchase_ts").reset_index(drop=True)
    X = pd.DataFrame(index=d.index)
    X["promised_days"] = d.estimated_days
    X["purch_dow"] = d.purchase_ts.dt.dayofweek; X["purch_hour"] = d.purchase_ts.dt.hour
    X["item_count"] = d.item_count; X["seller_count"] = d.seller_count; X["product_count"] = d.product_count
    X["items_revenue"] = d.items_revenue; X["freight_total"] = d.freight_total; X["freight_ratio"] = d.freight_total / d.items_revenue.replace(0, np.nan)
    X["total_weight_kg"] = d.total_weight_g / 1000; X["max_volume_l"] = d.max_volume_cm3 / 1000
    X["photos_qty"] = d.photos_qty; X["description_length"] = d.description_length
    X["distance_km"] = haversine(d.s_lat, d.s_lng, d.c_lat, d.c_lng)
    X["same_state"] = (d.seller_state == d.customer_state).astype(int)
    X["ship_limit_days"] = (d.min_ship_limit_ts - d.purchase_ts).dt.total_seconds() / 86400
    X["max_installments"] = d.max_installments; X["payment_count"] = d.payment_count
    X["is_boleto"] = (d.primary_payment_type == "boleto").astype(int)
    # historical (as-of purchase) late rates; valid only where delivery observed
    late = d.is_late.astype(float).where(d.has_valid_delivery == 1)
    dl = d.delivered_ts.where(d.has_valid_delivery == 1)
    X["seller_hist_late_rate"], n = past_rate(d.seller_id.fillna("na"), d.purchase_ts, dl, late, prior_rate); X["seller_hist_orders"] = np.log1p(n)
    X["cust_state_hist_late_rate"], _ = past_rate(d.customer_state, d.purchase_ts, dl, late, prior_rate, strength=50)
    route = d.seller_state.fillna("na") + ">" + d.customer_state
    X["route_hist_late_rate"], _ = past_rate(route, d.purchase_ts, dl, late, prior_rate, strength=30)
    # promise tightness vs realistic transit (as-of history of ACTUAL delivery days; drift-robust)
    dd_ = d.delivery_days.where(d.has_valid_delivery == 1)
    X["route_hist_days"], _ = past_rate(route, d.purchase_ts, dl, dd_, prior_days, strength=30)
    X["cust_state_hist_days"], _ = past_rate(d.customer_state, d.purchase_ts, dl, dd_, prior_days, strength=50)
    X["promise_slack_route"] = X.promised_days - X.route_hist_days
    X["promise_slack_state"] = X.promised_days - X.cust_state_hist_days
    X["promise_ratio_route"] = X.promised_days / X.route_hist_days
    X["recent14d_late_rate"] = recent_window_mean(d.purchase_ts, dl, late, 14, prior_rate)
    X["recent14d_delivery_days"] = recent_window_mean(d.purchase_ts, dl, dd_, 14, prior_days)
    if point == "handover":   # PREDICTION POINT A2: order handed to the carrier (carrier_ts known; delivery outcome still unknown)
        X["approval_hours"] = d.approval_hours; X["handover_days"] = d.carrier_handover_days
        X["remaining_promised_days"] = d.estimated_days - d.carrier_handover_days
        X["handover_after_ship_limit_days"] = (d.carrier_ts - d.min_ship_limit_ts).dt.total_seconds() / 86400
        X["remaining_vs_route_days"] = X.remaining_promised_days - (X.route_hist_days - X.handover_days).clip(lower=0)
    top = d.first_category.value_counts().head(15).index
    cat = d.first_category.where(d.first_category.isin(top), "other")
    X = pd.concat([X, pd.get_dummies(cat, prefix="cat", dtype=int), pd.get_dummies(d.customer_state, prefix="cstate", dtype=int),
                   pd.get_dummies(d.seller_state.fillna("NA"), prefix="sstate", dtype=int)], axis=1)
    return X, d
