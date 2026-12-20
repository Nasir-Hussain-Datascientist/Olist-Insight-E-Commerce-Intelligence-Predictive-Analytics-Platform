"""Portuguese review intelligence. Offline implementation (no external NLP models available):
 accent-normalisation, hand-written Portuguese stop-words, lexicon sentiment (validated against star ratings as WEAK labels),
 TF-IDF + Logistic Regression sentiment classifier (chronological split), NMF topics, regex complaint/praise themes.
Validation caveat: star ratings are a proxy; no human-annotated ground truth exists, so reported accuracy = agreement with star proxy only."""
import re, json, logging, sqlite3, unicodedata, warnings
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt, seaborn as sns
from collections import Counter
from scipy.stats import spearmanr
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.decomposition import NMF
from sklearn.metrics import classification_report, confusion_matrix, f1_score, accuracy_score
from .config import DB_PATH, TABLES, FIGS, DOCS, PROCESSED, SEED

log = logging.getLogger(__name__)
warnings.filterwarnings("ignore")

def strip_accents(t): return unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
STOP = set(strip_accents(w) for w in """a o as os um uma uns umas de do da dos das em no na nos nas por para pra pro com sem sob sobre entre ate ao aos e ou mas que se como quando onde
quem qual quais porque pois porem entao tambem so ja la aqui ali isso isto esse essa esses essas este esta estes estas aquele aquela eu tu ele ela nos eles elas me te lhe meu minha meus minhas seu sua
seus suas foi era ser sou e eh sao estou esta estava estao fui tinha tem tive ter tendo ha havia fez fazer feito muito muita muitos muitas mais menos bem pouco tudo toda todo todos todas outro outra
outros outras mesmo mesma ainda depois antes dia dias vez vezes so vc voce q pq tb tbm ta to ne la vai vou foi vem veio produto produtos pedido compra comprei""".split())
NEGATORS = {"nao", "nunca", "nem", "jamais", "sem"}
POS = set(strip_accents(w) for w in """otimo otima excelente bom boa perfeito perfeita adorei amei recomendo recomendado satisfeito satisfeita rapido rapida maravilhoso maravilhosa lindo linda gostei
parabens agradeco obrigado obrigada tranquilo certinho impecavel show top legal bonito bonita eficiente pontual confiavel superou ideal incrivel sensacional espetacular nota10 aprovado""".split())
NEG = set(strip_accents(w) for w in """pessimo pessima ruim horrivel atrasou atraso atrasado atrasada demora demorou demorado defeito defeituoso defeituosa quebrado quebrada quebrou errado errada falta faltou
decepcao decepcionado decepcionada insatisfeito insatisfeita lamentavel fraude enganosa enganado golpe absurdo descaso reclamar problema problemas cancelar cancelado reembolso devolver devolucao estorno
infelizmente fraco fraca falso falsa estragado estragada danificado amassado pior vergonha desrespeito""".split())
NOT_RECEIVED = re.compile(r"\b(nao|nunca) (recebi|chegou|chegaram|entregaram|entregou|veio|vieram)|ate hoje|aguardando|ainda nao (recebi|chegou)")

def clean(t):
    t = strip_accents(str(t).lower()); t = re.sub(r"https?://\S+|www\.\S+", " ", t); t = re.sub(r"(.)\1{2,}", r"\1\1", t)   # muitooo -> muitoo
    t = re.sub(r"[^a-z\s]", " ", t); return re.sub(r"\s+", " ", t).strip()
def tokens(t, drop_stop=True): return [w for w in t.split() if len(w) > 1 and not (drop_stop and w in STOP)]
def lexicon_score(t):
    toks = t.split(); s = 0
    for i, w in enumerate(toks):
        v = 1 if w in POS else (-1 if w in NEG else 0)
        if v and any(x in NEGATORS for x in toks[max(0, i - 3):i]): v = -v
        s += v
    if NOT_RECEIVED.search(t): s -= 2
    return s

