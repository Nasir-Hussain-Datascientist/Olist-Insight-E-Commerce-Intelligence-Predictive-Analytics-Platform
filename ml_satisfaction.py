"""MODEL D - Predict low customer review (score<=2) from order & delivery characteristics.
PREDICTION POINT: order delivered to customer (the review request is triggered around then). Features: A2 handover-stage features + realised
delivery outcome (delivery_days, delay_days, is_late, days early). Review text/score/timestamps are NOT features.
Association only - no causal claims."""
import logging, json, warnings
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.metrics import roc_auc_score, average_precision_score, precision_recall_curve, confusion_matrix
from sklearn.inspection import permutation_importance
from .config import SEED, TABLES, FIGS, MODELS
from .features import build_order_base, delivery_features
from .ml_delivery import chrono_split, metrics, best_f1_threshold
import joblib, sqlite3
from .config import DB_PATH

log = logging.getLogger(__name__)
warnings.filterwarnings("ignore")

def run():
    full = build_order_base().sort_values("purchase_ts").reset_index(drop=True)
    pop = full[(full.has_valid_delivery == 1) & full.review_score.notna() & full.carrier_ts.notna()].reset_index(drop=True)
    pop["low_review"] = (pop.review_score <= 2).astype(int)
    tr, va, te = chrono_split(pop)
    # timing sanity: are reviews created before delivery?
    con = sqlite3.connect(DB_PATH)
    rv = pd.read_sql_query("SELECT order_id, creation_ts FROM FactReviews WHERE is_latest_for_order=1", con, parse_dates=["creation_ts"])
    t = pop.merge(rv, on="order_id"); before = float((t.creation_ts < t.delivered_ts.dt.normalize()).mean())
    prior = pop.loc[tr, "is_late"].mean(); prior_days = pop.loc[tr, "delivery_days"].mean()
    X, meta = delivery_features(full, prior, prior_days, "handover"); X["order_id"] = meta.order_id.values; X = X.set_index("order_id")
    d = meta.set_index("order_id")
    Z = X.loc[pop.order_id.values].reset_index(drop=True)
    Z["delivery_days"] = pop.delivery_days.values; Z["delay_days"] = pop.delay_days.values; Z["is_late"] = pop.is_late.values
    Z["late_gt7d"] = (pop.delay_days > 7).astype(int).values; Z["days_early"] = (-pop.delay_days).clip(lower=0).values
    y = pop.low_review
    sp = {k: (Z.loc[i].reset_index(drop=True), y.loc[i].reset_index(drop=True)) for k, i in [("train", tr), ("validation", va), ("test", te)]}
    delay_cols = ["delay_days", "is_late", "late_gt7d", "days_early", "delivery_days"]
    models = {"Baseline: delay-only Logistic Regression": (delay_cols, make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(max_iter=1000, class_weight="balanced"))),
              "Logistic Regression (all features)": (list(Z.columns), make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(max_iter=2000, class_weight="balanced", C=0.3))),
              "Gradient Boosting (HistGB)": (list(Z.columns), HistGradientBoostingClassifier(max_iter=250, learning_rate=0.05, max_leaf_nodes=24, min_samples_leaf=60, l2_regularization=1.0, class_weight="balanced", random_state=SEED))}
    rows, probs = [], {}
    for n, (cols, m) in models.items():
        m.fit(sp["train"][0][cols], sp["train"][1]); pv = m.predict_proba(sp["validation"][0][cols])[:, 1]; pt = m.predict_proba(sp["test"][0][cols])[:, 1]
        thr = best_f1_threshold(sp["validation"][1], pv); probs[n] = (m, cols, thr, pt)
        for s_, yy, pp in [("validation", sp["validation"][1], pv), ("test", sp["test"][1], pt)]: rows.append(dict(model=n, split=s_, operating_point="val-F1-optimal threshold", **metrics(yy, pp, thr)))
        log.info("%s val AP=%.3f test AUC=%.3f AP=%.3f", n, average_precision_score(sp["validation"][1], pv), roc_auc_score(sp["test"][1], pt), average_precision_score(sp["test"][1], pt))
    R = pd.DataFrame(rows); R.to_csv(TABLES / "satisfaction_model_metrics.csv", index=False)
    best = "Gradient Boosting (HistGB)"; m, cols, thr, pt = probs[best]; yte = sp["test"][1]
    joblib.dump(dict(model=m, threshold=thr, features=cols), MODELS / "low_review_model.joblib")
    Xs = sp["test"][0][cols]; s = np.random.RandomState(SEED).choice(len(Xs), min(8000, len(Xs)), replace=False)
    pi = permutation_importance(m, Xs.iloc[s], yte.iloc[s], scoring="average_precision", n_repeats=3, random_state=SEED)
    imp = pd.DataFrame({"feature": cols, "importance": pi.importances_mean}).sort_values("importance", ascending=False); imp.to_csv(TABLES / "satisfaction_feature_importance.csv", index=False)
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.6))
    for n, (mm, cc, tt, p_) in probs.items():
        pr, rc, _ = precision_recall_curve(yte, p_); ax[0].plot(rc, pr, label=f"{n} (AP={average_precision_score(yte, p_):.3f})")
    ax[0].axhline(yte.mean(), ls="--", c="grey", label=f"base rate {yte.mean():.3f}"); ax[0].set(xlabel="Recall", ylabel="Precision", title="Low-review prediction: precision-recall (test)"); ax[0].legend(fontsize=7)
    top = imp.head(12).iloc[::-1]; ax[1].barh(top.feature, top.importance, color="#3b6fb6"); ax[1].set_title("Permutation importance (HistGB, test)")
    fig.tight_layout(); fig.savefig(FIGS / "32_satisfaction_model.png", dpi=130); plt.close(fig)
    info = dict(population=len(pop), low_review_rate=round(float(y.mean()), 4), reviews_created_before_delivery_date_pct=round(100 * before, 2),
                splits={k: (len(v[1]), round(float(v[1].mean()), 4)) for k, v in sp.items()}, best_model=best)
    json.dump(info, open(TABLES / "satisfaction_model_summary.json", "w"), indent=2)
    return R, imp, info

if __name__ == "__main__":
    from .logging_setup import setup; setup(); run()
