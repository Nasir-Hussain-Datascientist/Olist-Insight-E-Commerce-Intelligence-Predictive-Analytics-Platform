# Deployment Guide

## A. Local / analyst workstation (as delivered)
Run `python run_pipeline.py`; open `data/warehouse/olist_dw.sqlite` with any SQLite client; follow `dashboards/powerbi/IMPLEMENTATION_GUIDE.md` to build the report.

## B. PostgreSQL warehouse (recommended for production; NOT executed in this project)
1. `createdb olist_dw`; set `PG*` variables from `.env.example`.
2. Adapt `sql/ddl/01_schema.sql`: `REAL` money -> `NUMERIC(12,2)`, timestamp text -> `TIMESTAMP`, drop `PRAGMA`.
3. Load processed CSVs (`data/processed/*.csv`) in dependency order with `\copy` (Dim* then Fact*), then `ANALYZE`.
4. Port queries: `strftime('%H',x)` -> `EXTRACT(HOUR FROM x)`, `julianday(a)-julianday(b)` -> `EXTRACT(EPOCH FROM a-b)/86400`, `substr` -> `substring`, haversine uses `asin/sqrt/power/radians` (native). Re-run `sql/validation/*.sql`.
5. Power BI: replace CSV sources with the PostgreSQL connector (Import mode) keeping table/column names.

## C. Scheduling
Nightly: `python run_pipeline.py --from-stage etl` (raw refresh -> warehouse -> models). Retrain models monthly; re-evaluate drift (see model cards: the promise-policy shift in 2018 materially degraded purchase-time prediction).

## D. Security & governance
No credentials in the repo (`.env` ignored; test scans for secrets). The dataset is anonymised; `customer_unique_id`, `seller_id` are hashed IDs, review text is excluded from the Power BI export. Restrict access to row-level data; publish aggregates to wider audiences.

## E. Monitoring
Track: data-quality failure rates per run, late-rate drift, model PR-AUC on the latest 4 weeks, forecast bias. Alert if purchase/handover model PR-AUC falls below 2x base rate.
