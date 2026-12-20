"""Model-evaluation checks (leakage, chronology, sanity), forecasting checks, integration and reproducibility."""
import unittest, json, hashlib, sqlite3, tempfile, shutil
from pathlib import Path
import numpy as np, pandas as pd, joblib
from src.config import ROOT, TABLES, MODELS, FIGS, PROCESSED, PBI, DOCS, DB_PATH
from src.features import LEAKY

J = lambda p: json.load(open(p))

class TestModelIntegrity(unittest.TestCase):
    def test_splits_chronological_and_disjoint(self):
        for pt in ["purchase", "handover"]:
            s = J(TABLES / f"delivery_split_summary_{pt}.json")
            self.assertLessEqual(s["train"][1], s["validation"][0]); self.assertLessEqual(s["validation"][1], s["test"][0])
            self.assertTrue(s["train"][0] < s["train"][1])
    def test_purchase_model_has_no_post_purchase_features(self):
        f = joblib.load(MODELS / "delivery_delay_model_purchase.joblib")["features"]
        outcome_cols = LEAKY | {"delay_days", "delivery_days", "approval_hours", "handover_days", "carrier_handover_days", "remaining_promised_days", "remaining_vs_route_days", "handover_after_ship_limit_days", "late_gt7d", "days_early"}
        # exact-name check for outcomes; substring check only for tokens that must never appear in ANY purchase-time feature
        # (as-of aggregates such as recent14d_delivery_days / route_hist_days are allowed: their as-of property is unit-tested in test_unit.py)
        bad = [c for c in f if c in outcome_cols or any(t in c for t in ["review", "carrier", "approval", "handover"])]
        self.assertEqual(bad, [], bad)
    def test_handover_model_excludes_outcome_and_review(self):
        f = joblib.load(MODELS / "delivery_delay_model_handover.joblib")["features"]
        self.assertTrue({"remaining_promised_days", "handover_days"} <= set(f))
        self.assertEqual([c for c in f if c in {"delivery_days", "delay_days", "is_late", "review_score", "delivered_ts"}], [])
    def test_low_review_model_never_uses_review_fields(self):
        f = joblib.load(MODELS / "low_review_model.joblib")["features"]; self.assertEqual([c for c in f if "review" in c.lower()], [])
    def test_metric_tables_valid(self):
        for pt in ["purchase", "handover"]:
            m = pd.read_csv(TABLES / f"delivery_model_metrics_{pt}.csv"); self.assertTrue(m[["precision", "recall", "f1", "roc_auc", "pr_auc"]].apply(lambda s: s.between(0, 1)).all().all())
            self.assertTrue({"Logistic Regression", "Random Forest", "Gradient Boosting (HistGB)"} <= set(m.model))
            t = m[m.split == "test"]; self.assertTrue((t.tp + t.fn > 0).all()); self.assertTrue(((t.tp + t.fn) == (t.tp + t.fn).iloc[0]).all())
    def test_handover_model_beats_chance_out_of_time(self):
        m = pd.read_csv(TABLES / "delivery_model_metrics_handover.csv"); b = m[(m.split == "test") & (m.model == "Gradient Boosting (HistGB)") & (m.operating_point.str.startswith("val"))].iloc[0]
        self.assertGreater(b.roc_auc, 0.7); self.assertGreater(b.pr_auc, 3 * b.base_rate)
    def test_purchase_model_limitation_is_recorded_honestly(self):
        """Documented finding: purchase-time model has weak out-of-time skill. Test asserts the result is reported, and that it is NOT silently strong."""
        m = pd.read_csv(TABLES / "delivery_model_metrics_purchase.csv"); b = m[(m.split == "test") & (m.model == "Gradient Boosting (HistGB)") & (m.operating_point.str.startswith("val"))].iloc[0]
        self.assertLess(b.roc_auc, 0.7); self.assertTrue((TABLES / "delivery_model_metrics_v1_initial.csv").exists())
    def test_satisfaction_model_beats_delay_only_baseline(self):
        m = pd.read_csv(TABLES / "satisfaction_model_metrics.csv"); t = m[m.split == "test"].set_index("model").pr_auc
        self.assertGreater(t["Gradient Boosting (HistGB)"], t["Baseline: delay-only Logistic Regression"])
    def test_predictions_are_out_of_sample_only(self):
        for pt in ["purchase", "handover"]:
            p = pd.read_csv(PROCESSED / f"delivery_predictions_{pt}.csv", parse_dates=["purchase_ts"]); self.assertEqual(set(p.split), {"validation", "test"}); self.assertTrue(p.late_probability.between(0, 1).all())
            s = J(TABLES / f"delivery_split_summary_{pt}.json"); self.assertGreaterEqual(str(p.purchase_ts.min().date()), s["validation"][0])
    def test_nlp_validation_reported_vs_baseline(self):
        n = J(TABLES / "nlp_summary.json"); self.assertGreater(n["supervised"]["test_accuracy"], n["supervised"]["majority_class_test_accuracy"]); self.assertGreater(n["lexicon"]["spearman_score_vs_stars"], 0.3)
    def test_segments_partition_customers(self):
        s = pd.read_csv(PROCESSED / "customer_rfm_segments.csv"); self.assertTrue(s.customer_unique_id.is_unique); self.assertAlmostEqual(pd.read_csv(TABLES / "customer_segment_profiles.csv").customer_pct.sum(), 100, places=4)
        k = pd.read_csv(TABLES / "kmeans_k_selection.csv"); self.assertGreaterEqual(len(k), 5); self.assertIn("silhouette", k.columns)

