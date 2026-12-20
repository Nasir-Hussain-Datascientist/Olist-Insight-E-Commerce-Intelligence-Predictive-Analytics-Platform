"""Data validation, warehouse integrity and SQL validation against the REAL warehouse and raw files."""
import unittest, sqlite3, json
import pandas as pd
from src.config import DB_PATH, RAW, RAW_FILES, TABLES, DOCS
from src.sql_runner import all_queries, run_all, run_validations

class TestWarehouse(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.con = sqlite3.connect(DB_PATH); cls.raw = {k: pd.read_csv(RAW / v) for k, v in RAW_FILES.items() if k in ("orders", "items", "payments", "reviews", "customers", "products", "sellers")}
    def q(self, s): return self.con.execute(s).fetchone()[0]
    def test_row_counts_match_raw(self):
        self.assertEqual(self.q("SELECT COUNT(*) FROM FactOrders"), len(self.raw["orders"]))
        self.assertEqual(self.q("SELECT COUNT(*) FROM FactOrderItems"), len(self.raw["items"]))
        self.assertEqual(self.q("SELECT COUNT(*) FROM FactPayments"), len(self.raw["payments"]))
        self.assertEqual(self.q("SELECT COUNT(*) FROM FactReviews"), len(self.raw["reviews"].drop_duplicates(["review_id", "order_id"])))
        self.assertEqual(self.q("SELECT COUNT(*) FROM DimProducts"), len(self.raw["products"])); self.assertEqual(self.q("SELECT COUNT(*) FROM DimSellers"), len(self.raw["sellers"]))
        self.assertEqual(self.q("SELECT COUNT(*) FROM DimCustomers"), self.raw["customers"].customer_unique_id.nunique())
    def test_money_reconciles_to_raw_files(self):
        self.assertAlmostEqual(self.q("SELECT SUM(price) FROM FactOrderItems"), self.raw["items"].price.sum(), places=2)
        self.assertAlmostEqual(self.q("SELECT SUM(freight_value) FROM FactOrderItems"), self.raw["items"].freight_value.sum(), places=2)
        self.assertAlmostEqual(self.q("SELECT SUM(payment_value) FROM FactPayments"), self.raw["payments"].payment_value.sum(), places=2)
        self.assertAlmostEqual(self.q("SELECT SUM(items_revenue) FROM FactOrders"), self.raw["items"].price.sum(), places=2)    # no fan-out
    def test_independent_revenue_kpi(self):
        o, i = self.raw["orders"], self.raw["items"]; ok = o[~o.order_status.isin(["canceled", "unavailable"])].order_id
        expected = i[i.order_id.isin(ok)].price.sum()
        self.assertAlmostEqual(self.q("SELECT SUM(items_revenue) FROM FactOrders WHERE order_status NOT IN ('canceled','unavailable') AND item_count>0"), expected, places=2)
    def test_primary_keys_unique(self):
        for t, k in [("FactOrders", "order_id"), ("DimCustomers", "customer_unique_id"), ("DimProducts", "product_id"), ("DimSellers", "seller_id"), ("DimDate", "date_key"), ("DimGeography", "zip_code_prefix")]:
            self.assertEqual(self.q(f"SELECT COUNT(*)-COUNT(DISTINCT {k}) FROM {t}"), 0, t)
        self.assertEqual(self.q("SELECT COUNT(*)-(SELECT COUNT(*) FROM (SELECT DISTINCT order_id, order_item_id FROM FactOrderItems)) FROM FactOrderItems"), 0)
    def test_foreign_keys_clean(self):
        self.con.execute("PRAGMA foreign_keys=ON"); self.assertEqual(self.con.execute("PRAGMA foreign_key_check").fetchall(), [])
    def test_indexes_and_constraints_exist(self):
        idx = {r[0] for r in self.con.execute("SELECT name FROM sqlite_master WHERE type='index'")}; self.assertTrue({"ix_fo_customer", "ix_foi_product", "ix_foi_seller", "ix_fo_pdate"} <= idx)
        with self.assertRaises(sqlite3.IntegrityError): self.con.execute("INSERT INTO FactPayments VALUES ('x',1,'bitcoin',1,1.0,20180101)")
    def test_no_invalid_money_or_time(self):
        self.assertEqual(self.q("SELECT COUNT(*) FROM FactOrderItems WHERE price<0 OR freight_value<0"), 0)
        self.assertEqual(self.q("SELECT COUNT(*) FROM FactOrders WHERE delivery_days<0"), 0)
        self.assertEqual(self.q("SELECT COUNT(*) FROM FactOrders WHERE has_valid_delivery=1 AND delivered_ts<purchase_ts"), 0)
    def test_late_flag_consistent_with_dates(self):
        self.assertEqual(self.q("SELECT COUNT(*) FROM FactOrders WHERE has_valid_delivery=1 AND is_late <> (date(delivered_ts) > date(estimated_delivery_ts))"), 0)
    def test_one_latest_review_per_order(self):
        self.assertEqual(self.q("SELECT COUNT(*) FROM (SELECT order_id FROM FactReviews WHERE is_latest_for_order=1 GROUP BY order_id HAVING COUNT(*)>1)"), 0)
        self.assertEqual(self.q("SELECT COUNT(*) FROM FactOrders o WHERE review_score IS NOT (SELECT review_score FROM FactReviews r WHERE r.order_id=o.order_id AND r.is_latest_for_order=1)"), 0)
    def test_dq_report_complete(self):
        d = pd.read_csv(TABLES / "data_quality_report.csv"); self.assertGreaterEqual(len(d), 60)
        self.assertTrue({"check", "records_examined", "failures", "failure_pct", "severity", "resolution", "remaining_limitations"} <= set(d.columns))
        self.assertTrue((d.records_examined > 0).all()); self.assertTrue(((d.failure_pct >= 0) & (d.failure_pct <= 100)).all())
    def test_raw_files_untouched_manifest(self):
        m = pd.read_csv(TABLES / "raw_manifest.csv"); import hashlib
        for r in m.itertuples():
            h = hashlib.sha256(); h.update((RAW / r.file).read_bytes()); self.assertEqual(h.hexdigest(), r.sha256, r.file)
    def test_data_dictionary_covers_everything(self):
        dd = pd.read_csv(TABLES / "data_dictionary.csv"); self.assertEqual(dd.description.isna().sum(), 0); self.assertGreater(len(dd), 200)

class TestSQLSuite(unittest.TestCase):
    def test_at_least_40_queries_in_5_files(self):
        qs = all_queries(); self.assertGreaterEqual(len(qs), 40); self.assertGreaterEqual(len({q["file"] for q in qs}), 5)
        self.assertEqual(len({q["name"] for q in qs}), len(qs)); self.assertTrue(all(q["purpose"] for q in qs))
    def test_all_queries_execute_and_return_rows(self):
        r = run_all(save=False); self.assertEqual(r[r.status != "OK"].shape[0], 0, r[r.status != "OK"][["query", "error"]].to_string()); self.assertTrue((r.rows_returned > 0).all())
    def test_sql_uses_required_constructs(self):
        txt = " ".join(q["sql"].upper() for q in all_queries())
        for kw in ["WITH ", "OVER (", "RANK()", "NTILE(", "LAG(", "ROWS UNBOUNDED PRECEDING", "HAVING", "PARTITION BY"]: self.assertIn(kw, txt)
    def test_reconciliation_validations_pass(self):
        r = run_validations(); self.assertTrue((r.status == "PASS").all(), r.to_string())
    def test_sql_monthly_revenue_sums_to_kpi(self):
        m = pd.read_csv(TABLES / "sql" / "q02_monthly_revenue_orders_aov.csv"); k = pd.read_csv(TABLES / "sql" / "q01_kpi_summary.csv").iloc[0]
        self.assertAlmostEqual(m.revenue.sum(), k.revenue, delta=1.0); self.assertEqual(int(m.orders.sum()), int(k.valid_orders))
    def test_cohort_month0_is_100pct(self):
        c = pd.read_csv(TABLES / "sql" / "q31_cohort_retention.csv"); self.assertTrue((c[c.months_since_first == 0].retention_pct == 100).all())

if __name__ == "__main__": unittest.main()
