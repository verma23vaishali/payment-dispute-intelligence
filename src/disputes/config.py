"""Paths and settings shared by every step."""
import os
from pathlib import Path

import yaml

ROOT = Path(os.environ.get("DISPUTES_HOME", Path.cwd()))
DATA = ROOT / "data"
RAW = DATA / "raw"
SILVER = DATA / "silver"
QUARANTINE = DATA / "quarantine"
WAREHOUSE = DATA / "warehouse.duckdb"
ARTIFACTS = DATA / "artifacts"
REPORTS = ROOT / "reports"


def load_config() -> dict:
    return yaml.safe_load((ROOT / "config.yaml").read_text())
