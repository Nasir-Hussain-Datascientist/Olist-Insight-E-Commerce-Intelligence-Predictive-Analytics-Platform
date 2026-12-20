"""Run the full test suite, record every result (failures included) to reports/tables/test_results.{json,md}."""
import unittest, json, time, sys
from src.config import TABLES, DOCS
class R(unittest.TextTestResult):
    def __init__(s, *a, **k): super().__init__(*a, **k); s.rec = []
    def addSuccess(s, t): super().addSuccess(t); s.rec.append((str(t), "PASS", ""))
    def addFailure(s, t, e): super().addFailure(t, e); s.rec.append((str(t), "FAIL", s._exc_info_to_string(e, t)[-600:]))
    def addError(s, t, e): super().addError(t, e); s.rec.append((str(t), "ERROR", s._exc_info_to_string(e, t)[-600:]))
if __name__ == "__main__":
    t0 = time.time(); suite = unittest.defaultTestLoader.discover("tests"); res = unittest.TextTestRunner(verbosity=1, resultclass=R, stream=sys.stderr).run(suite)
    out = dict(total=res.testsRun, passed=sum(1 for r in res.rec if r[1] == "PASS"), failed=sum(1 for r in res.rec if r[1] == "FAIL"), errors=sum(1 for r in res.rec if r[1] == "ERROR"), seconds=round(time.time() - t0, 1),
               results=[dict(test=a, status=b, detail=c) for a, b, c in res.rec])
    json.dump(out, open(TABLES / "test_results.json", "w"), indent=1)
    md = ["# Test results", "", f"Total **{out['total']}** | passed **{out['passed']}** | failed **{out['failed']}** | errors **{out['errors']}** | {out['seconds']}s", "", "| Test | Status |", "|---|---|"] + [f"| `{r['test']}` | {r['status']} |" for r in out["results"]]
    for r in out["results"]:
        if r["status"] != "PASS": md += ["", f"### {r['test']}", "```", r["detail"], "```"]
    (DOCS / "test_results.md").write_text("\n".join(md)); print(f"{out['passed']}/{out['total']} passed"); sys.exit(0 if res.wasSuccessful() else 1)
