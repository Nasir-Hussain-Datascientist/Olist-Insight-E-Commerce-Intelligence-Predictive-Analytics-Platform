import logging, logging.config, yaml
from .config import ROOT, LOGS

def setup():
    LOGS.mkdir(exist_ok=True)
    cfg = yaml.safe_load((ROOT / "config" / "logging.yaml").read_text())
    cfg["handlers"]["file"]["filename"] = str(LOGS / "pipeline.log")
    logging.config.dictConfig(cfg)
    logging.getLogger('matplotlib').setLevel(logging.WARNING)
    return logging.getLogger("olist")
