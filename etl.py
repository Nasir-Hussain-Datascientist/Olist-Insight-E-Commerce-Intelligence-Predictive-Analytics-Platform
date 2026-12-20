"""ETL: raw CSV -> cleaned frames -> star-schema warehouse (SQLite). Raw files are never modified."""
import logging, sqlite3
import numpy as np, pandas as pd
from .config import DB_PATH, SQL_DIR, PROCESSED, BR_LAT, BR_LNG
from .quality import norm_text, TS

log = logging.getLogger(__name__)
fmt = "%Y-%m-%d %H:%M:%S"

def dkey(s: pd.Series) -> pd.Series:
    return pd.to_datetime(s).dt.strftime("%Y%m%d").astype("Int64").where(s.notna())

def tstr(s: pd.Series) -> pd.Series:
    return s.dt.strftime(fmt).where(s.notna(), None)

def build_dim_geography(ge):
    g = ge[ge.geolocation_lat.between(*BR_LAT) & ge.geolocation_lng.between(*BR_LNG)].copy()
    g["city_n"] = norm_text(g.geolocation_city)
    k = "geolocation_zip_code_prefix"
    mode = lambda s: s.mode().iloc[0]
    out = g.groupby(k).agg(latitude=("geolocation_lat", "median"), longitude=("geolocation_lng", "median"),
                           city=("city_n", mode), state=("geolocation_state", mode), n_source_points=("geolocation_lat", "size")).reset_index()
    return out.rename(columns={k: "zip_code_prefix"})

def build_dim_date(dates):
    lo, hi = min(dates), max(dates)
    d = pd.DataFrame({"full_date": pd.date_range(lo.normalize(), hi.normalize(), freq="D")})
    d["date_key"] = d.full_date.dt.strftime("%Y%m%d").astype(int)
    d["year"] = d.full_date.dt.year; d["quarter"] = d.full_date.dt.quarter; d["month"] = d.full_date.dt.month
    d["month_name"] = d.full_date.dt.month_name(); d["year_month"] = d.full_date.dt.strftime("%Y-%m")
    d["year_quarter"] = d.year.astype(str) + "-Q" + d.quarter.astype(str)
    d["week_start"] = (d.full_date - pd.to_timedelta(d.full_date.dt.dayofweek, unit="D")).dt.strftime("%Y-%m-%d")
    d["iso_week"] = d.full_date.dt.isocalendar().week.astype(int)
    d["day_of_week"] = d.full_date.dt.dayofweek + 1; d["day_name"] = d.full_date.dt.day_name()
    d["is_weekend"] = (d.day_of_week >= 6).astype(int); d["full_date"] = d.full_date.dt.strftime("%Y-%m-%d")
    return d[["date_key", "full_date", "year", "quarter", "month", "month_name", "year_month", "year_quarter", "week_start",
              "iso_week", "day_of_week", "day_name", "is_weekend"]]

