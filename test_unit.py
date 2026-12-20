"""Unit tests. NOTE: all inputs in this file are SYNTHETIC TEST FIXTURES, not real analytical results."""
import unittest, numpy as np, pandas as pd
from src.features import past_rate, recent_window_mean, haversine
from src.nlp import clean, lexicon_score, tokens
from src.ml_delivery import chrono_split, metrics, best_f1_threshold
from src import forecast as F
from src.sql_runner import parse_sql_file
from src.etl import build_dim_date
from src.quality import Checker, norm_text
from src.config import SQL_DIR

T = lambda s: pd.Timestamp(s)

class TestLeakageSafeHistory(unittest.TestCase):
    def setUp(self):  # synthetic seller history
        self.p = pd.Series([T("2018-01-01"), T("2018-01-05"), T("2018-01-10")])
        self.d = pd.Series([T("2018-01-03"), T("2018-01-08"), T("2018-01-12")])
        self.late = pd.Series([1.0, 0.0, 1.0]); self.keys = ["A", "A", "A"]
    def test_uses_only_deliveries_before_purchase(self):
        r, n = past_rate(self.keys, self.p, self.d, self.late, prior=0.1, strength=20)
        self.assertEqual(list(n), [0, 1, 2])
        self.assertAlmostEqual(r[0], 0.1); self.assertAlmostEqual(r[1], (1 + 20 * .1) / 21); self.assertAlmostEqual(r[2], (1 + 20 * .1) / 22)
    def test_future_label_change_does_not_alter_earlier_feature(self):
        r1, _ = past_rate(self.keys, self.p, self.d, self.late, 0.1)
        late2 = self.late.copy(); late2.iloc[2] = 0.0          # outcome of the LAST order flips
        r2, _ = past_rate(self.keys, self.p, self.d, late2, 0.1)
        self.assertTrue(np.allclose(r1[:2], r2[:2]))           # earlier orders unaffected -> no leakage
    def test_delivery_exactly_at_purchase_is_excluded(self):
        r, n = past_rate(["A", "A"], pd.Series([T("2018-01-01"), T("2018-01-03")]), pd.Series([T("2018-01-03"), T("2018-01-04")]), pd.Series([1.0, 1.0]), 0.1)
        self.assertEqual(list(n), [0, 0])
    def test_groups_are_independent(self):
        r, n = past_rate(["A", "B", "B"], pd.Series([T("2018-01-05")] * 3), pd.Series([T("2018-01-01")] * 3), pd.Series([1.0, 0.0, 0.0]), 0.5, strength=1)
        self.assertEqual(list(n), [1, 2, 2]); self.assertAlmostEqual(r[0], 0.75); self.assertAlmostEqual(r[1], (0 + .5) / 3)
    def test_recent_window_mean(self):
        p = pd.Series([T("2018-02-01")]); d = pd.Series([T("2018-01-25")] * 40 + [T("2017-12-01")] * 40); v = pd.Series([1.0] * 40 + [0.0] * 40)
        out = recent_window_mean(p, d, v, 14, prior=0.5); self.assertAlmostEqual(float(out[0]), 1.0)
        out2 = recent_window_mean(p, d.iloc[:10], v.iloc[:10], 14, prior=0.5); self.assertAlmostEqual(float(out2[0]), 0.5)   # <30 obs -> prior
    def test_haversine_sao_paulo_rio(self):
        km = haversine(np.array([-23.55]), np.array([-46.63]), np.array([-22.91]), np.array([-43.17])); self.assertTrue(340 < km[0] < 380)

class TestNLP(unittest.TestCase):
    def test_clean_accents_urls_repeats(self):
        self.assertEqual(clean("Não RECEBI!!! http://x.com muitooooo"), "nao recebi muitoo")
    def test_lexicon_negation(self):
        self.assertGreater(lexicon_score(clean("gostei muito, recomendo")), 0)
        self.assertLess(lexicon_score(clean("não gostei")), 0)
        self.assertLess(lexicon_score(clean("nao recebi o produto ate hoje")), 0)
        self.assertEqual(lexicon_score(clean("chegou numa terça")), 0)
    def test_stopwords_removed(self):
        self.assertEqual(tokens("o produto chegou rapido"), ["chegou", "rapido"])

