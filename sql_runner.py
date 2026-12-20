"""Parse and execute all SQL query files against the warehouse; save results; validate."""
import re, sqlite3, time, logging
import pandas as pd
from .config import DB_PATH, SQL_DIR, TABLES

log = logging.getLogger(__name__)
(TABLES / "sql").mkdir(exist_ok=True)

def parse_sql_file(path):
    txt = path.read_text()
    parts = re.split(r"^-- name:\s*(\S+)\s*$", txt, flags=re.M)
    out = []
    for i in range(1, len(parts), 2):
        body = parts[i + 1].strip()
        m = re.search(r"^-- purpose:\s*(.*)$", body, flags=re.M)
        sql = "\n".join(l for l in body.splitlines() if not l.startswith("-- purpose:")).strip()
        out.append(dict(name=parts[i], purpose=m.group(1) if m else "", sql=sql, file=path.name))
    return out

def all_queries(include_validation=False):
    qs = []
    for p in sorted(SQL_DIR.glob("0*.sql")): qs += parse_sql_file(p)
    if include_validation:
        for p in sorted((SQL_DIR / "validation").glob("*.sql")): qs += parse_sql_file(p)
    return qs

def run_all(db=DB_PATH, save=True) -> pd.DataFrame:
    con = sqlite3.connect(db); rows = []
    for q in all_queries():
        t = time.time()
        try:
            df = pd.read_sql_query(q["sql"], con); status, err = "OK", ""
            if save: df.to_csv(TABLES / "sql" / f"{q['name']}.csv", index=False)
            n = len(df)
        except Exception as e:
            status, err, n = "ERROR", str(e), 0
        rows.append(dict(query=q["name"], file=q["file"], purpose=q["purpose"], status=status, rows_returned=n,
                         seconds=round(time.time() - t, 3), error=err))
        log.info("%-45s %s rows=%d", q["name"], status, n)
    con.close()
    res = pd.DataFrame(rows); res.to_csv(TABLES / "sql_execution_log.csv", index=False)
    return res

def run_validations(db=DB_PATH) -> pd.DataFrame:
    con = sqlite3.connect(db); rows = []
    for p in sorted((SQL_DIR / "validation").glob("*.sql")):
        for q in parse_sql_file(p):
            v = con.execute(q["sql"]).fetchone()[0]
            rows.append(dict(validation=q["name"], failures=v, status="PASS" if v == 0 else "FAIL"))
    con.close()
    res = pd.DataFrame(rows); res.to_csv(TABLES / "sql_validation_results.csv", index=False)
    return res