THEMES = {
 "Not received / still waiting": r"\b(nao|nunca) (recebi|chegou|chegaram|entregaram|entregou|veio|vieram)|ate hoje|aguardando|ainda nao (recebi|chegou)",
 "Late / slow delivery": r"atras|demor|fora do prazo|passou do prazo|prazo (de entrega )?(estourou|vencido)",
 "Wrong / different item": r"errad|diferente|outro produto|trocaram|nao e o (que|produto)|nao corresponde",
 "Defective / damaged": r"defeit|quebrad|quebrou|danific|nao funciona|estragad|rasgad|amassad|avari",
 "Incomplete / partial delivery": r"faltou|falta[mn]?\b|so (chegou|recebi|veio)|apenas (um|uma|1)|incomplet|parcial|\bchegou (um|so)",
 "Seller / customer service": r"vendedor|loja|atendimento|resposta|\bsac\b|contato|ninguem respond",
 "Refund / cancellation / return": r"reembols|estorno|cancel|devolu|dinheiro de volta|devolver",
 "Poor quality / misdescribed": r"qualidade (ruim|pessima|horrivel|baixa)|pessima qualidade|propaganda enganosa|nao (e|tem) (original|de qualidade)|falsific|nao condiz",
 "Packaging": r"embalagem|mal embalad",
}
PRAISE = {
 "Fast / early delivery": r"rapid|antes do prazo|chegou antes|super rapido|entrega rapida|dentro do prazo|no prazo|pontual",
 "Product quality": r"qualidade|otim[oa] produto|excelente produto|produto (otimo|excelente|bom|perfeito)",
 "Recommendation": r"recomend",
 "As described / expectations": r"conforme (descri|anunci)|como (descrito|anunciado)|igual (a foto|ao anunc)|superou",
 "Price / value": r"preco|custo beneficio|barato|valeu a pena",
 "Seller service": r"vendedor|atendimento|loja|parabens",
}

