from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import minimize

TRADING_DAYS = 252
MAX_WEIGHT = 0.35
RISK_APPETITE = {
    "conservative": 0.15,
    "moderate": 0.40,
    "aggressive": 0.70,
    "very_aggressive": 0.95,
}
DEFAULT_PROFILE_APPETITE = {
    "conservative": 0.15,
    "moderate": 0.40,
    "aggressive": 0.70,
    "very_aggressive": 0.95,
}


def _portfolio_risk(weights: np.ndarray, covariance: np.ndarray) -> float:
    variance = float(weights @ covariance @ weights)
    return float(np.sqrt(max(variance, 0.0)))


def _solve(objective, constraints, n_assets: int) -> np.ndarray:
    result = minimize(
        objective,
        np.full(n_assets, 1.0 / n_assets),
        method="SLSQP",
        bounds=[(0.0, MAX_WEIGHT)] * n_assets,
        constraints=constraints,
        options={"maxiter": 2000, "ftol": 1e-12},
    )
    if not result.success:
        raise RuntimeError(f"Portfolio optimization failed: {result.message}")
    weights = np.clip(result.x, 0.0, MAX_WEIGHT)
    total = float(weights.sum())
    if total <= 0:
        raise RuntimeError("Optimizer returned an empty allocation.")
    weights /= total
    if not np.isclose(weights.sum(), 1.0, atol=1e-6):
        raise RuntimeError("Portfolio weights do not sum to 100%.")
    if weights.max() > MAX_WEIGHT + 1e-5:
        raise RuntimeError("Portfolio exceeds the per-asset allocation cap.")
    return weights


def _profile_settings(profiles: pd.DataFrame | None) -> dict:
    """Return profile appetite ranks, ordered by supplied drawdown tolerance.

    Drawdown tolerance is used only to order risk appetite. It is not treated as
    a volatility limit or guaranteed maximum drawdown constraint.
    """
    if profiles is None:
        return {
            name: {
                "appetite": appetite,
                "expected_return_pct": None,
                "max_drawdown_pct": None,
                "min_equity_pct": None,
                "max_equity_pct": None,
                "investment_horizon_yrs": None,
            }
            for name, appetite in DEFAULT_PROFILE_APPETITE.items()
        }

    required = {
        "risk_appetite", "max_drawdown_pct", "expected_return_pct",
        "min_equity_pct", "max_equity_pct", "investment_horizon_yrs",
    }
    missing = required - set(profiles.columns)
    if missing:
        raise ValueError(f"Risk profile dataset is missing columns: {sorted(missing)}")

    frame = profiles.copy()
    frame["risk_appetite"] = frame["risk_appetite"].astype(str).str.strip().str.lower()
    if frame["risk_appetite"].duplicated().any():
        raise ValueError("Risk profile names must be unique.")
    for col in required - {"risk_appetite"}:
        frame[col] = pd.to_numeric(frame[col], errors="coerce")
    if frame[list(required - {"risk_appetite"})].isna().any().any():
        raise ValueError("Risk profile numeric fields must contain valid values.")
    if (frame["max_drawdown_pct"] < 0).any():
        raise ValueError("max_drawdown_pct cannot be negative.")

    frame = frame.sort_values(["max_drawdown_pct", "investment_horizon_yrs"])
    appetites = np.linspace(0.15, 0.95, len(frame))
    settings = {}
    for appetite, (_, row) in zip(appetites, frame.iterrows()):
        name = row["risk_appetite"]
        settings[name] = {
            "appetite": float(appetite),
            "expected_return_pct": float(row["expected_return_pct"]),
            "max_drawdown_pct": float(row["max_drawdown_pct"]),
            "min_equity_pct": float(row["min_equity_pct"]),
            "max_equity_pct": float(row["max_equity_pct"]),
            "investment_horizon_yrs": int(row["investment_horizon_yrs"]),
        }
    return settings


def optimize_all_profiles(
    returns: pd.DataFrame,
    profiles: pd.DataFrame | None = None,
    risk_free_rate: float = 0.0,
) -> dict:
    """Create long-only baseline portfolios for each supplied risk profile."""
    if not isinstance(returns, pd.DataFrame):
        returns = pd.DataFrame(returns)
    clean = returns.select_dtypes(include=[np.number]).replace(
        [np.inf, -np.inf], np.nan
    ).dropna(axis=1, how="all").dropna()

    if clean.empty or clean.shape[1] < 2 or len(clean) < 20:
        raise ValueError("At least 20 complete return observations and two assets are required.")
    if clean.shape[1] * MAX_WEIGHT < 1:
        raise ValueError("The per-asset cap cannot support a fully invested portfolio.")

    settings = _profile_settings(profiles)
    assets = list(clean.columns)
    n_assets = len(assets)
    mean_returns = clean.mean().to_numpy() * TRADING_DAYS
    covariance = clean.cov().to_numpy() * TRADING_DAYS
    covariance = (covariance + covariance.T) / 2
    covariance += np.eye(n_assets) * 1e-10
    budget = {"type": "eq", "fun": lambda w: np.sum(w) - 1.0}
    constraints = [budget]

    min_weights = _solve(
        lambda w: float(w @ covariance @ w), constraints, n_assets
    )
    max_weights = _solve(
        lambda w: -float(w @ mean_returns), constraints, n_assets
    )

    results = {}
    for profile, setting in settings.items():
        appetite = setting["appetite"]
        blended = (1.0 - appetite) * min_weights + appetite * max_weights
        blended /= blended.sum()
        target_risk = _portfolio_risk(blended, covariance)

        risk_constraint = {
            "type": "ineq",
            "fun": lambda w, cap=target_risk: cap**2 - float(w @ covariance @ w),
        }
        result = minimize(
            lambda w: -float(w @ mean_returns),
            blended.copy(),
            method="SLSQP",
            bounds=[(0.0, MAX_WEIGHT)] * n_assets,
            constraints=[budget, risk_constraint],
            options={"maxiter": 2000, "ftol": 1e-12},
        )
        candidate = blended.copy()
        if result.success:
            proposed = np.clip(result.x, 0.0, MAX_WEIGHT)
            if proposed.sum() > 0:
                proposed /= proposed.sum()
                if _portfolio_risk(proposed, covariance) <= target_risk + 1e-7:
                    candidate = proposed

        expected_return = float(candidate @ mean_returns)
        annual_risk = _portfolio_risk(candidate, covariance)
        sharpe = (
            (expected_return - risk_free_rate) / annual_risk
            if annual_risk > 1e-12 else 0.0
        )
        results[profile] = {
            "expected_return": expected_return,
            "risk": annual_risk,
            "sharpe_ratio": sharpe,
            "target_risk": target_risk,
            "risk_appetite": appetite,
            "weights": {
                asset: float(weight)
                for asset, weight in zip(assets, candidate)
                if weight > 1e-6
            },
            **setting,
        }
    return results


def optimize_portfolio(returns, profile="moderate", profiles=None):
    results = optimize_all_profiles(returns, profiles=profiles)
    key = str(profile).strip().lower()
    if key not in results:
        raise ValueError(f"Unknown risk profile: {profile}")
    return results[key]
