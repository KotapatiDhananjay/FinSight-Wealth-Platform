"""Reusable, conservative CSV ingestion and cleaning helpers."""
from __future__ import annotations

from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"

FILES = {
    "portfolio": "finsight_portfolio_data.csv",
    "profiles": "finsight_risk_profiles.csv",
    "signals": "finsight_market_signals.csv",
}


def load_datasets(data_dir: str | Path | None = None) -> dict[str, pd.DataFrame]:
    directory = Path(data_dir) if data_dir is not None else DATA_DIR
    datasets = {}
    for name, filename in FILES.items():
        path = directory / filename
        if not path.is_file():
            if name == "signals":
                continue
            raise FileNotFoundError(f"Required dataset is missing: {path}")
        datasets[name] = pd.read_csv(path)
    return datasets


def clean_dataset(df: pd.DataFrame, *, forward_fill_numeric: bool = False) -> pd.DataFrame:
    """Trim headers/remove duplicate rows without coercing IDs or future-filling data."""
    cleaned = df.copy()
    cleaned.columns = cleaned.columns.astype(str).str.strip()
    cleaned = cleaned.drop_duplicates()
    if forward_fill_numeric:
        numeric_columns = cleaned.select_dtypes(include="number").columns
        cleaned.loc[:, numeric_columns] = cleaned.loc[:, numeric_columns].ffill()
    return cleaned


def prepare_data(data_dir: str | Path | None = None) -> dict[str, pd.DataFrame]:
    return {
        name: clean_dataset(frame)
        for name, frame in load_datasets(data_dir).items()
    }
