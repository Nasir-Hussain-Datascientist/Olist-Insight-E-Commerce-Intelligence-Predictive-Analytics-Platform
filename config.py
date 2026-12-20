"""Central project configuration (paths, constants, defaults)."""
from pathlib import Path
import os

ROOT = Path(os.environ.get("OLIST_ROOT", Path(__file__).resolve().parents[1]))
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
WAREHOUSE_DIR = ROOT / "data" / "warehouse"
DB_PATH = WAREHOUSE_DIR / "olist_dw.sqlite"
SQL_DIR = ROOT / "sql"
MODELS = ROOT / "models"
REPORTS = ROOT / "reports"
FIGS = REPORTS / "figures"
TABLES = REPORTS / "tables"
DOCS = ROOT / "docs"
PBI = ROOT / "dashboards" / "powerbi"
LOGS = ROOT / "logs"

RAW_FILES = {
    "orders": "olist_orders_dataset.csv",
    "customers": "olist_customers_dataset.csv",
    "items": "olist_order_items_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}
SEED = 42
# Brazil bounding box (approx.) used for coordinate sanity checks
BR_LAT = (-33.75, 5.30)
BR_LNG = (-73.99, -34.79)
# Customer inactivity window used in RFM / repeat analysis (documented in docs)
INACTIVITY_DAYS = 180
# Delivery-model chronological split (by purchase date)
TRAIN_END = "2018-02-01"
VAL_END = "2018-05-01"

for d in (PROCESSED, WAREHOUSE_DIR, MODELS, FIGS, TABLES, DOCS, PBI, LOGS):
    d.mkdir(parents=True, exist_ok=True)
