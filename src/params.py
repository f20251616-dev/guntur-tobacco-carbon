"""Load model inputs from the single source of truth: data/inputs_register.csv.

Every number the Python model and the Excel model use lives in that file,
with its unit, range, status (Sourced / Assumption / to collect) and source.
"""
from pathlib import Path
import csv

REGISTER = Path(__file__).resolve().parents[1] / "data" / "inputs_register.csv"


def load_register(path: Path = REGISTER) -> list[dict]:
    """Return the register as a list of row dicts (value/low/high as floats)."""
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            for k in ("value", "low", "high"):
                r[k] = float(r[k]) if r[k] not in ("", None) else None
            rows.append(r)
    return rows


def load_params(path: Path = REGISTER) -> dict[str, float]:
    """Return {key: value} for quick use in model code."""
    return {r["key"]: r["value"] for r in load_register(path)}
