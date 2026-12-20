# Power BI Implementation Guide

> **STATUS: Power BI Desktop is not available in the build environment, so NO `.pbix` file was created or verified.** This package contains everything required to build it: 20 BI-ready CSV tables (`data/`), 20 Power Query scripts (`power_query/`), 60+ DAX measures (`measures.dax`), relationship specification (`model_relationships.md`) and independently computed reference values (`BI_Reference_Values.csv`). DAX/M syntax was written by hand and not executed in Desktop.

## 1. Build steps (about 2-3 hours)
1. Power BI Desktop -> **Transform data -> New parameter** `DataFolder` (Text) = full path of `dashboards/powerbi/data\` (with trailing backslash).
2. For each file in `power_query/*.pq`: **New source -> Blank query -> Advanced editor**, paste the script, rename the query to the file name (no extension).
3. Close & apply. Mark `DimDate[full_date]` as the date table; sort `month_name` by `month`, `day_name` by `day_of_week`.
4. Create relationships exactly as in `model_relationships.md` (3 inactive date relationships).
5. Create an empty table `_Measures` (Enter data) and paste measures from `measures.dax` (one per measure).
6. Build pages below. Apply a consistent theme; place a text box with `[Data Coverage Note]` on every page.
7. **Validate**: put each measure in a card and compare to the reference table below (tolerance 0.01).

## 2. Reference values (computed in SQL, independent of DAX)
| measure | expected_value |
|---|---|
| Total Revenue | 13,494,400.7400 |
| Total Freight | 2,241,126.2900 |
| Total Orders | 98,199.0000 |
| Average Order Value | 137.4189 |
| Unique Customers | 94,983.0000 |
| Delivered Orders | 96,478.0000 |
| Valid Delivered Orders | 96,282.0000 |
| Late Delivery Rate | 0.0678 |
| Avg Delivery Days | 12.5685 |
| Avg Review Score | 4.1164 |
| Low Review Rate | 0.1387 |
| Item Revenue | 13,494,400.7400 |
| Payment Value (revenue orders) | 15,738,221.9500 |
| Repeat Customer Rate | 0.0304 |

## 3. Report pages
Global: slicers (synced) - Year/Quarter/Month (DimDate), Customer state (DimCustomers), Product category (DimProducts). Navigation: page navigator + 6 buttons. Cross-filter default; edit interactions so KPI cards ignore the forecast visuals.

### Page 1 - Executive Overview
Cards: [Total Revenue], [Total Orders], [Average Order Value], [Average Freight per Order], [Delivered Orders], [Late Delivery Rate], [Avg Review Score]. Line: DimDate[year_month] x [Total Revenue] (+ [Revenue Rolling 3M]). Column: orders by month. Tooltip page: revenue, orders, AOV, MoM %, late rate for hovered month. Drill-through target: **Month detail**.
### Page 2 - Sales & Product Performance
Bar: DimProducts[category_en] x [Item Revenue] (Top N 15) with [Revenue Share of Total]; table: product_id, category, [Items Sold], [Item Revenue]; line: monthly [Total Orders]; donut: FactPayments[payment_type] x [Payment Value Share]; filled map / bar by DimCustomers[state] x [Total Revenue]. Drill-through: **Category detail** (price band, reviews, freight %). Use `[Item Revenue]` (not order revenue) with category/seller dimensions.
### Page 3 - Customer Intelligence
Segment donut/bar: BI_CustomerSegments[segment] x [Segment Customers], [Segment Revenue Share]; matrix R x M quintile heatmap with [Segment Customers]; cards [Repeat Customer Rate], [Inactive >180d %], [Avg Recency Days]; cohort matrix: build from SQL output `reports/tables/sql/q31_cohort_retention.csv` (import as table `Cohorts`; rows cohort, columns months_since_first, value retention_pct, conditional formatting); map of customers by DimGeography latitude/longitude (bubble). Table `BI_SegmentProfiles` for strategies. Caption: *inactive != churned*.
### Page 4 - Seller & Logistics Performance
Scatter: BI_SellerPerformance[orders] x [late_rate], size revenue; table of sellers (conditional formatting on late_rate); cards [Avg Delivery Days], [Avg Days to Carrier], [Late Delivery Rate]; bar by DimCustomers[state] x [Avg Delivery Days] with [Avg Promised Days]; freight analysis: [Freight % of Revenue] by state; map shading by late rate. Drill-through: **Seller detail**.
### Page 5 - Predictive Analytics
Slicer: BI_DeliveryPredictions[prediction_point] (**must be single-select**). Visuals: risk-band counts ([Flagged Orders], [Predicted High-Risk Orders]); [Realised Precision], [Realised Recall]; table BI_ModelMetrics filtered to the chosen task; forecast line chart on BI_Forecast[week]: [Forecast Actual], [Forecast Backtest], [Forecast Projection] with error band from [Forecast Lower 95]/[Forecast Upper 95]; slicer `target` (orders/revenue, single-select). Add a visible warning: *projection is unvalidated and beyond the dataset end*.
### Page 6 - Customer Experience
Column: review score distribution; line: monthly [Avg Review Score] and [Low Review Rate]; donut: BI_ReviewSentiment[lex_label]; bar: BI_ReviewThemes (kind = complaint) x pct_in_group; table BI_SentimentByScore; scatter late days vs review via FactOrders. Note: text sentiment covers ~41% of reviews.

## 4. Interactivity checklist
Slicers synced across pages; 3 drill-through pages (Month, Category, Seller) with back buttons; 2 report-page tooltips; bookmarks for "Predictive: purchase vs handover"; role-playing date via `USERELATIONSHIP` (see `Delivered Revenue by Delivery Date`).

## 5. Known limitations
No PBIX verification; cohort heatmap requires importing the SQL result; `BI_DeliveryPredictions` has two rows per order (one per prediction point) - always filter; geographic visuals use zip-prefix centroids; data are 2016-2018.
