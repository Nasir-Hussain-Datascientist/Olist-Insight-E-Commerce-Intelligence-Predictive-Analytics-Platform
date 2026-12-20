# Business Insights & Recommendations

Headline (SQL q01): **98,199** valid orders, **R$13,494,401** revenue, AOV **R$137**, late-delivery rate **6.8%**, avg review **4.12**. Every recommendation below cites its evidence. **No financial savings are quantified: the data contain no cost, margin, campaign-response or seller-contract information.** All findings are associations from 2016-2018 data.

## Key discoveries
1. **Late delivery is the clearest satisfaction lever.** Late orders: 2.27 stars and 62% 1-2 star reviews vs 4.29 and 9% on time (SQL q43).
2. **Delay is episodic, not constant.** Typical monthly late rate ~4.3%, but Feb-Mar 2018 averaged 16.5% (Nov 2017 also elevated) - a systemic carrier/capacity event. This is also why purchase-time prediction fails out-of-time.
3. **Regional gap.** Slowest large states by delivery: AL (24 d, 21% late), PA (24 d, 11% late), MA (22 d, 18% late), SE (22 d, 15% late); RJ: 12.1% late, review rank 17 of 23; BA: 12.2% late, review rank 18 of 23 (SQL q55). Distance matters: delivery rises from 6 d (<100 km) to 21 d (2000 km+), late rate 4.5% -> 12.1%.
4. **Revenue and sellers are concentrated.** Top 10% of sellers = **67.5%** of revenue; top 10% of customers = **41.1%**; SP alone = 38.3%; 18 of 74 categories make 80% of revenue.
5. **Retention is structurally low.** Only 3.0% of customers repurchase (5.6% of revenue); month-1 cohort return <1%.
6. **Multi-seller orders have poor reviews despite few late flags**: 2.87 vs 4.17 stars, late 1.0% vs 6.9%. Hypothesis (untested): orders are marked delivered on first-parcel arrival, so partial delivery is invisible to the late metric. Consistent with the "incomplete delivery" complaint theme.
7. **Weak categories by customer experience** (>=500 orders): highest low-review share - office_furniture (22%), unknown (17%), bed_bath_table (16%); among high-volume categories (>=5,000 orders): bed_bath_table (16%, freight 20% of price), furniture_decor (15%, freight 24% of price), computers_accessories (14%, freight 16% of price).
8. **Seller operational weakness.** Among sellers with >=50 delivered orders the worst late rates reach 30% (top-5: 54965bbe 30%, beadbee3 23%, a49928bc 22%, 712e6ed8 21%, 06a2c3af 19%); the worst also have the slowest hand-over to carrier (up to 15 days).
9. **Freight burden**: freight is 16.6% of revenue overall and rises with basket size (SQL q06) and in remote states.
10. **Demand baseline is flat in 2018.** No tested method (incl. ETS and ML) beats "last week" (MAPE ~13%); the 8-week projection is ~1,852 orders/week (80% interval 1,648-2,239 for week 1; wider later) - unvalidated and not a current-market forecast.

## Recommendations register
| # | Recommendation | Supporting finding | How to measure (no benefit estimated) |
|---|---|---|---|
| R1 | Proactive status alerts and re-promise for in-transit orders scored high-risk by Model A2 (threshold tuned to cheap actions) | A2 test ROC-AUC 0.83, top-10% capture 56%; late orders rate 2.27 stars | A/B test; track low-review rate of alerted vs control orders |
| R2 | Fix "not received/still waiting": tracking visibility, auto-escalation when no scan after N days | Top complaint theme (29% of negative text reviews) | complaint-theme share, refund rate |
| R3 | Put sellers above a late-rate/handover-time threshold on an improvement plan; define seller SLAs (key-account reviews for the top decile) | Finding 8 and 4 | seller late rate, days to carrier |
| R4 | Regional logistics review for AL, MA, BA, RJ, PA (carrier mix, regional hubs, realistic promises) | Findings 3; q38, q55 | late %, delivery days, review rank per state |
| R5 | Set state/route-specific promise buffers instead of uniform optimism; monitor promise tightness | A1 drift (promise window shrank ~25 -> ~18 d, short promises most missed) | late rate vs promise slack |
| R6 | Investigate multi-seller fulfilment (partial deliveries, per-parcel tracking, delivery definition) | Finding 6 | review score of multi-seller orders; incomplete-delivery theme share |
| R7 | Category quality programme for high-volume weak categories (bed_bath_table, furniture_decor, office_furniture): packaging/assembly info, seller audits | Finding 7 | low-review share by category |
| R8 | Retention pilots: 2nd-purchase journey for **active** one-time buyers; win-back for **inactive high-spend** buyers, always with a holdout group | Segments below; finding 5 | repeat rate, incremental revenue vs holdout |
| R9 | Rebase operational planning on the 2018 level (~flat); do not assume 2017 growth; keep contingency capacity for promotional peaks (Nov-2017 spike) | Finding 10, EDA 1 | weekly forecast bias, MAPE |
| R10 | Data & measurement improvements: capture partial-delivery events, true carrier scans, cost/margin, longer history to enable seasonality and churn definitions | Limitations | coverage of new fields |

### Segment actions (from customer segmentation)
| segment | customer_pct | revenue_pct | strategy |
|---|---|---|---|
| Inactive high-spend one-time buyers (C2) | 39.8 | 67.0 | Priority win-back: personalised offers on previously bought categories, test with a holdout group to measure incremental effect. |
| Active mid-spend one-time buyers (C3) | 18.6 | 15.2 | Second-purchase nudge within 30-60 days (category-relevant recommendations, free-shipping threshold); request review. |
| Inactive low-spend one-time buyers (C1) | 38.6 | 12.2 | Low-cost reactivation only; deprioritise paid media; monitor but do not discount heavily. |
| Repeat buyers | 3.0 | 5.6 | Loyalty programme, early access and replenishment reminders; split inactive repeat buyers into a win-back track. Protect service quality (they are the most valuable relationship). |

## What cannot be concluded
Causality; financial impact; current-market behaviour; churn; seasonality beyond the Nov-2017 observation; sentiment accuracy beyond agreement with star ratings.
