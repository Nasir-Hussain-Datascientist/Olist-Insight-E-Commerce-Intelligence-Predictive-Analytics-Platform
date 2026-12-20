# Database Schema (star schema)

```mermaid
erDiagram
  DimDate ||--o{ FactOrders : purchase_date_key
  DimCustomers ||--o{ FactOrders : customer_unique_id
  DimGeography ||--o{ DimCustomers : zip_code_prefix
  DimGeography ||--o{ DimSellers : zip_code_prefix
  FactOrders ||--o{ FactOrderItems : order_id
  FactOrders ||--o{ FactPayments : order_id
  FactOrders ||--o{ FactReviews : order_id
  DimProducts ||--o{ FactOrderItems : product_id
  DimSellers ||--o{ FactOrderItems : seller_id
```

## Grain of every table
| Table | Grain | Why |
|---|---|---|
| DimDate | calendar day | |
| DimGeography | zip-code prefix | raw geolocation has many points per prefix |
| DimCustomers | `customer_unique_id` | person, not order |
| DimProducts / DimSellers | product / seller | |
| FactOrders | **order** | order-level measures; items/payments/reviews pre-aggregated -> no fan-out |
| FactOrderItems | order x item line | revenue by category/seller must use this grain |
| FactPayments | order x payment record | multiple payments per order |
| FactReviews | review_id x order_id | `review_id` alone is not unique in source |

## Row counts (live)
| table | rows |
|---|---|
| DimCustomers | 96096 |
| DimDate | 1314 |
| DimGeography | 19010 |
| DimProducts | 32951 |
| DimSellers | 3095 |
| FactOrderItems | 112650 |
| FactOrders | 99441 |
| FactPayments | 103886 |
| FactReviews | 99224 |

## Constraints & indexes
Primary keys on all tables; composite PKs on item/payment/review facts; foreign keys from all facts to dimensions and between facts; CHECKs on status/payment type domains, non-negative money, review range, 0/1 flags; 12 secondary indexes on join/filter columns (customer, date, status, state, product, seller, category). FK integrity is verified at load and by tests.

## Portability to PostgreSQL
`INTEGER`->`INTEGER/BIGINT`, `REAL`->`NUMERIC(12,2)` for money, ISO text timestamps -> `TIMESTAMP`, date keys remain `INTEGER`. Replace `strftime/julianday` in queries with `to_char/EXTRACT(EPOCH ...)`; median windows can use `PERCENTILE_CONT`. Not executed here (no PostgreSQL available).

