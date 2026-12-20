# Customer Review Intelligence Report (Portuguese)

![themes](../reports/figures/50_review_themes.png)
![sent](../reports/figures/51_sentiment_vs_score.png)
![words](../reports/figures/52_word_log_odds.png)

## Scope & method
40,596 of 98,673 order reviews (41.14%) contain text, so **conclusions describe reviewers who chose to write**, not all customers. Pipeline (`src/nlp.py`): lower-casing, accent removal (nao/não unified), URL and elongation clean-up, a Portuguese stop-word list (hand-written, offline), negation-aware lexicon, TF-IDF (1-2 grams) + Logistic Regression, NMF topics on 1-2 star reviews, keyword-regex themes. Star labels: 1-2 negative, 4-5 positive, 3 neutral.

## Validation (agreement with stars; no human-labelled truth exists)
| Method | Result |
|---|---|
| Lexicon vs stars | Spearman 0.67; binary agreement 85.4%; non-zero coverage 72% |
| TF-IDF+LR (test 2018-06-27..2018-08-31, n=5,561) | accuracy 94.3%, macro-F1 0.926; majority baseline 75.7%; lexicon on same test 90.1% |
Confusion (rows=actual neg/pos, cols=pred neg/pos): [[1290, 62], [256, 3953]]. These measure consistency with the rating the customer gave, not "true sentiment"; sarcasm, mixed reviews and rating/text mismatches are errors we cannot separate. Sentiment-vs-score table:
| review_score | reviews | mean_lexicon_score | pct_lexicon_negative | pct_lexicon_positive | mean_model_p_negative |
|---|---|---|---|---|---|
| 1 | 8693 | -1.091 | 60.796 | 3.232 | 0.894 |
| 2 | 2130 | -0.671 | 47.418 | 8.779 | 0.800 |
| 3 | 3525 | -0.102 | 30.071 | 27.546 | 0.560 |
| 4 | 5905 | 0.753 | 9.060 | 60.034 | 0.218 |
| 5 | 20343 | 1.269 | 1.686 | 78.867 | 0.091 |

## Top complaint themes (share of 1-2 star text reviews)
| theme | negative_pct | positive_pct | negative_reviews | ratio |
|---|---|---|---|---|
| Not received / still waiting | 29.37 | 1.12 | 3179 | 26.31 |
| Seller / customer service | 15.53 | 10.24 | 1681 | 1.52 |
| Refund / cancellation / return | 10.62 | 0.40 | 1149 | 26.29 |
| Incomplete / partial delivery | 10.07 | 0.98 | 1090 | 10.29 |
| Wrong / different item | 8.36 | 0.75 | 905 | 11.20 |
| Late / slow delivery | 7.82 | 1.58 | 846 | 4.94 |
| Defective / damaged | 7.06 | 1.07 | 764 | 6.57 |
| Poor quality / misdescribed | 2.87 | 0.06 | 311 | 50.28 |
| Packaging | 1.72 | 0.75 | 186 | 2.30 |
## Top satisfaction drivers (share of 4-5 star text reviews)
| theme | positive_pct | negative_pct | positive_reviews | ratio |
|---|---|---|---|---|
| Fast / early delivery | 36.65 | 3.98 | 9621 | 9.20 |
| Recommendation | 20.82 | 5.65 | 5464 | 3.68 |
| Product quality | 15.42 | 4.12 | 4048 | 3.74 |
| Seller service | 13.31 | 10.07 | 3493 | 1.32 |
| Price / value | 2.70 | 0.95 | 710 | 2.84 |
| As described / expectations | 1.96 | 0.27 | 515 | 7.32 |
Themes are keyword counts and can co-occur; "Seller / customer service" is a broad mention theme (it also appears in positive reviews) rather than a pure complaint.

## NMF topics in negative reviews (data-driven cross-check)
| topic | top_terms | share_of_negative_reviews_pct |
|---|---|---|
| 1 | recebi, momento, hoje, avaliar, mercadoria, paguei, errado, posso, consta, data | 16.0 |
| 2 | entregue, momento, consta, site, data, hoje, presente, somente, comprado, status | 7.3 |
| 3 | chegou, mercadoria, quebrado, nunca, residencia, mes, hoje, momento, faz, defeito | 7.9 |
| 4 | entrega, demora, atraso, data, hoje, atrasada, previsao, correios, aguardando, momento | 10.1 |
| 5 | agora, apenas, aguardando, dois, nada, loja, nota, contato, duas, fiz | 26.0 |
| 6 | qualidade, pessima, recomendo, ruim, gostei, loja, diferente, defeito, foto, baixa | 18.6 |
| 7 | prazo, passou, dentro, longo, nada, fora, entrega, previsto, cumpriu, deram | 6.8 |
| 8 | quero, dinheiro, volta, devolver, saber, receber, devolucao, gostaria, troca, paguei | 7.2 |

## Management findings
1. **"Not received / still waiting" is the dominant complaint** (29.4% of negative text reviews, 26x more common than in positive reviews) - a fulfilment/tracking failure, not merely lateness (7.8% mention lateness).
2. **Order accuracy issues** - wrong item, incomplete/partial delivery, defects - together affect a large minority of negative reviews (themes above) and are seller-quality issues.
3. **Refund/return friction** appears in 10.6% of negative reviews (26x lift) - customers ask for money back, signalling unresolved disputes.
4. **Satisfaction is driven by speed and expectations met**: fast/early delivery appears in 36.7% of positive reviews; recommendation language in 20.8%.
5. Strongest data-driven negative cues: nao, comprei, nao recebi, nao recomendo, pessima, pessimo, nem, ruim.

Association, not causation: reviews are written after the experience and themes co-occur with order problems we cannot fully observe.