class TestForecastValidation(unittest.TestCase):
    def test_metrics_and_intervals(self):
        m = pd.read_csv(TABLES / "forecast_metrics.csv"); self.assertTrue(np.isfinite(m[["MAE", "RMSE", "MAPE_pct", "bias"]]).all().all()); self.assertTrue({"Naive", "Seasonal naive (52w)", "ETS damped Holt"} <= set(m.method))
        self.assertTrue(((m.RMSE >= m.MAE - 1e-9)).all())
        f = pd.read_csv(TABLES / "forecast_forward_projection.csv"); self.assertTrue((f.lo95 <= f.lo80).all() and (f.hi80 <= f.hi95).all()); self.assertTrue((f.note.str.contains("NOT validated")).all())
    def test_backtest_uses_only_post_initial_weeks(self):
        b = pd.read_csv(PROCESSED / "forecast_backtest_h1.csv", parse_dates=["week"]); w = pd.read_csv(PROCESSED / "weekly_series.csv", parse_dates=["week"])
        self.assertGreaterEqual(b.week.min(), sorted(w.week.unique())[52])

class TestPipelineAndReproducibility(unittest.TestCase):
    EXPECTED = ["data/warehouse/olist_dw.sqlite", "reports/tables/raw_manifest.csv", "reports/tables/data_quality_report.csv", "reports/tables/sql_execution_log.csv", "docs/eda_report.md", "docs/data_dictionary.md",
                "models/delivery_delay_model_purchase.joblib", "models/delivery_delay_model_handover.joblib", "models/low_review_model.joblib", "reports/tables/forecast_metrics.csv", "reports/tables/nlp_summary.json",
                "dashboards/powerbi/measures.dax", "dashboards/powerbi/model_relationships.md", "dashboards/powerbi/BI_Reference_Values.csv", "requirements.txt", ".gitignore", ".env.example", "config/logging.yaml", "README.md"]
    def test_expected_files_exist_and_nonempty(self):
        miss = [p for p in self.EXPECTED if not (ROOT / p).exists() or (ROOT / p).stat().st_size == 0]; self.assertEqual(miss, [])
    def test_figures_and_bi_assets(self):
        self.assertGreaterEqual(len(list(FIGS.glob("*.png"))), 20); self.assertGreaterEqual(len(list((PBI / "power_query").glob("*.pq"))), 20); self.assertGreaterEqual(len(list((PBI / "data").glob("*.csv"))), 20)
        self.assertFalse(list(PBI.rglob("*.pbix")), "A .pbix must not exist: Power BI Desktop is unavailable and none was verified")
    def test_dax_measure_count_and_reference_values(self):
        d = (PBI / "measures.dax").read_text(); import re; self.assertGreaterEqual(len(re.findall(r"^[A-Za-z][^/=\n]* = ", d, flags=re.M)), 50)
        r = pd.read_csv(PBI / "BI_Reference_Values.csv").set_index("measure").expected_value; k = pd.read_csv(TABLES / "sql" / "q01_kpi_summary.csv").iloc[0]
        self.assertAlmostEqual(r["Total Revenue"], k.revenue, places=1); self.assertAlmostEqual(r["Avg Review Score"], k.avg_review_score, places=2)
    def test_bi_csv_totals_match_warehouse(self):
        fo = pd.read_csv(PBI / "data" / "FactOrders.csv"); k = pd.read_csv(TABLES / "sql" / "q01_kpi_summary.csv").iloc[0]
        self.assertAlmostEqual(fo[fo.is_revenue_order == 1].items_revenue.sum(), k.revenue, places=1)
    def test_warehouse_rebuild_is_deterministic(self):
        from src.ingest import load_raw; from src.etl import transform, load_warehouse
        with tempfile.TemporaryDirectory() as d:
            import src.etl as etl; old = etl.PROCESSED; etl.PROCESSED = Path(d)
            try: load_warehouse(transform(load_raw()), Path(d) / "t.sqlite")
            finally: etl.PROCESSED = old
            a, b = sqlite3.connect(DB_PATH), sqlite3.connect(Path(d) / "t.sqlite")
            for t in ["FactOrders", "FactOrderItems", "FactPayments", "FactReviews", "DimCustomers"]:
                ha = hashlib.md5(pd.read_sql_query(f"SELECT * FROM {t} ORDER BY 1,2", a).to_csv(index=False).encode()).hexdigest(); hb = hashlib.md5(pd.read_sql_query(f"SELECT * FROM {t} ORDER BY 1,2", b).to_csv(index=False).encode()).hexdigest()
                self.assertEqual(ha, hb, t)
    def test_segmentation_is_reproducible(self):
        from src import customer
        p = PROCESSED / "customer_rfm_segments.csv"; before = hashlib.md5(p.read_bytes()).hexdigest(); customer.run(); self.assertEqual(before, hashlib.md5(p.read_bytes()).hexdigest())
    def test_seeded_model_is_reproducible(self):
        from sklearn.ensemble import HistGradientBoostingClassifier   # SYNTHETIC fixture
        rng = np.random.RandomState(0); X = rng.randn(500, 5); y = (X[:, 0] + rng.randn(500) * .5 > 0).astype(int)
        a = HistGradientBoostingClassifier(random_state=42).fit(X, y).predict_proba(X); b = HistGradientBoostingClassifier(random_state=42).fit(X, y).predict_proba(X); self.assertTrue(np.allclose(a, b))
    def test_no_secrets_in_repo(self):
        import re; pat = re.compile(r"(api[_-]?key|secret|password|token)\s*[:=]\s*['\"][^'\"\s]{8,}", re.I)
        hits = [str(p) for p in ROOT.rglob("*") if p.suffix in {".py", ".md", ".yaml", ".yml", ".txt", ".example", ".json"} and "data" not in p.parts[len(ROOT.parts):][:1] and pat.search(p.read_text(errors="ignore"))]
        self.assertEqual(hits, [])

if __name__ == "__main__": unittest.main()