## Full DDL
```sql
-- Olist analytical warehouse: star schema (SQLite dialect; PostgreSQL-compatible types noted in docs)
-- GRAINS
--   DimDate        : one row per calendar day
--   DimGeography   : one row per 5-digit zip-code prefix
--   DimCustomers   : one row per customer_unique_id (a person); customer_id is per-order in the source
--   DimProducts    : one row per product_id
--   DimSellers     : one row per seller_id
--   FactOrders     : one row per order_id              (order-level measures; items/payments/reviews pre-aggregated -> no fan-out)
--   FactOrderItems : one row per (order_id, order_item_id)
--   FactPayments   : one row per (order_id, payment_sequential)
--   FactReviews    : one row per (review_id, order_id)  (review_id is re-used across orders in the source)
PRAGMA foreign_keys = ON;

CREATE TABLE DimDate (
  date_key INTEGER PRIMARY KEY, full_date TEXT NOT NULL UNIQUE, year INTEGER NOT NULL, quarter INTEGER NOT NULL,
  month INTEGER NOT NULL, month_name TEXT NOT NULL, year_month TEXT NOT NULL, year_quarter TEXT NOT NULL,
  week_start TEXT NOT NULL, iso_week INTEGER NOT NULL, day_of_week INTEGER NOT NULL, day_name TEXT NOT NULL,
  is_weekend INTEGER NOT NULL CHECK (is_weekend IN (0,1)));

CREATE TABLE DimGeography (
  zip_code_prefix INTEGER PRIMARY KEY, latitude REAL NOT NULL, longitude REAL NOT NULL,
  city TEXT, state TEXT NOT NULL, n_source_points INTEGER NOT NULL);

CREATE TABLE DimCustomers (
  customer_unique_id TEXT PRIMARY KEY, zip_code_prefix INTEGER REFERENCES DimGeography(zip_code_prefix),
  city TEXT, state TEXT NOT NULL, first_purchase_ts TEXT, last_purchase_ts TEXT, n_orders_all_status INTEGER NOT NULL);

CREATE TABLE DimProducts (
  product_id TEXT PRIMARY KEY, category_pt TEXT, category_en TEXT NOT NULL, name_length REAL, description_length REAL,
  photos_qty REAL, weight_g REAL, length_cm REAL, height_cm REAL, width_cm REAL, volume_cm3 REAL);

CREATE TABLE DimSellers (
  seller_id TEXT PRIMARY KEY, zip_code_prefix INTEGER REFERENCES DimGeography(zip_code_prefix), city TEXT, state TEXT NOT NULL);

CREATE TABLE FactOrders (
  order_id TEXT PRIMARY KEY,
  customer_id TEXT NOT NULL,
  customer_unique_id TEXT NOT NULL REFERENCES DimCustomers(customer_unique_id),
  customer_zip_code_prefix INTEGER REFERENCES DimGeography(zip_code_prefix),
  customer_state TEXT NOT NULL,
  purchase_date_key INTEGER NOT NULL REFERENCES DimDate(date_key),
  estimated_delivery_date_key INTEGER REFERENCES DimDate(date_key),
  delivered_date_key INTEGER REFERENCES DimDate(date_key),
  order_status TEXT NOT NULL CHECK (order_status IN ('delivered','shipped','canceled','unavailable','invoiced','processing','created','approved')),
  purchase_ts TEXT NOT NULL, approved_ts TEXT, carrier_ts TEXT, delivered_ts TEXT, estimated_delivery_ts TEXT,
  item_count INTEGER NOT NULL DEFAULT 0, seller_count INTEGER NOT NULL DEFAULT 0, product_count INTEGER NOT NULL DEFAULT 0,
  items_revenue REAL NOT NULL DEFAULT 0 CHECK (items_revenue >= 0),
  freight_total REAL NOT NULL DEFAULT 0 CHECK (freight_total >= 0),
  order_total REAL NOT NULL DEFAULT 0,               -- items_revenue + freight_total
  payment_total REAL, payment_count INTEGER, primary_payment_type TEXT, max_installments INTEGER,
  review_score INTEGER CHECK (review_score BETWEEN 1 AND 5),   -- latest review for the order
  review_count INTEGER NOT NULL DEFAULT 0,
  is_timestamp_anomaly INTEGER NOT NULL DEFAULT 0,
  is_delivered INTEGER NOT NULL, has_valid_delivery INTEGER NOT NULL,   -- delivered AND timestamps coherent
  delivery_days REAL, estimated_days REAL, delay_days REAL, approval_hours REAL, carrier_handover_days REAL,
  is_late INTEGER CHECK (is_late IN (0,1)));          -- NULL unless has_valid_delivery

CREATE TABLE FactOrderItems (
  order_id TEXT NOT NULL REFERENCES FactOrders(order_id), order_item_id INTEGER NOT NULL,
  product_id TEXT NOT NULL REFERENCES DimProducts(product_id), seller_id TEXT NOT NULL REFERENCES DimSellers(seller_id),
  purchase_date_key INTEGER NOT NULL REFERENCES DimDate(date_key), shipping_limit_ts TEXT,
  price REAL NOT NULL CHECK (price >= 0), freight_value REAL NOT NULL CHECK (freight_value >= 0),
  PRIMARY KEY (order_id, order_item_id));

CREATE TABLE FactPayments (
  order_id TEXT NOT NULL REFERENCES FactOrders(order_id), payment_sequential INTEGER NOT NULL,
  payment_type TEXT NOT NULL CHECK (payment_type IN ('credit_card','boleto','voucher','debit_card','not_defined')),
  payment_installments INTEGER NOT NULL, payment_value REAL NOT NULL CHECK (payment_value >= 0),
  purchase_date_key INTEGER NOT NULL REFERENCES DimDate(date_key),
  PRIMARY KEY (order_id, payment_sequential));

CREATE TABLE FactReviews (
  review_id TEXT NOT NULL, order_id TEXT NOT NULL REFERENCES FactOrders(order_id),
  review_score INTEGER NOT NULL CHECK (review_score BETWEEN 1 AND 5), comment_title TEXT, comment_message TEXT,
  has_comment INTEGER NOT NULL, comment_length INTEGER NOT NULL,
  creation_date_key INTEGER REFERENCES DimDate(date_key), creation_ts TEXT, answer_ts TEXT,
  is_latest_for_order INTEGER NOT NULL CHECK (is_latest_for_order IN (0,1)),
  PRIMARY KEY (review_id, order_id));

CREATE INDEX ix_fo_customer ON FactOrders(customer_unique_id);
CREATE INDEX ix_fo_pdate ON FactOrders(purchase_date_key);
CREATE INDEX ix_fo_status ON FactOrders(order_status);
CREATE INDEX ix_fo_state ON FactOrders(customer_state);
CREATE INDEX ix_foi_product ON FactOrderItems(product_id);
CREATE INDEX ix_foi_seller ON FactOrderItems(seller_id);
CREATE INDEX ix_foi_pdate ON FactOrderItems(purchase_date_key);
CREATE INDEX ix_fp_type ON FactPayments(payment_type);
CREATE INDEX ix_fr_order ON FactReviews(order_id);
CREATE INDEX ix_dc_state ON DimCustomers(state);
CREATE INDEX ix_dp_cat ON DimProducts(category_en);
CREATE INDEX ix_ds_state ON DimSellers(state);

```
