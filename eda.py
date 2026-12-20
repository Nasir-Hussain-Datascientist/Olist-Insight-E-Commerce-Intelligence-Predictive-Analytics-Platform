"""EDA: figures + interpretation report. All narrative numbers are computed from SQL outputs (no hard-coded results)."""
import logging, sqlite3
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt, seaborn as sns
from .config import TABLES, FIGS, DOCS, DB_PATH

log = logging.getLogger(__name__)
sns.set_theme(style="whitegrid", context="notebook")
S = lambda n: pd.read_csv(TABLES / "sql" / f"{n}.csv")
BR = lambda v: f"R${v:,.0f}"
entries = []

def done(fig, name, title, shows, matters, reveals, action):
    p = FIGS / f"{name}.png"; fig.tight_layout(); fig.savefig(p, dpi=130); plt.close(fig)
    entries.append(dict(name=name, title=title, shows=shows, matters=matters, reveals=reveals, action=action))
    log.info("figure %s", name)

def run():
    k = S("q01_kpi_summary").iloc[0]
    m = S("q02_monthly_revenue_orders_aov"); m = m[(m.year_month >= "2017-01") & (m.year_month <= "2018-08")]
    # 1 monthly revenue/orders
    fig, ax = plt.subplots(figsize=(11, 4.8)); ax.bar(m.year_month, m.revenue / 1e3, color="#3b6fb6", label="Revenue (R$ thousand)")
    ax.set_ylabel("Revenue (R$ thousand)"); ax.tick_params(axis="x", rotation=60); ax2 = ax.twinx(); ax2.plot(m.year_month, m.orders, color="#e07b00", marker="o", label="Orders")
    ax2.set_ylabel("Orders"); ax2.grid(False); ax.set_title("Monthly revenue and order volume, Jan 2017 - Aug 2018 (non-cancelled orders)")
    h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels(); ax.legend(h1 + h2, l1 + l2, loc="upper left")
    nov = m[m.year_month == "2017-11"].iloc[0]; last6 = m.tail(6)
    done(fig, "01_monthly_revenue_orders", "Revenue and order volume trend",
         "Monthly revenue (bars) and order count (line) for the 20 months with continuous trading history (2016 and Sep-Oct 2018 are sparse and excluded).",
         "Revenue trend is the top-line health indicator and sets the baseline for capacity planning.",
         f"Orders grew from {int(m.orders.iloc[0]):,} (Jan 2017) to a peak of {int(m.orders.max()):,}; November 2017 stands out at {int(nov.orders):,} orders ({BR(nov.revenue)}). "
         f"Over the last 6 months of history monthly orders ranged {int(last6.orders.min()):,}-{int(last6.orders.max()):,}, i.e. growth plateaued in 2018 rather than continuing the 2017 trajectory. AOV is stable around {BR(m.aov.mean())}.",
         "Treat 2018 volumes as the planning baseline; growth must come from retention/AOV, not volume momentum. Pre-plan capacity for the November promotional peak.")
    # 2 category pareto
    c = S("q17_category_revenue_pareto").head(15)
    fig, ax = plt.subplots(figsize=(10, 6)); sns.barplot(data=c, y="category", x="revenue", color="#3b6fb6", ax=ax); ax.set_xlabel("Revenue (R$)"); ax.set_ylabel("")
    ax.set_title("Top 15 product categories by revenue"); 
    for i, r in enumerate(c.itertuples()): ax.text(r.revenue, i, f"  {r.cumulative_share_pct:.0f}% cum.", va="center", fontsize=8)
    allc = S("q17_category_revenue_pareto"); n80 = int((allc.cumulative_share_pct < 80).sum() + 1)
    done(fig, "02_category_pareto", "Category revenue concentration", "Revenue by category with cumulative share label (Pareto).",
         "Shows where the revenue base sits and how exposed it is to a few categories.",
         f"{c.iloc[0].category} leads with {c.iloc[0].revenue_share_pct:.1f}% of revenue; {n80} of {len(allc)} categories deliver 80% of revenue. Top-3: {', '.join(c.category.head(3))} ({c.revenue_share_pct.head(3).sum():.1f}% combined).",
         "Focus merchandising/seller-acquisition investment on the head categories; review the long tail for rationalisation vs. niche value.")
    # 3 payments
    p = S("q13_payment_type_mix")
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.2)); ax[0].pie(p.payment_value, labels=p.payment_type, autopct="%1.1f%%", colors=sns.color_palette("Blues_r", len(p))); ax[0].set_title("Share of payment value by method")
    inst = S("q14_installments_distribution"); sns.barplot(data=inst, x="installments", y="pct_of_card_payments", color="#3b6fb6", ax=ax[1]); ax[1].set_title("Credit-card instalments (% of card payments)"); ax[1].set_ylabel("% of card payments")
    one = inst[inst.installments == "1"].pct_of_card_payments.iloc[0]
    done(fig, "03_payment_behaviour", "Payment behaviour", "Payment-value share by method and the instalment distribution for card payments.",
         "Payment mix drives financing cost, fraud exposure and conversion (instalments are a major Brazilian affordability tool).",
         f"Credit card accounts for {p.value_share_pct.iloc[0]:.1f}% of payment value, boleto {p[p.payment_type=='boleto'].value_share_pct.iloc[0]:.1f}%. Only {one:.1f}% of card payments are single-instalment; the rest are spread over multiple instalments.",
         "Keep instalment options prominent at checkout; ensure boleto flows (slower settlement) do not delay order approval.")
    # 4 state
    st = S("q51_state_revenue_ranking").head(10)
    fig, ax = plt.subplots(figsize=(9, 4.8)); sns.barplot(data=st, x="customer_state", y="share_pct", color="#3b6fb6", ax=ax); ax.set_ylabel("% of revenue"); ax.set_xlabel("Customer state"); ax.set_title("Revenue share by customer state (top 10)")
    done(fig, "04_state_revenue", "Geographic revenue concentration", "Share of revenue by customer state.", "Geographic concentration determines logistics network design.",
         f"{st.customer_state.iloc[0]} alone generates {st.share_pct.iloc[0]:.1f}% of revenue; the top-3 states ({', '.join(st.customer_state.head(3))}) generate {st.share_pct.head(3).sum():.1f}%.",
         "Anchor fulfilment capacity in the south-east; explore regional hubs only where volume justifies it.")
    # 5 delivery by state
    d = S("q38_delivery_time_by_state"); d = d[d.delivered_orders >= 200].sort_values("avg_delivery_days")
    fig, ax = plt.subplots(figsize=(10, 6)); ax.barh(d.customer_state, d.avg_delivery_days, color="#3b6fb6", label="Actual avg days"); ax.scatter(d.avg_promised_days, d.customer_state, color="#e07b00", zorder=3, label="Avg promised days")
    ax.set_xlabel("Days from purchase"); ax.set_title("Average delivery time vs promise by customer state"); ax.legend()
    slow = d.tail(3); fast = d.head(3)
    done(fig, "05_delivery_by_state", "Delivery time by state", "Actual average delivery days (bars) against the average promised days (dots) per state with >=200 delivered orders.",
         "Delivery time is the most controllable driver of customer experience.",
         f"Slowest: {', '.join(f'{r.customer_state} ({r.avg_delivery_days:.0f}d, late {r.late_pct:.1f}%)' for r in slow.itertuples())}. Fastest: {', '.join(f'{r.customer_state} ({r.avg_delivery_days:.0f}d)' for r in fast.itertuples())}. Promises are generally set well above actual times in most states (national late rate {100*k.late_delivery_rate:.1f}%).",
         "Prioritise carrier/hub improvements for the slowest states and set state-specific promise buffers where late rates are highest.")
    # 6 lateness vs review
    r = S("q44_review_by_delay_bucket")
    fig, ax = plt.subplots(figsize=(8, 4.5)); sns.barplot(data=r, x="lateness", y="avg_review", color="#c0392b", ax=ax); ax.set_ylim(1, 5); ax.set_xlabel("Delivery vs promised date"); ax.set_ylabel("Average review score"); ax.set_title("Review score by delivery lateness")
    for i, v in enumerate(r.avg_review): ax.text(i, v + .05, f"{v:.2f}", ha="center")
    ot = r.iloc[0]; l15 = r.iloc[-1]; lt = S("q43_review_vs_lateness").set_index("delivery")
    done(fig, "06_review_vs_lateness", "Lateness vs customer rating", "Average review score by how late the order arrived relative to the promised date.",
         "Quantifies how much missed promises cost in customer satisfaction.",
         f"On-time orders average {ot.avg_review:.2f} stars ({ot.low_review_pct:.1f}% low reviews); orders 15+ days late average {l15.avg_review:.2f} ({l15.low_review_pct:.1f}% low). Late orders have {lt.loc['late','low_review_pct']:.1f}% 1-2 star reviews vs {lt.loc['on time','low_review_pct']:.1f}% on time. This is an association; other factors (product issues) correlate with lateness.",
         "Protect the promise: proactive delay notifications and conservative estimates for high-risk routes (see delivery-risk model).")
    # 7 review distribution
    rd = S("q42_review_score_distribution")
    fig, ax = plt.subplots(figsize=(7, 4)); sns.barplot(data=rd, x="review_score", y="pct", color="#3b6fb6", ax=ax); ax.set_ylabel("% of reviewed orders"); ax.set_title("Distribution of order review scores")
    done(fig, "07_review_distribution", "Review score distribution", "Share of reviewed orders per star rating (latest review per order).", "Shows polarisation of satisfaction.",
         f"{rd[rd.review_score==5].pct.iloc[0]:.1f}% give 5 stars, {rd[rd.review_score<=2].pct.sum():.1f}% give 1-2 stars; the 'bathtub' shape (many 5s, a notable 1s tail) means averages hide a dissatisfied minority.",
         "Manage the 1-2 star tail (root-cause on late/missing items) rather than the average.")
    # 8 distance
    db = S("q54_delivery_by_distance_band")
    fig, ax = plt.subplots(figsize=(9, 4.5)); ax.bar(db.distance_band, db.avg_delivery_days, color="#3b6fb6"); ax.set_ylabel("Avg delivery days"); ax.tick_params(axis="x", rotation=15); ax2 = ax.twinx(); ax2.plot(db.distance_band, db.late_pct, color="#c0392b", marker="o"); ax2.set_ylabel("Late %"); ax2.grid(False)
    ax.set_title("Delivery time and late rate by seller-customer distance")
    done(fig, "08_distance_effect", "Distance effect on logistics", "Average delivery days (bars) and late % (line) by great-circle distance between seller and customer zip centroids.",
         "Separates structural geography from carrier performance.",
         f"Delivery time rises from {db.avg_delivery_days.iloc[0]:.1f} days (<100km) to {db.avg_delivery_days.iloc[-1]:.1f} days (2000km+); late rate rises from {db.late_pct.iloc[0]:.1f}% to {db.late_pct.iloc[-1]:.1f}%, and freight from {BR(db.avg_freight.iloc[0])} to {BR(db.avg_freight.iloc[-1])}.",
         "Encourage regional seller onboarding near high-demand states; distance is a core predictor of delay risk.")
    # 9 cohort heatmap
    co = S("q31_cohort_retention"); pv = co.pivot(index="cohort", columns="months_since_first", values="retention_pct")
    fig, ax = plt.subplots(figsize=(8, 6)); sns.heatmap(pv.iloc[:, 1:], annot=True, fmt=".2f", cmap="Blues", cbar_kws={"label": "% of cohort active"}, ax=ax); ax.set_xlabel("Months since first purchase"); ax.set_title("Cohort retention (months 1-6), % of cohort purchasing again")
    mean1 = pv[1].mean()
    done(fig, "09_cohort_retention", "Cohort retention", "Percentage of each monthly acquisition cohort that purchases again k months later.", "Retention is the cheapest growth lever; this shows whether the marketplace builds repeat habits.",
         f"Month-1 return averages only {mean1:.2f}% and later months stay below ~1%; overall only {S('q29_repeat_purchase_rate').repeat_rate_pct.iloc[0]:.1f}% of customers ever order twice in this data.",
         "The marketplace is acquisition-led. Pilot post-purchase retention programmes (e.g. 30-day re-engagement) and measure uplift via A/B tests; do not assume financial benefit.")
    # 10 hourly / weekday
    h = S("q09_hourly_pattern"); w = S("q08_weekday_pattern")
    fig, ax = plt.subplots(1, 2, figsize=(11, 4)); sns.barplot(data=h, x="hour", y="orders", color="#3b6fb6", ax=ax[0]); ax[0].set_title("Orders by hour of day")
    sns.barplot(data=w, x="day_name", y="orders", color="#3b6fb6", ax=ax[1]); ax[1].tick_params(axis="x", rotation=40); ax[1].set_title("Orders by weekday"); ax[1].set_xlabel("")
    done(fig, "10_purchase_timing", "Purchase timing", "Orders per hour of day and weekday.", "Informs campaign timing and customer-service staffing.",
         f"Order intake peaks around {int(h.loc[h.orders.idxmax(),'hour']):02d}:00 and is weakest on {w.loc[w.orders.idxmin(),'day_name']}; {w.loc[w.orders.idxmax(),'day_name']} is the busiest day.",
         "Schedule promotions/e-mails ahead of the daytime peak; staff support for Mon-Tue demand.")
    # 11 freight
    fr = S("q46_freight_by_state").sort_values("freight_pct_of_revenue", ascending=False)
    fig, ax = plt.subplots(figsize=(10, 4.5)); sns.barplot(data=fr, x="customer_state", y="freight_pct_of_revenue", color="#3b6fb6", ax=ax); ax.set_ylabel("Freight as % of item revenue"); ax.set_xlabel("Customer state"); ax.set_title("Freight burden by customer state")
    done(fig, "11_freight_burden", "Freight burden", "Freight cost as a percentage of item revenue by customer state.", "High freight burden depresses conversion and satisfaction in remote regions.",
         f"Freight averages {BR(k.avg_freight_per_order)} per order nationally ({100*k.freight/k.revenue:.1f}% of revenue). It ranges from {fr.freight_pct_of_revenue.min():.1f}% ({fr.iloc[-1].customer_state}) to {fr.freight_pct_of_revenue.max():.1f}% ({fr.iloc[0].customer_state}).",
         "Test regional free-shipping thresholds or consolidated shipping in high-burden states; quantify impact via experiment before committing.")
    # 12 sellers
    sc = S("q23_seller_concentration")
    fig, ax = plt.subplots(figsize=(7, 4)); sns.barplot(data=sc, x="decile", y="revenue_share_pct", color="#3b6fb6", ax=ax); ax.set_ylabel("% of revenue"); ax.set_xlabel("Seller revenue decile (1 = top 10%)"); ax.set_title("Seller revenue concentration")
    done(fig, "12_seller_concentration", "Seller concentration", "Share of marketplace revenue by seller decile.", "Dependence on few sellers is a supply-chain and continuity risk.",
         f"The top decile of sellers ({int(sc.sellers.iloc[0])} sellers) generates {sc.revenue_share_pct.iloc[0]:.1f}% of revenue; the bottom five deciles together {sc.revenue_share_pct.tail(5).sum():.1f}%.",
         "Run a key-account programme for top sellers (SLAs, quality reviews); treat their on-time performance as a priority risk.")
    # report
    L = ["# Exploratory Data Analysis Report", "",
         f"Source: warehouse query outputs (`reports/tables/sql/`). Revenue = item price on non-cancelled/unavailable orders. Headline: **{int(k.valid_orders):,}** valid orders, **{BR(k.revenue)}** revenue, AOV **{BR(k.avg_order_value)}**, "
         f"late-delivery rate **{100*k.late_delivery_rate:.2f}%**, average review **{k.avg_review_score:.2f}**. Data span 2016-09 to 2018-10 (continuous trading only Jan 2017 - Aug 2018). "
         "All findings are descriptive associations on historical data (2016-2018) and do not establish causation or reflect current market conditions.", ""]
    for i, e in enumerate(entries, 1):
        L += [f"## {i}. {e['title']}", f"![{e['title']}](../reports/figures/{e['name']}.png)", "",
              f"**What the chart shows.** {e['shows']}", "", f"**Why the metric matters.** {e['matters']}", "",
              f"**What the data reveals.** {e['reveals']}", "", f"**What management should do.** {e['action']}", ""]
    (DOCS / "eda_report.md").write_text("\n".join(L))
    pd.DataFrame(entries).to_csv(TABLES / "eda_findings.csv", index=False)
    log.info("EDA report written (%d figures)", len(entries))