class TestSplitsAndMetrics(unittest.TestCase):
    def test_chrono_split_is_ordered_and_disjoint(self):
        d = pd.DataFrame({"purchase_ts": pd.date_range("2018-01-01", periods=1000, freq="h")}).sample(frac=1, random_state=1)
        a, b, c = chrono_split(d)
        self.assertEqual(len(a) + len(b) + len(c), 1000); self.assertTrue(set(a).isdisjoint(b) and set(b).isdisjoint(c))
        self.assertLess(d.loc[a, "purchase_ts"].max(), d.loc[b, "purchase_ts"].min()); self.assertLess(d.loc[b, "purchase_ts"].max(), d.loc[c, "purchase_ts"].min())
        self.assertAlmostEqual(len(a) / 1000, .7, delta=.01)
    def test_metrics_known_confusion(self):
        y = pd.Series([1, 1, 0, 0, 0, 0]); p = np.array([.9, .4, .8, .1, .1, .1]); m = metrics(y, p, .5)
        self.assertEqual((m["tp"], m["fp"], m["fn"], m["tn"]), (1, 1, 1, 3)); self.assertAlmostEqual(m["precision"], .5); self.assertAlmostEqual(m["recall"], .5)
    def test_best_threshold_in_range(self):
        y = pd.Series([0] * 50 + [1] * 50); p = np.r_[np.linspace(0, .6, 50), np.linspace(.4, 1, 50)]; t = best_f1_threshold(y, p); self.assertTrue(0 < t < 1)

class TestForecastMethods(unittest.TestCase):
    y = np.arange(1, 120, dtype=float) * 10 + 500
    def test_shapes_and_finite(self):
        for n, f in F.METHODS.items():
            out = f(self.y, 4); self.assertEqual(len(out), 4, n); self.assertTrue(np.isfinite(out).all(), n)
    def test_naive_snaive_drift(self):
        self.assertTrue((F.f_naive(self.y, 3) == self.y[-1]).all()); self.assertEqual(F.f_snaive(self.y, 2)[0], self.y[-52]); self.assertAlmostEqual(F.f_drift(self.y, 1)[0], self.y[-1] + 10)
    def test_ets_tracks_linear_trend(self):
        self.assertAlmostEqual(F.f_ets(self.y, 1)[0], self.y[-1] + 10, delta=15)
    def test_rolling_origin_never_uses_future(self):
        y1 = self.y.copy(); y2 = self.y.copy(); y2[80:] += 1e6        # corrupt the future of origin t=60
        r1 = F.rolling(y1[:90], {"ETS": F.f_ets}, 4); r2 = F.rolling(y2[:90], {"ETS": F.f_ets}, 4)
        a = r1[r1.origin == 60].forecast.values; b = r2[r2.origin == 60].forecast.values; self.assertTrue(np.allclose(a, b))
    def test_score_metrics(self):
        s = F.score(pd.DataFrame({"actual": [100., 200.], "forecast": [110., 180.]})); self.assertAlmostEqual(s.MAE, 15); self.assertAlmostEqual(s.bias, -5); self.assertAlmostEqual(s.MAPE_pct, 100 * (.1 + .1) / 2)

class TestEtlHelpers(unittest.TestCase):
    def test_dim_date(self):
        d = build_dim_date([T("2018-01-01"), T("2018-01-31")]); self.assertEqual(len(d), 31); self.assertEqual(d.date_key.iloc[0], 20180101)
        self.assertEqual(d.week_start.iloc[0], "2018-01-01"); self.assertEqual(d[d.full_date == "2018-01-06"].is_weekend.iloc[0], 1)
    def test_norm_text(self): self.assertEqual(norm_text(pd.Series(["São Paulo "])).iloc[0], "sao paulo")
    def test_checker_arithmetic(self):
        c = Checker(); c.add("x", "t", 200, 5, "High", "fix"); r = c.frame().iloc[0]; self.assertEqual(r.failure_pct, 2.5); self.assertEqual(r.severity, "High")
        c.add("y", "t", 10, 0, "High", "fix"); self.assertEqual(c.frame().iloc[1].severity, "None")
    def test_sql_parser(self):
        q = parse_sql_file(SQL_DIR / "01_revenue_and_orders.sql"); self.assertGreaterEqual(len(q), 10); self.assertTrue(all(x["sql"].strip().endswith(";") for x in q))

if __name__ == "__main__": unittest.main()
