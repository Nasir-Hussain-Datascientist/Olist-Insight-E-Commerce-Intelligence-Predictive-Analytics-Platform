"""MODEL A - Delivery delay prediction (prediction point = order placement)."""
import logging, json, warnings
import numpy as np, pandas as pd, joblib, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.metrics import (precision_score, recall_score, f1_score, roc_auc_score, average_precision_score, confusion_matrix,
                             precision_recall_curve, roc_curve)
from sklearn.inspection import permutation_importance
from .config import SEED, MODELS, TABLES, FIGS, PROCESSED
from .features import build_order_base, delivery_features

log = logging.getLogger(__name__)
warnings.filterwarnings("ignore")

def chrono_split(d, frac=(0.70, 0.15, 0.15)):
    """Chronological split by order count (rule fixed in advance, not tuned on results)."""
    d = d.sort_values("purchase_ts"); n = len(d); a, b = int(n * frac[0]), int(n * (frac[0] + frac[1]))
    return d.index[:a], d.index[a:b], d.index[b:]

def metrics(y, p, thr):
    yh = (p >= thr).astype(int); tn, fp, fn, tp = confusion_matrix(y, yh, labels=[0, 1]).ravel()
    top = np.argsort(-p)[: max(1, len(p) // 10)]
    return dict(threshold=round(float(thr), 4), precision=precision_score(y, yh, zero_division=0), recall=recall_score(y, yh), f1=f1_score(y, yh),
                roc_auc=roc_auc_score(y, p), pr_auc=average_precision_score(y, p), base_rate=float(y.mean()), tn=int(tn), fp=int(fp), fn=int(fn), tp=int(tp),
                top_decile_capture=float(y.values[top].sum() / y.sum()), top_decile_precision=float(y.values[top].mean()))

def best_f1_threshold(y, p):
    pr, rc, th = precision_recall_curve(y, p); f = 2 * pr[:-1] * rc[:-1] / np.maximum(pr[:-1] + rc[:-1], 1e-9)
    return th[np.argmax(f)]

def run(point="purchase"):
    base = build_order_base()
    base = base[base.has_valid_delivery == 1].sort_values("purchase_ts").reset_index(drop=True)      # modelling population: delivered, coherent timestamps
    if point == "handover": base = base[base.carrier_ts.notna()].reset_index(drop=True)
    tr_i, va_i, te_i = chrono_split(base)
    prior = base.loc[tr_i, "is_late"].mean()                      # prior from TRAIN only
    # features must be built on the FULL history table (seller history uses earlier deliveries incl. other splits' *earlier* orders only)
    full = build_order_base().sort_values("purchase_ts").reset_index(drop=True)
    prior_days = base.loc[tr_i, 'delivery_days'].mean()
    X_all, meta = delivery_features(full, prior, prior_days, point)
    key = meta.order_id; idx = {o: i for i, o in enumerate(key)}
    pos = lambda ids: [idx[o] for o in base.loc[ids, "order_id"]]
    Xtr, Xva, Xte = (X_all.iloc[pos(i)].reset_index(drop=True) for i in (tr_i, va_i, te_i))
    ytr, yva, yte = (base.loc[i, "is_late"].astype(int).reset_index(drop=True) for i in (tr_i, va_i, te_i))
    bounds = {s: (str(base.loc[i, "purchase_ts"].min().date()), str(base.loc[i, "purchase_ts"].max().date()), int(len(i)), round(float(y.mean()), 4))
              for s, i, y in [("train", tr_i, ytr), ("validation", va_i, yva), ("test", te_i, yte)]}
    json.dump(bounds, open(TABLES / f"delivery_split_summary_{point}.json", "w"), indent=2); log.info("splits %s", bounds)
    models = {
        "Logistic Regression": make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(max_iter=2000, class_weight="balanced", C=0.5, random_state=SEED)),
        "Random Forest": RandomForestClassifier(n_estimators=150, max_depth=12, min_samples_leaf=40, max_features="sqrt", class_weight="balanced_subsample", n_jobs=1, random_state=SEED),
        "Gradient Boosting (HistGB)": HistGradientBoostingClassifier(max_iter=250, learning_rate=0.05, max_leaf_nodes=24, min_samples_leaf=60, l2_regularization=1.0,
                                                                     class_weight="balanced", early_stopping=False, random_state=SEED)}
    rows, fitted, probs = [], {}, {}
    for name, m in models.items():
        m.fit(Xtr, ytr); pv, pt = m.predict_proba(Xva)[:, 1], m.predict_proba(Xte)[:, 1]
        thr = best_f1_threshold(yva, pv); fitted[name] = (m, thr); probs[name] = (pv, pt)
        for split, y, p in [("validation", yva, pv), ("test", yte, pt)]:
            rows.append(dict(model=name, split=split, operating_point="val-F1-optimal threshold", **metrics(y, p, thr)))
        rows.append(dict(model=name, split="test", operating_point="default 0.5", **metrics(yte, pt, 0.5)))
        log.info("%s val AP=%.3f test AP=%.3f test AUC=%.3f", name, average_precision_score(yva, pv), average_precision_score(yte, pt), roc_auc_score(yte, pt))
    R = pd.DataFrame(rows); R.to_csv(TABLES / f"delivery_model_metrics_{point}.csv", index=False)
    val = R[(R.split == "validation")].set_index("model").pr_auc; best = val.idxmax()          # selection rule: validation PR-AUC
    m, thr = fitted[best]; joblib.dump(dict(model=m, threshold=thr, features=list(Xtr.columns), prior=float(prior)), MODELS / f"delivery_delay_model_{point}.joblib")
    # figures
    fig, ax = plt.subplots(1, 3, figsize=(16, 4.6))
    for n, (pv, pt) in probs.items():
        pr, rc, _ = precision_recall_curve(yte, pt); ax[0].plot(rc, pr, label=f"{n} (AP={average_precision_score(yte, pt):.3f})")
        fpr, tpr, _ = roc_curve(yte, pt); ax[1].plot(fpr, tpr, label=f"{n} (AUC={roc_auc_score(yte, pt):.3f})")
    ax[0].axhline(yte.mean(), ls="--", c="grey", label=f"base rate {yte.mean():.3f}"); ax[0].set(xlabel="Recall", ylabel="Precision", title="Precision-recall (test)"); ax[0].legend(fontsize=8)
    ax[1].plot([0, 1], [0, 1], "--", c="grey"); ax[1].set(xlabel="False positive rate", ylabel="True positive rate", title="ROC (test)"); ax[1].legend(fontsize=8)
    pt = probs[best][1]; cm = confusion_matrix(yte, (pt >= thr).astype(int)); ax[2].imshow(cm, cmap="Blues")
    for (i, j), v in np.ndenumerate(cm): ax[2].text(j, i, f"{v:,}", ha="center", va="center", color="black" if v < cm.max() / 2 else "white")
    ax[2].set(xticks=[0, 1], yticks=[0, 1], xticklabels=["pred on-time", "pred late"], yticklabels=["actual on-time", "actual late"], title=f"[{point}] Confusion matrix - {best}\n(thr={thr:.2f}, test)")
    fig.tight_layout(); fig.savefig(FIGS / f"30_delivery_model_evaluation_{point}.png", dpi=130); plt.close(fig)
    s = np.random.RandomState(SEED).choice(len(Xte), min(8000, len(Xte)), replace=False)
    pi = permutation_importance(m, Xte.iloc[s], yte.iloc[s], scoring="average_precision", n_repeats=3, random_state=SEED, n_jobs=1)
    imp = pd.DataFrame({"feature": Xte.columns, "importance": pi.importances_mean, "std": pi.importances_std}).sort_values("importance", ascending=False)
    imp.to_csv(TABLES / f"delivery_feature_importance_{point}.csv", index=False)
    top = imp.head(15).iloc[::-1]; fig, ax = plt.subplots(figsize=(8, 5.5)); ax.barh(top.feature, top.importance, xerr=top["std"], color="#3b6fb6")
    ax.set_title(f"Permutation importance ({best}, test, drop in PR-AUC)"); fig.tight_layout(); fig.savefig(FIGS / f"31_delivery_feature_importance_{point}.png", dpi=130); plt.close(fig)
    # predictions for BI (validation + test only: never in-sample)
    out = []
    for split, ids, p in [("validation", va_i, probs[best][0]), ("test", te_i, probs[best][1])]:
        b = base.loc[ids, ["order_id", "purchase_ts", "customer_state", "seller_state", "is_late"]].reset_index(drop=True)
        b["split"] = split; b["late_probability"] = p; b["predicted_late"] = (p >= thr).astype(int); out.append(b)
    out = pd.concat(out); out["risk_band"] = pd.cut(out.late_probability, [-1, .33, .66, 1.01], labels=["Low", "Medium", "High"])
    out.rename(columns={"is_late": "actual_late"}).to_csv(PROCESSED / f"delivery_predictions_{point}.csv", index=False)
    summary = dict(prediction_point=point, best_model=best, selection_rule="highest validation PR-AUC", prior_late_rate_train=float(prior), n_features=Xtr.shape[1])
    json.dump(summary, open(TABLES / f"delivery_model_summary_{point}.json", "w"), indent=2)
    return R, imp, summary

if __name__ == "__main__":
    from .logging_setup import setup; setup(); run("purchase"); run("handover")
