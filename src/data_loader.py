from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"


def _read_csv(filename: str, data_dir: str | Path | None = None) -> pd.DataFrame:
    directory = Path(data_dir) if data_dir is not None else DATA_DIR
    path = directory / filename
    if not path.is_file():
        raise FileNotFoundError(f"Required dataset not found: {path}")
    return pd.read_csv(path)


def load_portfolio_data(data_dir: str | Path | None = None) -> pd.DataFrame:
    """Load the historical portfolio price dataset."""
    return _read_csv("finsight_portfolio_data.csv", data_dir)


def load_risk_profiles(data_dir: str | Path | None = None) -> pd.DataFrame:
    """Load the four investor risk profiles."""
    return _read_csv("finsight_risk_profiles.csv", data_dir)


def load_market_signals(data_dir: str | Path | None = None) -> pd.DataFrame:
    """Load market signals; these are not merged unless dates align."""
    return _read_csv("finsight_market_signals.csv", data_dir)


if __name__ == "__main__":
    portfolio = load_portfolio_data()
    profiles = load_risk_profiles()
    signals = load_market_signals()
    print(f"Portfolio data: {portfolio.shape}")
    print(f"Risk profiles: {profiles.shape}")
    print(f"Market signals: {signals.shape}")