def transform(raw: dict) -> dict:
    o, cu, it, pa, rv, pr, se, ge, tr = (raw[k].copy() for k in
        ["orders", "customers", "items", "payments", "reviews", "products", "sellers", "geolocation", "category_translation"])
    for c in TS: o[c] = pd.to_datetime(o[c], errors="coerce")
    o = o.drop_duplicates("order_id")
    geo = build_dim_geography(ge); gz = set(geo.zip_code_prefix)
    # ---- items / payments / reviews (dedupe on keys; nothing else dropped)
    it = it.drop_duplicates(["order_id", "order_item_id"]); it["shipping_limit_date"] = pd.to_datetime(it.shipping_limit_date, errors="coerce")
    pa = pa.drop_duplicates(["order_id", "payment_sequential"])
    rv["review_creation_date"] = pd.to_datetime(rv.review_creation_date, errors="coerce")
    rv["review_answer_timestamp"] = pd.to_datetime(rv.review_answer_timestamp, errors="coerce")
    rv = rv.drop_duplicates(["review_id", "order_id"]).copy()
    rv = rv.sort_values(["order_id", "review_answer_timestamp", "review_creation_date"])
    rv["is_latest_for_order"] = (~rv.duplicated("order_id", keep="last")).astype(int)
    rv["comment_message"] = rv.review_comment_message.where(rv.review_comment_message.notna(), None)
    rv["has_comment"] = rv.review_comment_message.notna().astype(int)
    rv["comment_length"] = rv.review_comment_message.fillna("").str.len()
    # ---- order-level aggregates (pre-aggregated to prevent fan-out)
    ia = it.groupby("order_id").agg(item_count=("order_item_id", "size"), seller_count=("seller_id", "nunique"),
                                    product_count=("product_id", "nunique"), items_revenue=("price", "sum"), freight_total=("freight_value", "sum"))
    pa_s = pa.sort_values(["order_id", "payment_value"], ascending=[True, False])
    prim = pa_s.drop_duplicates("order_id").set_index("order_id").payment_type.rename("primary_payment_type")
    pg = pa.groupby("order_id").agg(payment_total=("payment_value", "sum"), payment_count=("payment_sequential", "size"),
                                    max_installments=("payment_installments", "max")).join(prim)
    ra = rv[rv.is_latest_for_order == 1].set_index("order_id").review_score.rename("review_score")
    rc = rv.groupby("order_id").size().rename("review_count")
    cu_map = cu.drop_duplicates("customer_id").set_index("customer_id")
    f = o.set_index("order_id").join([ia, pg, ra, rc]).reset_index()
    f[["item_count", "seller_count", "product_count", "review_count"]] = f[["item_count", "seller_count", "product_count", "review_count"]].fillna(0).astype(int)
    f[["items_revenue", "freight_total"]] = f[["items_revenue", "freight_total"]].fillna(0.0)
    f["order_total"] = f.items_revenue + f.freight_total
    f["customer_unique_id"] = f.customer_id.map(cu_map.customer_unique_id)
    f["customer_zip_code_prefix"] = f.customer_id.map(cu_map.customer_zip_code_prefix).where(lambda s: s.isin(gz))
    f["customer_state"] = f.customer_id.map(cu_map.customer_state)
    p, a, ca, de, es = (f[c] for c in ["order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
                                      "order_delivered_customer_date", "order_estimated_delivery_date"])
    anomaly = (a < p) | (ca < p) | (de < ca) | (de < p) | (es < p)
    f["is_timestamp_anomaly"] = anomaly.fillna(False).astype(int)
    f["is_delivered"] = (f.order_status == "delivered").astype(int)
    valid = (f.order_status == "delivered") & de.notna() & ~anomaly.fillna(False)
    f["has_valid_delivery"] = valid.astype(int)
    day = pd.Timedelta(days=1)
    f["delivery_days"] = ((de - p) / day).where(valid)
    f["estimated_days"] = ((es - p) / day)
    f["delay_days"] = ((de.dt.normalize() - es.dt.normalize()) / day).where(valid)     # day-level vs promised date
    f["approval_hours"] = ((a - p) / pd.Timedelta(hours=1)).where(a >= p)
    f["carrier_handover_days"] = ((ca - p) / day).where(ca >= p)
    f["is_late"] = (f.delay_days > 0).astype("Int64").where(valid)
    # ---- dims
    cust = cu.merge(f[["customer_id", "order_purchase_timestamp"]], on="customer_id", how="left").sort_values("order_purchase_timestamp")
    last = cust.drop_duplicates("customer_unique_id", keep="last").set_index("customer_unique_id")
    dc = pd.DataFrame({"zip_code_prefix": last.customer_zip_code_prefix.where(last.customer_zip_code_prefix.isin(gz)),
                       "city": norm_text(last.customer_city), "state": last.customer_state})
    dc["first_purchase_ts"] = tstr(cust.groupby("customer_unique_id").order_purchase_timestamp.min())
    dc["last_purchase_ts"] = tstr(cust.groupby("customer_unique_id").order_purchase_timestamp.max())
    dc["n_orders_all_status"] = cust.groupby("customer_unique_id").customer_id.nunique()
    dc = dc.reset_index()
    prd = pr.drop_duplicates("product_id").merge(tr, on="product_category_name", how="left")
    prd["category_en"] = prd.product_category_name_english.fillna(prd.product_category_name).fillna("unknown")
    prd["volume_cm3"] = prd.product_length_cm * prd.product_height_cm * prd.product_width_cm
    prd = prd.rename(columns={"product_category_name": "category_pt", "product_name_lenght": "name_length", "product_description_lenght": "description_length",
                              "product_photos_qty": "photos_qty", "product_weight_g": "weight_g", "product_length_cm": "length_cm",
                              "product_height_cm": "height_cm", "product_width_cm": "width_cm"})
    prd = prd[["product_id", "category_pt", "category_en", "name_length", "description_length", "photos_qty", "weight_g", "length_cm", "height_cm", "width_cm", "volume_cm3"]]
    sel = se.drop_duplicates("seller_id").copy()
    ds = pd.DataFrame({"seller_id": sel.seller_id, "zip_code_prefix": sel.seller_zip_code_prefix.where(sel.seller_zip_code_prefix.isin(gz)),
                       "city": norm_text(sel.seller_city), "state": sel.seller_state})
    alld = pd.concat([f[TS].stack(), it.shipping_limit_date.dropna(), rv.review_creation_date.dropna()])
    ddate = build_dim_date(alld)
    # ---- fact frames in DDL column order
    fo = pd.DataFrame({
        "order_id": f.order_id, "customer_id": f.customer_id, "customer_unique_id": f.customer_unique_id,
        "customer_zip_code_prefix": f.customer_zip_code_prefix, "customer_state": f.customer_state,
        "purchase_date_key": dkey(p), "estimated_delivery_date_key": dkey(es), "delivered_date_key": dkey(de),
        "order_status": f.order_status, "purchase_ts": tstr(p), "approved_ts": tstr(a), "carrier_ts": tstr(ca), "delivered_ts": tstr(de), "estimated_delivery_ts": tstr(es)})
    for c in ["item_count", "seller_count", "product_count", "items_revenue", "freight_total", "order_total", "payment_total", "payment_count",
              "primary_payment_type", "max_installments", "review_score", "review_count", "is_timestamp_anomaly", "is_delivered", "has_valid_delivery",
              "delivery_days", "estimated_days", "delay_days", "approval_hours", "carrier_handover_days", "is_late"]:
        fo[c] = f[c]
    fo["delivered_date_key"] = fo.delivered_date_key
    pdk = f.set_index("order_id").order_purchase_timestamp
    foi = it.assign(purchase_date_key=dkey(it.order_id.map(pdk)), shipping_limit_ts=tstr(it.shipping_limit_date))[
        ["order_id", "order_item_id", "product_id", "seller_id", "purchase_date_key", "shipping_limit_ts", "price", "freight_value"]]
    fp = pa.assign(purchase_date_key=dkey(pa.order_id.map(pdk)))[["order_id", "payment_sequential", "payment_type", "payment_installments", "payment_value", "purchase_date_key"]]
    fr = pd.DataFrame({"review_id": rv.review_id, "order_id": rv.order_id, "review_score": rv.review_score,
                       "comment_title": rv.review_comment_title.where(rv.review_comment_title.notna(), None),
                       "comment_message": rv.comment_message, "has_comment": rv.has_comment, "comment_length": rv.comment_length,
                       "creation_date_key": dkey(rv.review_creation_date), "creation_ts": tstr(rv.review_creation_date),
                       "answer_ts": tstr(rv.review_answer_timestamp), "is_latest_for_order": rv.is_latest_for_order})
    return dict(DimDate=ddate, DimGeography=geo, DimCustomers=dc, DimProducts=prd, DimSellers=ds,
                FactOrders=fo, FactOrderItems=foi, FactPayments=fp, FactReviews=fr)

LOAD_ORDER = ["DimDate", "DimGeography", "DimCustomers", "DimProducts", "DimSellers", "FactOrders", "FactOrderItems", "FactPayments", "FactReviews"]

def load_warehouse(tables: dict, db_path=DB_PATH):
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists(): db_path.unlink()
    con = sqlite3.connect(db_path)
    con.executescript((SQL_DIR / "ddl" / "01_schema.sql").read_text())
    for t in LOAD_ORDER:
        df = tables[t].astype(object).where(tables[t].notna(), None)
        cols = list(df.columns)
        con.executemany(f"INSERT INTO {t} ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})",
                        [tuple(None if (isinstance(v, float) and np.isnan(v)) else (v.item() if hasattr(v, "item") else v) for v in r) for r in df.itertuples(index=False, name=None)])
        con.commit(); log.info("Loaded %-15s %8d rows", t, len(df))
        tables[t].to_csv(PROCESSED / f"{t}.csv", index=False)
    fk = con.execute("PRAGMA foreign_key_check").fetchall()
    if fk: raise RuntimeError(f"Foreign key violations: {fk[:5]} ({len(fk)} total)")
    con.execute("ANALYZE"); con.commit(); con.close()
    log.info("Warehouse built at %s (FK check passed)", db_path)
