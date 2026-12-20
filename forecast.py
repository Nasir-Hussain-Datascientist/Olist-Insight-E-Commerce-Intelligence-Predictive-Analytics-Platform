"""MODEL C - Weekly orders & revenue forecasting with rolling-origin (expanding window) validation."""
import logging, json, sqlite3, warnings
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.optimize import minimize
from sklearn.linear_model import Ridge
from sklearn.ensemble import GradientBoostingRegressor
from .config import DB_PATH, TABLES, FIGS, PROCESSED, SEED

log = logging.getLogger(__name__)
warnings.filterwarnings("ignore")
FIRST_WEEK, LAST_WEEK = "2017-01-02", "2018-08-13"      # complete, continuously trading Monday-start weeks
INIT = 52                                                  # first forecast origin: 52 weeks of history (needed for seasonal naive)
HMAX = 8

def weekly_series():
    con = sqlite3.connect(DB_PATH)
    d = pd.read_sql_query("""SELECT d.week_start AS week, COUNT(*) AS orders, SUM(o.items_revenue) AS revenue FROM FactOrders o JOIN DimDate d ON d.date_key=o.purchase_date_key
                             WHERE o.order_status NOT IN ('canceled','unavailable') AND o.item_count>0 GROUP BY d.week_start ORDER BY 1""", con, parse_dates=["week"])
    d = d[(d.week >= FIRST_WEEK) & (d.week <= LAST_WEEK)].reset_index(drop=True)
    assert (d.week.diff().dropna() == pd.Timedelta(days=7)).all(), "gaps in weekly series"
    return d

# ---------- forecasters: f(history ndarray, h) -> ndarray of length h
def f_naive(y, h): return np.repeat(y[-1], h)
def f_snaive(y, h): return np.array([y[len(y) - 52 + (i % 52)] for i in range(h)])
def f_ma4(y, h): return np.repeat(y[-4:].mean(), h)
def f_drift(y, h, w=26):
    z = y[-w:]; s = (z[-1] - z[0]) / (len(z) - 1); return z[-1] + s * np.arange(1, h + 1)
def _holt(y, a, b, phi):
    l, t, sse = y[0], y[1] - y[0], 0.0
    for v in y[1:]:
        f = l + phi * t; e = v - f; sse += e * e; ln = f + a * e; t = phi * t + a * b * e; l = ln   # damped-trend error-correction form
    return l, t, sse
def f_ets(y, h):
    sc = y.mean(); z = y / sc; best = None
    for x0 in [(.3, .1, .9), (.6, .3, .95), (.1, .05, .85)]:
        r = minimize(lambda p: _holt(z, *p)[2], x0, bounds=[(.01, .99), (.001, .99), (.8, .98)], method="L-BFGS-B")
        if best is None or r.fun < best.fun: best = r
    l, t, _ = _holt(z, *best.x); phi = best.x[2]
    return sc * (l + np.cumsum(phi ** np.arange(1, h + 1)) * t)
def f_ses(y, h):
    sc = y.mean(); z = y / sc
    def sse(p):
        l, s = z[0], 0.0
        for v in z[1:]: e = v - l; s += e * e; l += p[0] * e
        return s
    r = minimize(sse, [.3], bounds=[(.01, .99)], method="L-BFGS-B"); l = z[0]
    for v in z[1:]: l += r.x[0] * (v - l)
    return np.repeat(sc * l, h)
def _lagmat(y, L=4):
    X = np.array([[y[i - j] for j in range(1, L + 1)] + [np.mean(y[i - L:i])] for i in range(L, len(y))]); return X, y[L:]
def _ml(model_fn):
    def f(y, h):
        sc = y.mean(); z = y / sc; X, t = _lagmat(z); m = model_fn().fit(X, t); hist = list(z); out = []
        for _ in range(h):
            x = np.array([[hist[-j] for j in range(1, 5)] + [np.mean(hist[-4:])]]); p = float(m.predict(x)[0]); out.append(p); hist.append(p)
        return sc * np.array(out)
    return f
f_ridge = _ml(lambda: Ridge(alpha=1.0))
f_gbr = _ml(lambda: GradientBoostingRegressor(n_estimators=150, max_depth=2, learning_rate=0.05, subsample=0.8, random_state=SEED))
METHODS = {"Naive": f_naive, "Seasonal naive (52w)": f_snaive, "Moving average (4w)": f_ma4, "Drift (26w)": f_drift, "SES": f_ses, "ETS damped Holt": f_ets, "Ridge AR(4) [ML]": f_ridge, "Gradient boosting AR(4) [ML]": f_gbr}

def rolling(y, methods, hmax=HMAX):
    """Expanding-window rolling origin: for origin t (train y[:t]) forecast y[t:t+hmax]. Returns long frame."""
    rows = []
    for t in range(INIT, len(y)):
        H = min(hmax, len(y) - t)
        for n, f in methods.items():
            fc = f(y[:t], H)
            for h in range(1, H + 1): rows.append((n, t, h, t + h - 1, y[t + h - 1], fc[h - 1]))
    return pd.DataFrame(rows, columns=["method", "origin", "h", "target_idx", "actual", "forecast"])