def run():
    con = sqlite3.connect(DB_PATH)
    r = pd.read_sql_query("""SELECT r.review_id, r.order_id, r.review_score, r.comment_title, r.comment_message, r.creation_ts FROM FactReviews r WHERE r.is_latest_for_order=1""", con, parse_dates=["creation_ts"])
    n_all = len(r); r = r[r.comment_message.notna() & (r.comment_message.str.strip() != "")].copy()
    r["text_raw"] = (r.comment_title.fillna("") + " " + r.comment_message).str.strip(); r["text"] = r.text_raw.map(clean)
    r = r[r.text.str.len() > 1].sort_values("creation_ts").reset_index(drop=True)
    log.info("reviews with text: %d of %d (%.1f%%)", len(r), n_all, 100 * len(r) / n_all)
    r["proxy"] = np.select([r.review_score <= 2, r.review_score >= 4], ["negative", "positive"], "neutral")
    # --- word frequency
    freq = {k: Counter(w for t in r[r.proxy == k].text for w in set(tokens(t))) for k in ["negative", "positive"]}
    nn, npos = (r.proxy == "negative").sum(), (r.proxy == "positive").sum()
    wf = pd.DataFrame({"neg_docs": pd.Series(freq["negative"]), "pos_docs": pd.Series(freq["positive"])}).fillna(0)
    wf["neg_pct"] = 100 * wf.neg_docs / nn; wf["pos_pct"] = 100 * wf.pos_docs / npos; wf["total"] = wf.neg_docs + wf.pos_docs
    wf = wf[wf.total >= 100]; wf["log_odds_neg_vs_pos"] = np.log((wf.neg_docs + 1) / (nn + 2)) - np.log((wf.pos_docs + 1) / (npos + 2))
    wf.sort_values("total", ascending=False).head(300).to_csv(TABLES / "nlp_word_frequency.csv")
    # --- lexicon sentiment, validated vs star proxy
    r["lex_score"] = r.text.map(lexicon_score); r["lex_label"] = np.select([r.lex_score > 0, r.lex_score < 0], ["positive", "negative"], "neutral")
    bin_ = r[r.proxy != "neutral"]; yb = bin_.proxy
    rho = spearmanr(r.lex_score, r.review_score).statistic
    lex_bin_pred = np.where(bin_.lex_score >= 0, "positive", "negative")
    lex = dict(spearman_score_vs_stars=float(rho), binary_accuracy=float(accuracy_score(yb, lex_bin_pred)), binary_macro_f1=float(f1_score(yb, lex_bin_pred, average="macro")),
               coverage_nonzero_pct=float(100 * (r.lex_score != 0).mean()), n=int(len(r)))
    # --- supervised TF-IDF + LR (chronological 70/15/15 on text-bearing reviews; binary neg vs pos)
    n = len(bin_); a, b = int(n * .7), int(n * .85); tr, va, te = bin_.iloc[:a], bin_.iloc[a:b], bin_.iloc[b:]
    vec = TfidfVectorizer(ngram_range=(1, 2), min_df=5, max_df=.5, sublinear_tf=True); Xtr = vec.fit_transform(tr.text)
    clf = LogisticRegression(max_iter=2000, C=1.0, class_weight="balanced", random_state=SEED).fit(Xtr, (tr.proxy == "negative").astype(int))
    def ev(df): p = clf.predict_proba(vec.transform(df.text))[:, 1]; return p, np.where(p >= .5, "negative", "positive")
    pv, lv = ev(va); pt, lt = ev(te)
    sup = dict(validation_accuracy=float(accuracy_score(va.proxy, lv)), validation_macro_f1=float(f1_score(va.proxy, lv, average="macro")),
               test_accuracy=float(accuracy_score(te.proxy, lt)), test_macro_f1=float(f1_score(te.proxy, lt, average="macro")),
               test_report=classification_report(te.proxy, lt, output_dict=True), test_confusion=confusion_matrix(te.proxy, lt, labels=["negative", "positive"]).tolist(),
               lexicon_on_same_test=dict(accuracy=float(accuracy_score(te.proxy, np.where(te.lex_score >= 0, "positive", "negative"))), macro_f1=float(f1_score(te.proxy, np.where(te.lex_score >= 0, "positive", "negative"), average="macro"))),
               n_train=len(tr), n_val=len(va), n_test=len(te), test_period=[str(te.creation_ts.min().date()), str(te.creation_ts.max().date())])
    # baseline for context: majority class
    sup["majority_class_test_accuracy"] = float((te.proxy == te.proxy.mode()[0]).mean())
    fn = np.array(vec.get_feature_names_out()); co = clf.coef_[0]; order = np.argsort(co)
    drivers = pd.concat([pd.DataFrame({"term": fn[order[::-1][:40]], "coef": co[order[::-1][:40]], "direction": "negative-review driver"}),
                         pd.DataFrame({"term": fn[order[:40]], "coef": co[order[:40]], "direction": "positive-review driver"})]); drivers.to_csv(TABLES / "nlp_sentiment_terms.csv", index=False)
    # all-review model scores with split flag (so BI users can see in-sample vs out-of-sample)
    r["p_negative"] = clf.predict_proba(vec.transform(r.text))[:, 1]
    split = pd.Series("not_binary_labelled", index=r.index); split.loc[tr.index] = "train"; split.loc[va.index] = "validation"; split.loc[te.index] = "test"; r["model_split"] = split
    # --- topics (NMF on negative reviews)
    neg = r[r.proxy == "negative"]; tv = TfidfVectorizer(min_df=15, max_df=.4, stop_words=list(STOP), token_pattern=r"[a-z]{3,}"); M = tv.fit_transform(neg.text)
    nmf = NMF(8, random_state=SEED, init="nndsvda", max_iter=400).fit(M); terms = np.array(tv.get_feature_names_out())
    topics = pd.DataFrame([dict(topic=i + 1, top_terms=", ".join(terms[np.argsort(-c)[:10]]), share_of_negative_reviews_pct=float(100 * (nmf.transform(M).argmax(1) == i).mean())) for i, c in enumerate(nmf.components_)])
    topics.to_csv(TABLES / "nlp_negative_topics.csv", index=False)
    # --- themes
    def theme_table(rx, mask_a, mask_b, la, lb):
        rows = []
        for k, p in rx.items():
            f = r.text.str.contains(p, regex=True); rows.append(dict(theme=k, **{f"{la}_pct": 100 * f[mask_a].mean(), f"{lb}_pct": 100 * f[mask_b].mean(), f"{la}_reviews": int(f[mask_a].sum())}))
        t = pd.DataFrame(rows); t["ratio"] = t[f"{la}_pct"] / t[f"{lb}_pct"].replace(0, np.nan); return t.sort_values(f"{la}_pct", ascending=False)
    ct = theme_table(THEMES, r.proxy == "negative", r.proxy == "positive", "negative", "positive"); ct.to_csv(TABLES / "nlp_complaint_themes.csv", index=False)
    pt_ = theme_table(PRAISE, r.proxy == "positive", r.proxy == "negative", "positive", "negative"); pt_.to_csv(TABLES / "nlp_praise_themes.csv", index=False)
    for k, p in THEMES.items(): r["theme_" + re.sub(r"\W+", "_", k.lower()).strip("_")] = r.text.str.contains(p, regex=True).astype(int)
    out = r.drop(columns=["text_raw", "comment_title", "comment_message"]).rename(columns={"text": "text_clean"})
    out.drop(columns=["text_clean"]).to_csv(PROCESSED / "review_sentiment.csv", index=False)
    by = r.groupby("review_score").agg(reviews=("lex_score", "size"), mean_lexicon_score=("lex_score", "mean"), pct_lexicon_negative=("lex_label", lambda s: 100 * (s == "negative").mean()),
                                         pct_lexicon_positive=("lex_label", lambda s: 100 * (s == "positive").mean()), mean_model_p_negative=("p_negative", "mean")).reset_index(); by.to_csv(TABLES / "nlp_sentiment_by_score.csv", index=False)
    json.dump(dict(reviews_total=int(n_all), reviews_with_text=int(len(r)), text_share_pct=round(100 * len(r) / n_all, 2), proxy_counts=r.proxy.value_counts().to_dict(), lexicon=lex, supervised=sup,
                   monthly_theme_note="Themes are keyword-regex counts; multiple themes can co-occur in one review."), open(TABLES / "nlp_summary.json", "w"), indent=2)
    # --- figures
    fig, ax = plt.subplots(1, 2, figsize=(14, 5)); c = ct.sort_values("negative_pct"); ax[0].barh(c.theme, c.negative_pct, color="#c0392b"); ax[0].set_xlabel("% of 1-2 star reviews with text"); ax[0].set_title("Complaint themes (1-2 star reviews)")
    p_ = pt_.sort_values("positive_pct"); ax[1].barh(p_.theme, p_.positive_pct, color="#2e8b57"); ax[1].set_xlabel("% of 4-5 star reviews with text"); ax[1].set_title("Satisfaction themes (4-5 star reviews)")
    fig.tight_layout(); fig.savefig(FIGS / "50_review_themes.png", dpi=130); plt.close(fig)
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.5)); sns.barplot(data=by, x="review_score", y="mean_lexicon_score", color="#3b6fb6", ax=ax[0]); ax[0].set_title("Lexicon sentiment score by star rating"); ax[0].set_ylabel("mean lexicon score")
    sns.barplot(data=by, x="review_score", y="mean_model_p_negative", color="#c0392b", ax=ax[1]); ax[1].set_title("Classifier P(negative) by star rating\n(in-sample for most rows; see model_split)"); ax[1].set_ylabel("mean P(negative)")
    fig.tight_layout(); fig.savefig(FIGS / "51_sentiment_vs_score.png", dpi=130); plt.close(fig)
    top = wf.sort_values("total", ascending=False).head(25).sort_values("log_odds_neg_vs_pos")
    fig, ax = plt.subplots(figsize=(7, 7)); ax.barh(top.index, top.log_odds_neg_vs_pos, color=np.where(top.log_odds_neg_vs_pos > 0, "#c0392b", "#2e8b57")); ax.set_title("25 most frequent words: log-odds negative vs positive reviews"); fig.tight_layout(); fig.savefig(FIGS / "52_word_log_odds.png", dpi=130); plt.close(fig)
    return dict(lex=lex, sup=sup, themes=ct, praise=pt_, topics=topics, by=by, drivers=drivers, wf=wf)

if __name__ == "__main__":
    from .logging_setup import setup; setup(); run()
