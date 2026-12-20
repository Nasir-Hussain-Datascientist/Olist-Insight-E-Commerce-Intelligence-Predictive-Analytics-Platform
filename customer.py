"""Customer intelligence: RFM, K-Means segmentation (Model B), inactivity analysis, geography."""
import logging, sqlite3, json
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt, seaborn as sns
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score, calinski_harabasz_score, davies_bouldin_score
from .config import DB_PATH, TABLES, FIGS, SEED, INACTIVITY_DAYS, PROCESSED

log = logging.getLogger(__name__)

def rfm_frame(con=None):
    con = con or sqlite3.connect(DB_PATH)
    o = pd.read_sql_query("""SELECT customer_unique_id, purchase_ts, items_revenue FROM FactOrders
                             WHERE order_status NOT IN ('canceled','unavailable') AND item_count>0""", con, parse_dates=["purchase_ts"])
    snap = o.purchase_ts.max().normalize() + pd.Timedelta(days=1)
    g = o.groupby("customer_unique_id").agg(last=("purchase_ts", "max"), first=("purchase_ts", "min"), frequency=("purchase_ts", "size"), monetary=("items_revenue", "sum"))
    g["recency_days"] = (snap - g["last"]).dt.days
    g["tenure_days"] = (snap - g["first"]).dt.days
    return g.reset_index(), snap

def k_selection(X, ks=range(2, 9)):
    rng = np.random.RandomState(SEED); idx = rng.choice(len(X), 15000, replace=False); rows = []
    for k in ks:
        km = KMeans(k, n_init=10, random_state=SEED).fit(X)
        rows.append(dict(k=k, inertia=km.inertia_, silhouette=silhouette_score(X[idx], km.labels_[idx]),
                         calinski_harabasz=calinski_harabasz_score(X, km.labels_), davies_bouldin=davies_bouldin_score(X, km.labels_),
                         smallest_cluster_pct=100 * np.bincount(km.labels_).min() / len(X)))
    return pd.DataFrame(rows)

def kmeans_select(X, ks=range(2, 9), min_cluster_pct=5.0):
    sel = k_selection(X, ks)
    ok = sel[(sel.k >= 3) & (sel.k <= 6) & (sel.smallest_cluster_pct >= min_cluster_pct)]
    ok = ok if len(ok) else sel[sel.k >= 3]
    return sel, int(ok.loc[ok.silhouette.idxmax(), "k"])

def tier(m, lo, hi):
    return "high" if m >= hi else ("low" if m < lo else "mid")

STRATEGY = {
    "repeat": "Loyalty programme, early access and replenishment reminders; split inactive repeat buyers into a win-back track. Protect service quality (they are the most valuable relationship).",
    ("active", "high"): "Premium service and delivery guarantees, review/referral requests; avoid blanket discounts (already high value); cross-sell complementary categories.",
    ("active", "mid"): "Second-purchase nudge within 30-60 days (category-relevant recommendations, free-shipping threshold); request review.",
    ("active", "low"): "Low-cost second-purchase e-mail journey; bundle/threshold offers to lift basket size; do not over-invest in paid media.",
    ("inactive", "high"): "Priority win-back: personalised offers on previously bought categories, test with a holdout group to measure incremental effect.",
    ("inactive", "mid"): "Standard reactivation e-mail series with holdout test; suppress after repeated non-response.",
    ("inactive", "low"): "Low-cost reactivation only; deprioritise paid media; monitor but do not discount heavily.",
}

