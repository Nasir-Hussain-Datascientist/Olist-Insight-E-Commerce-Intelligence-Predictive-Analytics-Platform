"""Data quality framework. Runs on RAW data; each check logs examined/failed/severity/resolution."""
import logging, unicodedata
import numpy as np, pandas as pd
from .config import BR_LAT, BR_LNG, TABLES

log = logging.getLogger(__name__)
TS = ["order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
      "order_delivered_customer_date", "order_estimated_delivery_date"]
VALID_STATUS = {"delivered", "shipped", "canceled", "unavailable", "invoiced", "processing", "created", "approved"}
VALID_PAY = {"credit_card", "boleto", "voucher", "debit_card", "not_defined"}
VALID_UF = set("AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split())

class Checker:
    def __init__(self):
        self.rows = []
    def add(self, name, table, examined, failed, severity, resolution, limitation=""):
        failed = int(failed); examined = int(examined)
        self.rows.append(dict(check=name, table=table, records_examined=examined, failures=failed,
                              failure_pct=round(100 * failed / examined, 4) if examined else 0.0,
                              severity=severity if failed else "None", resolution=resolution if failed else "No action required",
                              remaining_limitations=limitation if failed else ""))
        log.info("DQ %-48s %8d / %-8d", name, failed, examined)
    def frame(self):
        return pd.DataFrame(self.rows)

def norm_text(s: pd.Series) -> pd.Series:
    f = lambda x: unicodedata.normalize("NFKD", x).encode("ascii", "ignore").decode().lower().strip() if isinstance(x, str) else x
    return s.map(f)

def run_checks(raw: dict) -> pd.DataFrame:
    c = Checker()
    o, cu, it, pa, rv, pr, se, ge, tr = (raw[k] for k in
        ["orders", "customers", "items", "payments", "reviews", "products", "sellers", "geolocation", "category_translation"])
    # ---- missing values
    for name, df, cols, sev, res, lim in [
        ("orders", o, ["order_approved_at", "order_delivered_carrier_date", "order_delivered_customer_date"], "Info",
         "Retained as NULL; nulls are expected for undelivered/cancelled orders (validated separately)", ""),
        ("products", pr, ["product_category_name", "product_name_lenght", "product_description_lenght", "product_photos_qty",
                          "product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm"], "Medium",
         "Category set to 'unknown'; dimensions left NULL (no imputation in warehouse)", "Products without category cannot be analysed by category"),
        ("reviews", rv, ["review_comment_message", "review_comment_title"], "Info", "Retained as NULL; most customers leave no text", "Text analytics covers only reviewers who wrote comments"),
    ]:
        for col in cols:
            c.add(f"missing_values:{name}.{col}", name, len(df), df[col].isna().sum(), sev, res, lim)
    # ---- duplicates
    c.add("duplicate_pk:orders.order_id", "orders", len(o), o.order_id.duplicated().sum(), "Critical", "Drop exact duplicates")
    c.add("duplicate_pk:customers.customer_id", "customers", len(cu), cu.customer_id.duplicated().sum(), "Critical", "Drop duplicates")
    c.add("duplicate_pk:items(order_id,order_item_id)", "items", len(it), it.duplicated(["order_id", "order_item_id"]).sum(), "Critical", "Drop duplicates")
    c.add("duplicate_pk:payments(order_id,payment_sequential)", "payments", len(pa), pa.duplicated(["order_id", "payment_sequential"]).sum(), "Critical", "Drop duplicates")
    c.add("duplicate_pk:products.product_id", "products", len(pr), pr.product_id.duplicated().sum(), "Critical", "Drop duplicates")
    c.add("duplicate_pk:sellers.seller_id", "sellers", len(se), se.seller_id.duplicated().sum(), "Critical", "Drop duplicates")
    c.add("duplicate_rows:reviews.review_id (reused across orders)", "reviews", len(rv), rv.review_id.duplicated().sum(), "Medium",
          "Warehouse key is (review_id, order_id); exact duplicate pairs dropped", "review_id alone is not a unique identifier in the source")
    c.add("duplicate_rows:reviews(review_id,order_id)", "reviews", len(rv), rv.duplicated(["review_id", "order_id"]).sum(), "Medium", "Drop exact key duplicates")
    multi = rv.order_id.duplicated(keep=False)
    c.add("orders_with_multiple_reviews", "reviews", rv.order_id.nunique(), rv[multi].order_id.nunique(), "Medium",
          "All reviews kept in FactReviews; FactOrders uses the most recent review (by answer timestamp) to keep order grain",
          "Order-level review score reflects the latest review only")
    c.add("duplicate_rows:geolocation (full-row)", "geolocation", len(ge), ge.duplicated().sum(), "Low",
          "Aggregated to one row per zip prefix (median coordinates, modal city/state)", "Zip-prefix centroid, not exact address")
    # ---- types / timestamps
    ots = o[TS].apply(pd.to_datetime, errors="coerce")
    for col in TS:
        bad = ots[col].isna() & o[col].notna()
        c.add(f"invalid_timestamp:{col}", "orders", o[col].notna().sum(), bad.sum(), "High", "Set to NULL")
    c.add("timestamp_order:approved<purchase", "orders", ots.order_approved_at.notna().sum(), (ots.order_approved_at < ots.order_purchase_timestamp).sum(), "High", "Flagged")
    c.add("timestamp_order:carrier<purchase", "orders", ots.order_delivered_carrier_date.notna().sum(),
          (ots.order_delivered_carrier_date < ots.order_purchase_timestamp).sum(), "High", "Flagged (is_timestamp_anomaly); excluded from delivery-time stats")
    c.add("timestamp_order:customer_delivery<carrier", "orders", ots.order_delivered_customer_date.notna().sum(),
          (ots.order_delivered_customer_date < ots.order_delivered_carrier_date).sum(), "High", "Flagged; excluded from delivery-time stats")
    c.add("impossible_delivery:delivery<purchase", "orders", ots.order_delivered_customer_date.notna().sum(),
          (ots.order_delivered_customer_date < ots.order_purchase_timestamp).sum(), "Critical", "Flagged; excluded")
    c.add("impossible_estimate:estimate<purchase", "orders", len(o), (ots.order_estimated_delivery_date < ots.order_purchase_timestamp).sum(), "Critical", "Flagged")
    d = o.order_status == "delivered"
    c.add("delivered_without_customer_date", "orders", d.sum(), (d & o.order_delivered_customer_date.isna()).sum(), "Medium",
          "Retained; excluded from delivery-time and late-rate calculations", "Delivered status without date cannot be classified as on-time/late")
    c.add("non_delivered_with_customer_date", "orders", (~d).sum(), (~d & o.order_delivered_customer_date.notna()).sum(), "Medium", "Retained; status kept as source of truth")
    c.add("unexpected_status_value", "orders", len(o), (~o.order_status.isin(VALID_STATUS)).sum(), "High", "Flag")
    c.add("unexpected_payment_type", "payments", len(pa), (~pa.payment_type.isin(VALID_PAY)).sum(), "High", "Flag")
    c.add("payment_type=not_defined", "payments", len(pa), (pa.payment_type == "not_defined").sum(), "Medium", "Retained as 'not_defined'; all have value 0", "")
    c.add("invalid_review_score_range", "reviews", len(rv), (~rv.review_score.between(1, 5)).sum(), "High", "Drop")
    c.add("invalid_state_code:customers", "customers", len(cu), (~cu.customer_state.isin(VALID_UF)).sum(), "High", "Flag")
    c.add("invalid_state_code:sellers", "sellers", len(se), (~se.seller_state.isin(VALID_UF)).sum(), "High", "Flag")
    # ---- monetary
    c.add("negative_price", "items", len(it), (it.price < 0).sum(), "Critical", "Flag")
    c.add("zero_price", "items", len(it), (it.price == 0).sum(), "High", "Flag")
    c.add("negative_freight", "items", len(it), (it.freight_value < 0).sum(), "Critical", "Flag")
    c.add("zero_freight", "items", len(it), (it.freight_value == 0).sum(), "Info", "Retained (free shipping plausible)")
    c.add("negative_payment_value", "payments", len(pa), (pa.payment_value < 0).sum(), "Critical", "Flag")
    c.add("zero_payment_value", "payments", len(pa), (pa.payment_value == 0).sum(), "Medium", "Retained, flagged", "")
    c.add("invalid_installments(<1)", "payments", len(pa), (pa.payment_installments < 1).sum(), "Medium", "Retained, flagged", "")
    # price outliers (IQR within category is expensive; use global 99.9 pct)
    p999 = it.price.quantile(0.999)
    c.add(f"price_outlier(>p99.9={p999:.0f})", "items", len(it), (it.price > p999).sum(), "Low", "Retained; reported, not removed", "Extreme values influence mean revenue metrics")
    fr = it.freight_value; fq = fr.quantile(.75) + 3 * (fr.quantile(.75) - fr.quantile(.25))
    c.add(f"freight_outlier(>Q3+3IQR={fq:.0f})", "items", len(it), (fr > fq).sum(), "Low", "Retained; reported")
    w = pr.product_weight_g
    c.add("product_weight_zero", "products", w.notna().sum(), (w == 0).sum(), "Medium", "Weight treated as missing in models")
    # ---- referential integrity
    ri = [("orders.customer_id->customers", o.customer_id, cu.customer_id, "orders"),
          ("items.order_id->orders", it.order_id, o.order_id, "items"),
          ("items.product_id->products", it.product_id, pr.product_id, "items"),
          ("items.seller_id->sellers", it.seller_id, se.seller_id, "items"),
          ("payments.order_id->orders", pa.order_id, o.order_id, "payments"),
          ("reviews.order_id->orders", rv.order_id, o.order_id, "reviews"),
          ("products.category->translation", pr.product_category_name.dropna(), tr.product_category_name, "products")]
    for name, child, parent, t in ri:
        c.add(f"referential_integrity:{name}", t, len(child), (~child.isin(set(parent))).sum(), "High",
              "Unmatched categories mapped to original Portuguese name" if "translation" in name else "Rows retained; FK left NULL where applicable")
    # orphan parents
    c.add("orders_without_items", "orders", len(o), (~o.order_id.isin(set(it.order_id))).sum(), "Medium",
          "Retained; revenue metrics exclude them naturally", "Mostly unavailable/cancelled orders")
    c.add("orders_without_payments", "orders", len(o), (~o.order_id.isin(set(pa.order_id))).sum(), "Medium", "Retained")
    c.add("orders_without_reviews", "orders", len(o), (~o.order_id.isin(set(rv.order_id))).sum(), "Info", "Retained; review_score NULL")
    # ---- business relationships
    itv = it.groupby("order_id").agg(p=("price", "sum"), f=("freight_value", "sum"))
    pav = pa.groupby("order_id").payment_value.sum()
    j = itv.join(pav.rename("pay"), how="inner")
    diff = (j.p + j.f - j.pay).abs()
    c.add("payment_total != items_price+freight (>1 BRL)", "orders", len(j), (diff > 1).sum(), "Medium",
          "Revenue defined from items (price); payments analysed separately; no forced reconciliation",
          "Differences stem from vouchers/instalment interest; payment-level and item-level revenue differ")
    # customers' state per unique id
    cs = cu.groupby("customer_unique_id").customer_state.nunique()
    c.add("customer_unique_id with >1 state", "customers", len(cs), (cs > 1).sum(), "Low", "Customer geography taken from latest order")
    # ---- geography
    c.add("geo_lat_outside_brazil", "geolocation", len(ge), (~ge.geolocation_lat.between(*BR_LAT)).sum(), "Medium", "Excluded from zip centroid aggregation")
    c.add("geo_lng_outside_brazil", "geolocation", len(ge), (~ge.geolocation_lng.between(*BR_LNG)).sum(), "Medium", "Excluded from zip centroid aggregation")
    ge_ok = ge[ge.geolocation_lat.between(*BR_LAT) & ge.geolocation_lng.between(*BR_LNG)]
    ncity = norm_text(ge_ok.geolocation_city).groupby(ge_ok.geolocation_zip_code_prefix).nunique()
    c.add("geo_zip_with_inconsistent_city_spelling", "geolocation", len(ncity), (ncity > 1).sum(), "Medium",
          "City normalised (accents/case removed) then modal value used", "Residual misspellings may remain")
    nst = ge_ok.groupby("geolocation_zip_code_prefix").geolocation_state.nunique()
    c.add("geo_zip_with_multiple_states", "geolocation", len(nst), (nst > 1).sum(), "Medium", "Modal state used")
    zips = set(ge_ok.geolocation_zip_code_prefix)
    c.add("customer_zip_not_in_geolocation", "customers", len(cu), (~cu.customer_zip_code_prefix.isin(zips)).sum(), "Medium",
          "Customer retained without coordinates", "Maps exclude these customers")
    c.add("seller_zip_not_in_geolocation", "sellers", len(se), (~se.seller_zip_code_prefix.isin(zips)).sum(), "Medium", "Seller retained without coordinates")
    gm = ge_ok.groupby("geolocation_zip_code_prefix").geolocation_state.agg(lambda s: s.mode().iloc[0])
    m = cu.merge(gm.rename("geo_state"), left_on="customer_zip_code_prefix", right_index=True)
    c.add("customer_state != geolocation_state for zip", "customers", len(m), (m.customer_state != m.geo_state).sum(), "Low", "Customer file state treated as authoritative")
    df = c.frame()
    df.to_csv(TABLES / "data_quality_report.csv", index=False)
    return df
