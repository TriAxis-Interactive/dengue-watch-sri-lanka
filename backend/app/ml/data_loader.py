"""Load and schema-validate dengue incidence CSV panels."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

REQUIRED_SOURCE_COLUMNS = ("Date", "City", "Value")
NORMALIZED_COLUMNS = ("date", "city", "value")

# backend/app/ml/data_loader.py -> repository root is parents[3]
_REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DENGUE_CSV_NAME = "Dengue_Data_2010_2020.csv"


def default_dengue_csv_path() -> Path:
    """Return the canonical historical dengue CSV path under ``data/``."""
    return _REPO_ROOT / "data" / DEFAULT_DENGUE_CSV_NAME


def load_dengue_cases_csv(path: Path | str) -> pd.DataFrame:
    """Load a dengue cases CSV and return a normalized panel DataFrame.

    Expected source columns: ``Date``, ``City``, ``Value``.
    Returned columns: ``date`` (datetime64), ``city`` (string), ``value`` (int).
    """
    csv_path = Path(path)
    if not csv_path.is_file():
        raise FileNotFoundError(f"Dengue CSV not found: {csv_path}")

    frame = pd.read_csv(csv_path)
    missing = [column for column in REQUIRED_SOURCE_COLUMNS if column not in frame.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    if frame.empty:
        raise ValueError("Dengue CSV has header but no data rows")

    normalized = pd.DataFrame(
        {
            "date": pd.to_datetime(frame["Date"], errors="raise"),
            "city": frame["City"].astype("string").str.strip(),
            "value": pd.to_numeric(frame["Value"], errors="raise").astype("int64"),
        }
    )

    if normalized["city"].isna().any() or (normalized["city"] == "").any():
        raise ValueError("Dengue CSV contains empty city values")

    if (normalized["value"] < 0).any():
        raise ValueError("Dengue CSV contains negative case counts")

    return normalized.loc[:, list(NORMALIZED_COLUMNS)].reset_index(drop=True)
