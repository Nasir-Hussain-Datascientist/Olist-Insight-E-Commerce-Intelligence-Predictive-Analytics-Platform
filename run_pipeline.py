"""End-to-end pipeline: raw CSV -> warehouse -> analytics -> models -> BI package -> docs -> tests -> final report.
Usage: python run_pipeline.py [--skip-ml] [--from-stage NAME] [--to-stage NAME] [--skip-tests]"""
import argparse, sys, time, traceback
import pandas as pd
from src.logging_setup import setup
from src.config import TABLES

log = setup()
def s_ingest(): from src.ingest import build_manifest; build_manifest()
def s_quality(): from src.ingest import load_raw; from src.quality import run_checks; run_checks(load_raw())
def s_etl(): from src.ingest import load_raw; from src.etl import transform, load_warehouse; load_warehouse(transform(load_raw()))
def s_sql(): from src.sql_runner import run_all, run_validations; r = run_all(); assert (r.status == "OK").all(), r[r.status != "OK"]; v = run_validations(); assert (v.status == "PASS").all(), v
def s_eda(): from src.eda import run; run()
def s_customer(): from src.customer import run; run()
def s_delivery(): from src.ml_delivery import run; run("purchase"); run("handover")
def s_satisfaction(): from src.ml_satisfaction import run; run()
def s_forecast(): from src.forecast import run; run()
def s_nlp(): from src.nlp import run; run()
def s_powerbi(): from src.powerbi_export import run; run()
def s_dictionary(): from src.dictionary import build; build()
def s_notebooks(): from src.notebooks import build_and_execute; build_and_execute()
def s_docs(): from src import docs_builder, final_reports; docs_builder.run(); final_reports.run()
def s_tests():
    import subprocess; subprocess.run([sys.executable, "run_tests.py"], check=False)
def s_final(): from src import final_reports; final_reports.final_report()
STAGES = [("ingest", s_ingest, False), ("quality", s_quality, False), ("etl", s_etl, False), ("sql", s_sql, False), ("eda", s_eda, False), ("customer", s_customer, False), ("delivery_models", s_delivery, True),
          ("satisfaction_model", s_satisfaction, True), ("forecast", s_forecast, True), ("nlp", s_nlp, True), ("powerbi", s_powerbi, False), ("dictionary", s_dictionary, False), ("notebooks", s_notebooks, False), ("docs", s_docs, False), ("tests", s_tests, "tests"), ("final_report", s_final, False)]

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--skip-ml", action="store_true"); ap.add_argument("--skip-tests", action="store_true"); ap.add_argument("--from-stage", default=STAGES[0][0]); ap.add_argument("--to-stage", default=STAGES[-1][0]); a = ap.parse_args()
    names = [s[0] for s in STAGES]; start = names.index(a.from_stage); end = names.index(a.to_stage); rows = []; ok = True
    for name, fn, flag in STAGES[start:end + 1]:
        if (flag is True and a.skip_ml) or (flag == "tests" and a.skip_tests): rows.append(dict(stage=name, status="SKIPPED", seconds=0)); continue
        t = time.time(); log.info("=== STAGE %s ===", name)
        try: fn(); rows.append(dict(stage=name, status="OK", seconds=round(time.time() - t, 1)))
        except Exception as e: log.error("Stage %s FAILED: %s", name, e); traceback.print_exc(); rows.append(dict(stage=name, status="FAILED", seconds=round(time.time() - t, 1))); ok = False; break
    prev = pd.read_csv(TABLES / "pipeline_run_log.csv") if (TABLES / "pipeline_run_log.csv").exists() and a.from_stage != STAGES[0][0] else pd.DataFrame(columns=["stage", "status", "seconds"])
    allr = pd.concat([prev[~prev.stage.isin([r["stage"] for r in rows])], pd.DataFrame(rows)]); allr["_o"] = allr.stage.map({n: i for i, n in enumerate(names)}); allr = allr.sort_values("_o").drop(columns="_o"); allr.to_csv(TABLES / "pipeline_run_log.csv", index=False); print(allr.to_string(index=False)); sys.exit(0 if ok else 1)
