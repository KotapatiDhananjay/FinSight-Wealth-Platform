from __future__ import annotations

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from src.optimizer import (
    MAX_WEIGHT,
    calculate_max_drawdown,
    calculate_metrics,
    get_assets,
    get_profile,
    get_profile_result,
    get_profiles,
    optimize_portfolio,
)

app = FastAPI(
    title="FinSight Portfolio Optimization API",
    description=(
        "Historical mean-variance portfolio research API. "
        "Outputs are educational estimates, not personalized investment advice."
    ),
    version="2.0.0",
)


class PortfolioRequest(BaseModel):
    risk_profile: str = Field(min_length=1, max_length=40)
    capital: float = Field(gt=0, le=1_000_000_000_000)


def _build_result(profile_name: str, capital: float) -> dict:
    try:
        profile = get_profile(profile_name)
        result = get_profile_result(profile_name)
        weights = optimize_portfolio(profile_name)
        metrics = calculate_metrics(weights)
        drawdown = calculate_max_drawdown(weights)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Portfolio optimization failed: {exc}",
        ) from exc

    equity_exposure = 100.0  # Every instrument in the current universe is an equity.
    min_equity = float(profile["min_equity_pct"])
    max_equity = float(profile["max_equity_pct"])
    band_satisfied = min_equity <= equity_exposure <= max_equity
    warnings = [
        "The current universe contains equities only; 100% of the capital is allocated to equities.",
        "Equity exposure limits cannot be met for profiles whose maximum equity allocation is below 100%.",
        "Historical returns and drawdowns are estimates, not guarantees.",
    ]

    allocation = {}
    for asset, weight in zip(get_assets(), weights):
        allocation[asset] = {
            "percentage": round(float(weight * 100), 4),
            "amount": round(float(weight * capital), 2),
        }

    return {
        "model": "long_only_mean_variance_baseline",
        "risk_profile": str(profile["risk_appetite"]).strip().lower(),
        "capital": float(capital),
        "investment_horizon_years": int(profile["investment_horizon_yrs"]),
        "profile_target_return_percent": float(profile["expected_return_pct"]),
        "profile_max_drawdown_tolerance_percent": float(profile["max_drawdown_pct"]),
        "profile_min_equity_percent": min_equity,
        "profile_max_equity_percent": max_equity,
        "actual_equity_exposure_percent": equity_exposure,
        "equity_band_status": (
            "within_profile_band" if band_satisfied
            else "not_satisfied_by_current_universe"
        ),
        "allocation": allocation,
        "portfolio_metrics": {
            "historical_annualized_return_percent": round(metrics["expected_return"] * 100, 4),
            "historical_annualized_volatility_percent": round(metrics["volatility"] * 100, 4),
            "historical_sharpe_ratio": round(metrics["sharpe_ratio"], 4),
            "historical_max_drawdown_percent": round(drawdown * 100, 4),
        },
        "optimizer": {
            "maximum_weight_per_asset_percent": MAX_WEIGHT * 100,
            "weights_sum_percent": round(float(weights.sum() * 100), 6),
            "risk_appetite_rank": float(result["risk_appetite"]),
        },
        "warnings": warnings,
    }


@app.get("/")
def root():
    return {"message": "FinSight Portfolio Optimization API", "status": "running"}


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "FinSight Portfolio Optimization API"}


@app.get("/profiles")
def profiles():
    return {"profiles": get_profiles()}


@app.get("/profiles/{profile_name}")
def profile_information(profile_name: str):
    try:
        profile = get_profile(profile_name)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "profile_id": int(profile["profile_id"]),
        "risk_appetite": str(profile["risk_appetite"]).strip().lower(),
        "investment_horizon_years": int(profile["investment_horizon_yrs"]),
        "capital_inr": float(profile["capital_inr"]),
        "min_equity_percent": float(profile["min_equity_pct"]),
        "max_equity_percent": float(profile["max_equity_pct"]),
        "expected_return_target_percent": float(profile["expected_return_pct"]),
        "max_drawdown_tolerance_percent": float(profile["max_drawdown_pct"]),
    }


@app.post("/optimize")
def optimize(request: PortfolioRequest):
    return _build_result(request.risk_profile, request.capital)


@app.get("/compare")
def compare_profiles(capital: float = 100000.0):
    if capital <= 0 or capital > 1_000_000_000_000:
        raise HTTPException(status_code=422, detail="capital must be positive and within the supported limit.")
    return {
        "capital": capital,
        "profiles": [
            _build_result(profile_name, capital)
            for profile_name in get_profiles()
        ],
    }