def score(df):
    e = df.forecast - df.actual
    return pd.Series(dict(n=len(df), MAE=e.abs().mean(), RMSE=np.sqrt((e ** 2).mean()), MAPE_pct=100 * (e.abs() / df.actual).mean(), bias=e.mean(), bias_pct=100 * e.sum() / df.actual.sum()))

def run():
    w = weekly_series(); log.info("weekly series: %d weeks %s..%s", len(w), w.week.min().date(), w.week.max().date())
    res, picks, backtests, fwd, interval_tbl = [], {}, {}, [], []
    for target in ["orders", "revenue"]:
        y = w[target].values.astype(float); r = rolling(y, METHODS); r["target"] = target; res.append(r)
        sc = r[r.h.isin([1, 4])].groupby(["method", "h"]).apply(score).reset_index(); sc["target"] = target
        interval_tbl.append(sc)
        # selection rule: lowest h=1 RMSE among all methods on identical origins
        s1 = sc[sc.h == 1].set_index("method").RMSE; picks[target] = s1.idxmin()
        log.info("%s best (h=1 RMSE): %s", target, picks[target])
        # forward projection with empirical intervals from the selected method's rolling errors at each horizon
        best = picks[target]; f = METHODS[best]; fc = f(y, HMAX); eb = r[r.method == best]
        for h in range(1, HMAX + 1):
            e = (eb[eb.h == h].forecast - eb[eb.h == h].actual).values
            q = np.quantile(e, [.025, .1, .9, .975]) if len(e) >= 8 else np.array([np.nan] * 4)
            fwd.append(dict(target=target, week=w.week.max() + pd.Timedelta(days=7 * h), horizon=h, forecast=fc[h - 1], lo80=fc[h - 1] - q[2], hi80=fc[h - 1] - q[1], lo95=fc[h - 1] - q[3], hi95=fc[h - 1] - q[0], error_samples=len(e), method=best))
    R = pd.concat(res); S = pd.concat(interval_tbl)
    S.to_csv(TABLES / "forecast_metrics.csv", index=False)
    F = pd.DataFrame(fwd); F["note"] = "Projection of 2017-18 pattern past end of dataset (Aug-2018). Empirical intervals from rolling-origin errors (small sample). NOT validated against actuals and NOT a current-market forecast."
    F.to_csv(TABLES / "forecast_forward_projection.csv", index=False)
    # backtest table (h=1) for BI
    bt = []
    for target in ["orders", "revenue"]:
        b = R[(R.target == target) & (R.h == 1) & (R.method == picks[target])]
        bt.append(pd.DataFrame({"week": w.week.values[b.target_idx.values], "target": target, "actual": b.actual.values, "forecast_h1": b.forecast.values, "method": picks[target]}))
        s4 = R[(R.target == target) & (R.h == 4) & (R.method == picks[target])]
    pd.concat(bt).to_csv(PROCESSED / "forecast_backtest_h1.csv", index=False)
    pd.concat([w.assign(kind="actual").melt(id_vars=["week", "kind"], var_name="target", value_name="value")]).to_csv(PROCESSED / "weekly_series.csv", index=False)
    # figures: actual vs predicted (h=1 and h=4) for top methods + series with forward projection
    fig, ax = plt.subplots(2, 2, figsize=(15, 8.5))
    for j, target in enumerate(["orders", "revenue"]):
        for i, h in enumerate([1, 4]):
            a = ax[i, j]; sub = R[(R.target == target) & (R.h == h)]
            rank = S[(S.target == target) & (S.h == h)].sort_values("RMSE").method.head(3).tolist()
            act = sub[sub.method == rank[0]]; a.plot(w.week.values[act.target_idx], act.actual, "k-", lw=2, label="Actual")
            for m in rank + (["Naive"] if "Naive" not in rank else []):
                s = sub[sub.method == m]; a.plot(w.week.values[s.target_idx], s.forecast, "--", label=m)
            a.set_title(f"Weekly {target}: actual vs {h}-week-ahead forecast (rolling origin)"); a.legend(fontsize=7); a.tick_params(axis="x", rotation=30)
    fig.tight_layout(); fig.savefig(FIGS / "40_forecast_backtest.png", dpi=130); plt.close(fig)
    fig, ax = plt.subplots(1, 2, figsize=(15, 4.6))
    for j, target in enumerate(["orders", "revenue"]):
        f = F[F.target == target]; ax[j].plot(w.week, w[target], "k-", label="Actual"); ax[j].plot(f.week, f.forecast, "r--", label=f"Projection ({f.method.iloc[0]})")
        ax[j].fill_between(f.week, f.lo95, f.hi95, color="r", alpha=.12, label="95% empirical interval"); ax[j].fill_between(f.week, f.lo80, f.hi80, color="r", alpha=.22, label="80% empirical interval")
        ax[j].set_title(f"Weekly {target}: 8-week projection beyond dataset end (illustrative)"); ax[j].legend(fontsize=7)
    fig.tight_layout(); fig.savefig(FIGS / "41_forecast_projection.png", dpi=130); plt.close(fig)
    json.dump(dict(picks=picks, weeks=len(w), first=str(w.week.min().date()), last=str(w.week.max().date()), init_weeks=INIT, horizon=HMAX), open(TABLES / "forecast_summary.json", "w"), indent=2)
    return S, picks, F

if __name__ == "__main__":
    from .logging_setup import setup; setup(); run()
