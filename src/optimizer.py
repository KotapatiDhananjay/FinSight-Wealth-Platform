"""Shared portfolio model interface used by the API and Streamlit dashboard."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from .baseline_optimizer import MAX_WEIGHT, optimize_all_profiles
from .data_loader import load_portfolio_data, load_risk_profiles

PROJECT_ROOT = Path(__file__).resolve().parents[1]
TRADING_DAYS = 252


@lru_cache(maxsize=1)
def _loaded_data():
    portfolio = load_portfolio_data()
    profiles = load_risk_profiles()
    if "date" not in portfolio.columns:
        raise ValueError("Portfolio dataset is missing the date column.")
    assets = [c for c in portfolio.columns if c not in {"date", "market_nifty50"}]
    prices = portfolio.copy()
    prices["date"] = pd.to_datetime(prices["date"], errors="coerce")
    prices = prices.dropna(subset=["date"]).sort_values("date")
    prices = prices.drop_duplicates("date", keep="last").set_index("date")
    prices = prices[assets].apply(pd.to_numeric, errors="coerce")
    prices = prices.mask(prices <= 0).replace([np.inf, -np.inf], np.nan).ffill().dropna()
    returns = prices.pct_change().replace([np.inf, -np.inf], np.nan).dropna()
    if returns.empty or len(returns) < 20:
        raise ValueError("Insufficient valid historical returns.")
    return assets, returns, profiles


@lru_cache(maxsize=1)
def _all_results():
    assets, returns, profiles = _loaded_data()
    return optimize_all_profiles(returns, profiles=profiles)


def get_profiles() -> list[str]:
    _, _, profiles = _loaded_data()
    return profiles["risk_appetite"].astype(str).str.strip().str.lower().tolist()


def get_profile(profile_name: str) -> pd.Series:
    _, _, profiles = _loaded_data()
    name = str(profile_name).strip().lower()
    match = profiles[
        profiles["risk_appetite"].astype(str).str.strip().str.lower() == name
    ]
    if match.empty:
        raise ValueError(f"Unknown risk profile: {name}")
    return match.iloc[0]


def get_profile_result(profile_name: str) -> dict:
    name = str(profile_name).strip().lower()
    results = _all_results()
    if name not in results:
        raise ValueError(f"Unknown risk profile: {name}")
    return results[name]


def get_assets() -> list[str]:
    assets, _, _ = _loaded_data()
    return list(assets)


def get_returns() -> pd.DataFrame:
    _, returns, _ = _loaded_data()
    return returns.copy()


def optimize_portfolio(profile_name: str) -> np.ndarray:
    result = get_profile_result(profile_name)
    assets = get_assets()
    return np.array([result["weights"].get(asset, 0.0) for asset in assets], dtype=float)


def calculate_metrics(weights: np.ndarray) -> dict:
    returns = get_returns()
    weights = np.asarray(weights, dtype=float)
    if weights.shape != (returns.shape[1],):
        raise ValueError("Weights must contain one value per investable asset.")
    if np.any(weights < -1e-8) or not np.isclose(weights.sum(), 1.0, atol=1e-5):
        raise ValueError("Weights must be non-negative and sum to one.")
    annual_mean = returns.mean().to_numpy() * TRADING_DAYS
    covariance = returns.cov().to_numpy() * TRADING_DAYS
    expected_return = float(weights @ annual_mean)
    volatility = float(np.sqrt(max(weights @ covariance @ weights, 0.0)))
    sharpe = expected_return / volatility if volatility > 1e-12 else 0.0
    return {
        "expected_return": expected_return,
        "volatility": volatility,
        "sharpe_ratio": sharpe,
    }


def calculate_max_drawdown(weights: np.ndarray) -> float:
    returns = get_returns()
    weights = np.asarray(weights, dtype=float)
    portfolio_daily = returns.to_numpy() @ weights
    wealth = np.cumprod(1.0 + portfolio_daily)
    wealth = np.insert(wealth, 0, 1.0)
    peaks = np.maximum.accumulate(wealth)
    drawdowns = wealth / peaks - 1.0
    return float(abs(drawdowns.min()))


assets = get_assets()
returns = get_returns()
risk_profiles = _loaded_data()[2]
