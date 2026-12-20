# Exploratory Data Analysis Report

Source: warehouse query outputs (`reports/tables/sql/`). Revenue = item price on non-cancelled/unavailable orders. Headline: **98,199** valid orders, **R$13,494,401** revenue, AOV **R$137**, late-delivery rate **6.78%**, average review **4.12**. Data span 2016-09 to 2018-10 (continuous trading only Jan 2017 - Aug 2018). All findings are descriptive associations on historical data (2016-2018) and do not establish causation or reflect current market conditions.

## 1. Revenue and order volume trend
![Revenue and order volume trend](../reports/figures/01_monthly_revenue_orders.png)

**What the chart shows.** Monthly revenue (bars) and order count (line) for the 20 months with continuous trading history (2016 and Sep-Oct 2018 are sparse and excluded).

**Why the metric matters.** Revenue trend is the top-line health indicator and sets the baseline for capacity planning.

**What the data reveals.** Orders grew from 787 (Jan 2017) to a peak of 7,421; November 2017 stands out at 7,421 orders (R$1,003,862). Over the last 6 months of history monthly orders ranged 6,145-7,168, i.e. growth plateaued in 2018 rather than continuing the 2017 trajectory. AOV is stable around R$139.

**What management should do.** Treat 2018 volumes as the planning baseline; growth must come from retention/AOV, not volume momentum. Pre-plan capacity for the November promotional peak.

## 2. Category revenue concentration
![Category revenue concentration](../reports/figures/02_category_pareto.png)

**What the chart shows.** Revenue by category with cumulative share label (Pareto).

**Why the metric matters.** Shows where the revenue base sits and how exposed it is to a few categories.

**What the data reveals.** health_beauty leads with 9.3% of revenue; 18 of 74 categories deliver 80% of revenue. Top-3: health_beauty, watches_gifts, bed_bath_table (25.9% combined).

**What management should do.** Focus merchandising/seller-acquisition investment on the head categories; review the long tail for rationalisation vs. niche value.

## 3. Payment behaviour
![Payment behaviour](../reports/figures/03_payment_behaviour.png)

**What the chart shows.** Payment-value share by method and the instalment distribution for card payments.

**Why the metric matters.** Payment mix drives financing cost, fraud exposure and conversion (instalments are a major Brazilian affordability tool).

**What the data reveals.** Credit card accounts for 78.5% of payment value, boleto 18.0%. Only 33.1% of card payments are single-instalment; the rest are spread over multiple instalments.

**What management should do.** Keep instalment options prominent at checkout; ensure boleto flows (slower settlement) do not delay order approval.

## 4. Geographic revenue concentration
![Geographic revenue concentration](../reports/figures/04_state_revenue.png)

**What the chart shows.** Share of revenue by customer state.

**Why the metric matters.** Geographic concentration determines logistics network design.

**What the data reveals.** SP alone generates 38.3% of revenue; the top-3 states (SP, RJ, MG) generate 63.4%.

**What management should do.** Anchor fulfilment capacity in the south-east; explore regional hubs only where volume justifies it.

## 5. Delivery time by state
![Delivery time by state](../reports/figures/05_delivery_by_state.png)

**What the chart shows.** Actual average delivery days (bars) against the average promised days (dots) per state with >=200 delivered orders.

**Why the metric matters.** Delivery time is the most controllable driver of customer experience.

**What the data reveals.** Slowest: MA (22d, late 17.5%), PA (24d, late 11.2%), AL (24d, late 21.4%). Fastest: SP (9d), MG (12d), PR (12d). Promises are generally set well above actual times in most states (national late rate 6.8%).

**What management should do.** Prioritise carrier/hub improvements for the slowest states and set state-specific promise buffers where late rates are highest.

## 6. Lateness vs customer rating
![Lateness vs customer rating](../reports/figures/06_review_vs_lateness.png)

**What the chart shows.** Average review score by how late the order arrived relative to the promised date.

**Why the metric matters.** Quantifies how much missed promises cost in customer satisfaction.

**What the data reveals.** On-time orders average 4.29 stars (9.3% low reviews); orders 15+ days late average 1.72 (78.3% low). Late orders have 62.4% 1-2 star reviews vs 9.3% on time. This is an association; other factors (product issues) correlate with lateness.

**What management should do.** Protect the promise: proactive delay notifications and conservative estimates for high-risk routes (see delivery-risk model).

## 7. Review score distribution
![Review score distribution](../reports/figures/07_review_distribution.png)

**What the chart shows.** Share of reviewed orders per star rating (latest review per order).

**Why the metric matters.** Shows polarisation of satisfaction.

**What the data reveals.** 57.8% give 5 stars, 14.7% give 1-2 stars; the 'bathtub' shape (many 5s, a notable 1s tail) means averages hide a dissatisfied minority.

**What management should do.** Manage the 1-2 star tail (root-cause on late/missing items) rather than the average.

## 8. Distance effect on logistics
![Distance effect on logistics](../reports/figures/08_distance_effect.png)

**What the chart shows.** Average delivery days (bars) and late % (line) by great-circle distance between seller and customer zip centroids.

**Why the metric matters.** Separates structural geography from carrier performance.

**What the data reveals.** Delivery time rises from 6.5 days (<100km) to 21.2 days (2000km+); late rate rises from 4.5% to 12.1%, and freight from R$13 to R$40.

**What management should do.** Encourage regional seller onboarding near high-demand states; distance is a core predictor of delay risk.

## 9. Cohort retention
![Cohort retention](../reports/figures/09_cohort_retention.png)

**What the chart shows.** Percentage of each monthly acquisition cohort that purchases again k months later.

**Why the metric matters.** Retention is the cheapest growth lever; this shows whether the marketplace builds repeat habits.

**What the data reveals.** Month-1 return averages only 0.48% and later months stay below ~1%; overall only 3.0% of customers ever order twice in this data.

**What management should do.** The marketplace is acquisition-led. Pilot post-purchase retention programmes (e.g. 30-day re-engagement) and measure uplift via A/B tests; do not assume financial benefit.

## 10. Purchase timing
![Purchase timing](../reports/figures/10_purchase_timing.png)

**What the chart shows.** Orders per hour of day and weekday.

**Why the metric matters.** Informs campaign timing and customer-service staffing.

**What the data reveals.** Order intake peaks around 16:00 and is weakest on Saturday; Monday is the busiest day.

**What management should do.** Schedule promotions/e-mails ahead of the daytime peak; staff support for Mon-Tue demand.

## 11. Freight burden
![Freight burden](../reports/figures/11_freight_burden.png)

**What the chart shows.** Freight cost as a percentage of item revenue by customer state.

**Why the metric matters.** High freight burden depresses conversion and satisfaction in remote regions.

**What the data reveals.** Freight averages R$23 per order nationally (16.6% of revenue). It ranges from 13.8% (SP) to 28.6% (RR).

**What management should do.** Test regional free-shipping thresholds or consolidated shipping in high-burden states; quantify impact via experiment before committing.

## 12. Seller concentration
![Seller concentration](../reports/figures/12_seller_concentration.png)

**What the chart shows.** Share of marketplace revenue by seller decile.

**Why the metric matters.** Dependence on few sellers is a supply-chain and continuity risk.

**What the data reveals.** The top decile of sellers (306 sellers) generates 67.5% of revenue; the bottom five deciles together 3.2%.

**What management should do.** Run a key-account programme for top sellers (SLAs, quality reviews); treat their on-time performance as a priority risk.
