"""Raw data layer: verify files, record provenance. Never modifies originals."""
import hashlib, datetime as dt, logging
import pandas as pd
from .config import RAW, RAW_FILES, TABLES

log = logging.getLogger(__name__)
SOURCE = "https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce"

def sha256(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while b := f.read(chunk):
            h.update(b)
    return h.hexdigest()

def build_manifest() -> pd.DataFrame:
    rows = []
    for key, fn in RAW_FILES.items():
        p = RAW / fn
        if not p.exists():
            raise FileNotFoundError(f"Missing raw file {fn}. Download from {SOURCE}")
        df = pd.read_csv(p, dtype=str, keep_default_na=False)
        rows.append(dict(table=key, file=fn, source=SOURCE, size_bytes=p.stat().st_size,
                         row_count=len(df), column_count=df.shape[1], sha256=sha256(p),
                         ingested_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")))
        log.info("Registered %s: %d rows", fn, len(df))
    m = pd.DataFrame(rows)
    m.to_csv(TABLES / "raw_manifest.csv", index=False)
    return m

def load_raw() -> dict:
    return {k: pd.read_csv(RAW / fn) for k, fn in RAW_FILES.items()}