def run():
    con = sqlite3.connect(DB_PATH)
    g, snap = rfm_frame(con)
    log.info("RFM customers=%d snapshot=%s", len(g), snap.date())
    # (a) all-customer clustering on log R,F,M: kept as documented diagnostic (frequency is degenerate)
    Xa = StandardScaler().fit_transform(np.log1p(g[["recency_days", "frequency", "monetary"]]))
    sel_all = k_selection(Xa); sel_all.to_csv(TABLES / "kmeans_k_selection_all_customers.csv", index=False)
    # (b) production segmentation: repeat buyers = own segment; one-time buyers clustered on log R and log M
    one = g[g.frequency == 1].copy(); rep = g[g.frequency >= 2].copy()
    Xo = StandardScaler().fit_transform(np.log1p(one[["recency_days", "monetary"]]))
    sel, k = kmeans_select(Xo); sel.to_csv(TABLES / "kmeans_k_selection.csv", index=False)
    km = KMeans(k, n_init=20, random_state=SEED).fit(Xo)
    one["cluster"] = km.labels_ + 1; rep["cluster"] = 0
    g = pd.concat([rep, one]).sort_values("customer_unique_id").reset_index(drop=True)
    lo, hi = one.monetary.quantile(1 / 3), one.monetary.quantile(2 / 3)
    prof = g.groupby("cluster").agg(customers=("customer_unique_id", "size"), recency_days_median=("recency_days", "median"), frequency_mean=("frequency", "mean"),
                                    monetary_median=("monetary", "median"), monetary_mean=("monetary", "mean"), revenue=("monetary", "sum")).reset_index()
    prof["customer_pct"] = 100 * prof.customers / prof.customers.sum(); prof["revenue_pct"] = 100 * prof.revenue / prof.revenue.sum()
    def lab(r):
        if r.cluster == 0: return "Repeat buyers", STRATEGY["repeat"]
        act = "active" if r.recency_days_median <= INACTIVITY_DAYS else "inactive"; t = tier(r.monetary_median, lo, hi)
        return f"{act.capitalize()} {t}-spend one-time buyers (C{int(r.cluster)})", STRATEGY[(act, t)]
    prof[["segment", "strategy"]] = prof.apply(lambda r: pd.Series(lab(r)), axis=1)
    g = g.merge(prof[["cluster", "segment"]], on="cluster")
    prof = prof.sort_values("revenue", ascending=False); prof.to_csv(TABLES / "customer_segment_profiles.csv", index=False)
    g["inactive_note"] = ""
    # rule-based RFM quintile scores for BI (kept alongside clusters)
    g["R"] = pd.qcut(g.recency_days.rank(method="first", ascending=False), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    g["M"] = pd.qcut(g.monetary.rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    g["F"] = np.where(g.frequency >= 3, 3, g.frequency).astype(int)   # frequency is degenerate (97% = 1); 3 levels only
    g["is_inactive_180d"] = (g.recency_days > INACTIVITY_DAYS).astype(int)
    out = g[["customer_unique_id", "recency_days", "frequency", "monetary", "tenure_days", "R", "F", "M", "cluster", "segment", "is_inactive_180d"]]
    out.to_csv(PROCESSED / "customer_rfm_segments.csv", index=False)
    # inactivity / repeat analysis
    ev = pd.read_sql_query("""SELECT customer_unique_id, purchase_ts FROM FactOrders WHERE order_status NOT IN ('canceled','unavailable') AND item_count>0""", con, parse_dates=["purchase_ts"]).sort_values(["customer_unique_id", "purchase_ts"])
    gap = ev.groupby("customer_unique_id").purchase_ts.diff().dt.days.dropna()
    info = dict(customers=len(g), snapshot=str(snap.date()), repeat_customers=int(len(rep)), repeat_rate_pct=round(100 * len(rep) / len(g), 2),
                one_time_pct=round(100 * (g.frequency == 1).mean(), 2), median_gap_days_repeat=float(gap.median()), p90_gap_days=float(gap.quantile(.9)),
                share_repeat_gaps_over_180d_pct=round(100 * (gap > 180).mean(), 2), inactive_180d_pct=round(100 * g.is_inactive_180d.mean(), 2), chosen_k_one_time=k,
                chosen_k_silhouette=float(sel.loc[sel.k == k, "silhouette"].iloc[0]),
                all_customer_k2_silhouette=float(sel_all.loc[sel_all.k == 2, "silhouette"].iloc[0]), repeat_buyers_inactive_180d_pct=round(100 * (rep.recency_days > INACTIVITY_DAYS).mean(), 2))
    json.dump(info, open(TABLES / "customer_inactivity_summary.json", "w"), indent=2)
    # figures
    fig, ax = plt.subplots(1, 3, figsize=(14, 4))
    ax[0].plot(sel.k, sel.silhouette, "o-"); ax[0].axvline(k, ls="--", c="grey"); ax[0].set_title("Silhouette (one-time buyers, 15k sample)"); ax[0].set_xlabel("k")
    ax[1].plot(sel.k, sel.inertia, "o-"); ax[1].set_title("Inertia (elbow)"); ax[1].set_xlabel("k")
    ax[2].plot(sel.k, sel.davies_bouldin, "o-"); ax[2].set_title("Davies-Bouldin (lower=better)"); ax[2].set_xlabel("k")
    fig.suptitle("K-Means cluster-count comparison on log-scaled RFM"); fig.tight_layout(); fig.savefig(FIGS / "20_kmeans_k_selection.png", dpi=130); plt.close(fig)
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.5)); pp = prof.sort_values("customer_pct", ascending=False)
    lab = [f"{c}: {s}" for c, s in zip(pp.cluster, pp.segment)]
    x = np.arange(len(pp)); ax[0].bar(x - .2, pp.customer_pct, .4, label="% customers"); ax[0].bar(x + .2, pp.revenue_pct, .4, label="% revenue"); ax[0].set_xticks(x); ax[0].set_xticklabels([f"C{c}" for c in pp.cluster]); ax[0].legend(); ax[0].set_title("Segment size vs revenue contribution")
    s = g.sample(8000, random_state=SEED); sns.scatterplot(data=s, x="recency_days", y="monetary", hue="cluster", palette="tab10", s=8, ax=ax[1]); ax[1].set_yscale("log"); ax[1].set_title("Recency vs monetary (8k sample)")
    fig.tight_layout(); fig.savefig(FIGS / "21_customer_segments.png", dpi=130); plt.close(fig)
    geo = pd.read_sql_query("""SELECT g.latitude, g.longitude, COUNT(*) n FROM DimCustomers c JOIN DimGeography g ON g.zip_code_prefix=c.zip_code_prefix GROUP BY 1,2""", con)
    fig, ax = plt.subplots(figsize=(6.5, 6.5)); hb = ax.hexbin(geo.longitude, geo.latitude, C=geo.n, reduce_C_function=np.sum, gridsize=45, cmap="YlOrRd", bins="log", mincnt=1)
    plt.colorbar(hb, label="customers (log)"); ax.set_title("Customer geographic distribution (zip-prefix centroids)"); ax.set_xlabel("longitude"); ax.set_ylabel("latitude")
    fig.tight_layout(); fig.savefig(FIGS / "22_customer_geography.png", dpi=130); plt.close(fig)
    con.close()
    return sel, prof, info

if __name__ == "__main__":
    from .logging_setup import setup; setup(); print(run())
