import json, pandas as pd
from .config import DOCS, TABLES
S = lambda n: pd.read_csv(TABLES / "sql" / f"{n}.csv")
J = lambda n: json.load(open(TABLES / n))
def pct(v): return f"{100*v:.1f}%"
def md(df, floatfmt=2):
    df = df.copy()
    for c in df.columns:
        if df[c].dtype == object: df[c] = df[c].fillna("")
        elif pd.api.types.is_float_dtype(df[c]): df[c] = df[c].map(lambda v: "" if pd.isna(v) else f"{v:,.{floatfmt}f}")
    return "| " + " | ".join(map(str, df.columns)) + " |\n|" + "---|" * len(df.columns) + "\n" + "\n".join("| " + " | ".join(map(str, r)) + " |" for r in df.itertuples(index=False))
W = lambda name, txt: (DOCS / name).write_text(txt)
