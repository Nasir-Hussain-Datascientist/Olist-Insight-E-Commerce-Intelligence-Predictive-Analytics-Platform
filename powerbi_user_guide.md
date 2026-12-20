# Power BI User Guide (business users)

**Status:** the dashboards are specified and fully supported by data/DAX/Power Query in `dashboards/powerbi/`, but the `.pbix` must be assembled by a BI developer (see `dashboards/powerbi/IMPLEMENTATION_GUIDE.md`). No PBIX has been produced or verified.

## How to read the six pages (once built)
| Page | Use it to... | Watch out for |
|---|---|---|
| 1 Executive Overview | Track revenue, orders, AOV, late rate, rating | 2016 and Sep-Oct 2018 are sparse months |
| 2 Sales & Product | Find leading categories, payment mix, regions | Category revenue is item-level |
| 3 Customer Intelligence | See segments, repeat rate, cohorts | "Inactive" is not "churned" |
| 4 Seller & Logistics | Spot slow sellers and regions | Small sellers have noisy rates (use >=30-50 orders) |
| 5 Predictive Analytics | Review delivery-risk scores and forecasts | Models are weak/unvalidated for current use; projection is illustrative |
| 6 Customer Experience | Understand ratings and complaint themes | Text covers ~41% of reviews; sentiment validated only against stars |

## Slicers & drill-through
Use the Year/Quarter/Month, State and Category slicers (synced). Right-click a month/category/seller -> **Drill through** for detail pages. Hover for tooltips.

## Definitions
Revenue = item price on non-cancelled orders. Late = delivered after the promised date. Low review = 1-2 stars. All measures: `dashboards/powerbi/measures.dax`.
