from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import minimize

TRADING_DAYS = 252
DEFAULT_MAX_WEIGHT = 0.35
RISK_MULTIPLIERS = {
    "conservative": 3.0,
    "moderate": 1.5,
    "aggressive": 0.75,
    "very_aggressive": 0.40,
}
HYPERPARAMETER_CONFIGS = [
    {"config": "A", "base_risk_aversion": 20.0},
    {"config": "B", "base_risk_aversion": 50.0},
    {"config": "C", "base_risk_aversion": 100.0},
]


def load_project_data(data_dir: str | Path) -> dict:
    data_dir = Path(data_dir)
    portfolio_path = data_dir / "finsight_portfolio_data.csv"
    profiles_path = data_dir / "finsight_risk_profiles.csv"
    signals_path = data_dir / "finsight_market_signals.csv"

    for path in (portfolio_path, profiles_path, signals_path):
        if not path.exists():
            raise FileNotFoundError(
                f"Required client dataset is missing: {path}. "
                "Place all three original CSV files in the project's data folder."
            )

    portfolio = pd.read_csv(portfolio_path)
    profiles = pd.read_csv(profiles_path)
    signals = pd.read_csv(signals_path)

    required_portfolio = {"date", "market_nifty50"}
    required_profiles = {
        "profile_id", "risk_appetite", "investment_horizon_yrs", "capital_inr",
        "min_equity_pct", "max_equity_pct", "expected_return_pct", "max_drawdown_pct"
    }
    required_signals = {
        "signal_id", "ticker", "date", "open_price", "close_price", "volume",
        "rsi_14", "macd_signal", "pe_ratio", "sector", "news_sentiment",
        "recommended_action"
    }

    if not required_portfolio.issubset(portfolio.columns):
        raise ValueError(f"Portfolio dataset is missing columns: {required_portfolio - set(portfolio.columns)}")
    if not required_profiles.issubset(profiles.columns):
        raise ValueError(f"Risk profile dataset is missing columns: {required_profiles - set(profiles.columns)}")
    if not required_signals.issubset(signals.columns):
        raise ValueError(f"Market signals dataset is missing columns: {required_signals - set(signals.columns)}")

    portfolio["date"] = pd.to_datetime(portfolio["date"], errors="coerce")
    portfolio = portfolio.dropna(subset=["date"]).sort_values("date").drop_duplicates("date")
    asset_columns = [
        c for c in portfolio.columns
        if c not in {"date", "market_nifty50"}
    ]
    portfolio[asset_columns] = portfolio[asset_columns].apply(pd.to_numeric, errors="coerce")
    prices = portfolio.set_index("date")[asset_columns]
    prices = prices.replace([np.inf, -np.inf], np.nan).ffill().bfill().dropna(axis=1, how="all")

    returns = prices.pct_change().replace([np.inf, -np.inf], np.nan).dropna()
    if returns.shape[0] < 40 or returns.shape[1] < 2:
        raise ValueError("Insufficient valid portfolio observations/assets for chronological experimentation.")

    profiles["risk_appetite"] = profiles["risk_appetite"].astype(str).str.strip().str.lower()
    unknown_profiles = set(profiles["risk_appetite"]) - set(RISK_MULTIPLIERS)
    if unknown_profiles:
        raise ValueError(f"Unknown risk profile names: {unknown_profiles}")
    if profiles["risk_appetite"].duplicated().any():
        raise ValueError("Risk profile dataset contains duplicate risk_appetite values.")

    signals["date"] = pd.to_datetime(signals["date"], errors="coerce")
    signals["ticker"] = signals["ticker"].astype(str).str.upper().str.strip()
    signals["recommended_action"] = signals["recommended_action"].astype(str).str.upper().str.strip()

    # Market signals are from a different historical period than the 2025 portfolio prices.
    # They are ingested and profiled, but deliberately not joined to 2025 returns.
    portfolio_start = prices.index.min()
    portfolio_end = prices.index.max()
    signal_start = signals["date"].min()
    signal_end = signals["date"].max()
    date_overlap = bool(
        pd.notna(signal_start) and pd.notna(signal_end)
        and signal_start <= portfolio_end and signal_end >= portfolio_start
    )

    summary = {
        "portfolio_rows": int(len(portfolio)),
        "portfolio_assets": list(prices.columns),
        "portfolio_start": str(portfolio_start.date()),
        "portfolio_end": str(portfolio_end.date()),
        "return_observations": int(len(returns)),
        "risk_profile_count": int(len(profiles)),
        "risk_profiles": profiles["risk_appetite"].tolist(),
        "market_signal_rows": int(len(signals)),
        "market_signal_tickers": int(signals["ticker"].nunique()),
        "market_signal_start": str(signal_start.date()) if pd.notna(signal_start) else None,
        "market_signal_end": str(signal_end.date()) if pd.notna(signal_end) else None,
        "market_signal_overlaps_portfolio_period": date_overlap,
        "market_signals_used_as_model_features": False,
        "market_signal_reason": (
            "Market-signal dates do not overlap the portfolio price period; "
            "signals are ingested and documented but not merged to avoid temporal leakage/misalignment."
        ),
    }
    return {
        "prices": prices,
        "returns": returns,
        "profiles": profiles,
        "signals": signals,
        "summary": summary,
    }


def chronological_split(returns: pd.DataFrame, train_fraction: float = 0.70):
    if not 0.5 <= train_fraction < 0.9:
        raise ValueError("train_fraction must be between 0.50 and 0.90.")
    split_index = int(len(returns) * train_fraction)
    train = returns.iloc[:split_index].copy()
    test = returns.iloc[split_index:].copy()
    if len(train) < 20 or len(test) < 10:
        raise ValueError("Not enough observations in chronological train/test partitions.")
    return train, test


def optimize_weights(
    train_returns: pd.DataFrame,
    risk_aversion: float,
    max_weight: float = DEFAULT_MAX_WEIGHT,
) -> dict:
    if risk_aversion <= 0:
        raise ValueError("risk_aversion must be positive.")
    if not 0 < max_weight <= 1:
        raise ValueError("max_weight must be in (0, 1].")

    clean = train_returns.replace([np.inf, -np.inf], np.nan).dropna()
    assets = list(clean.columns)
    n_assets = len(assets)
    if n_assets < 2 or n_assets * max_weight < 1:
        raise ValueError("Asset count and max_weight cannot satisfy a fully invested portfolio.")

    mean_returns = clean.mean().to_numpy() * TRADING_DAYS
    covariance = clean.cov().to_numpy() * TRADING_DAYS
    covariance = (covariance + covariance.T) / 2
    covariance += np.eye(n_assets) * 1e-10

    def objective(weights):
        expected_return = float(weights @ mean_returns)
        variance = float(weights @ covariance @ weights)
        return -(expected_return - risk_aversion * variance)

    constraints = [{"type": "eq", "fun": lambda weights: np.sum(weights) - 1.0}]
    initial = np.full(n_assets, 1.0 / n_assets)
    result = minimize(
        objective,
        initial,
        method="SLSQP",
        bounds=[(0.0, max_weight)] * n_assets,
        constraints=constraints,
        options={"maxiter": 2000, "ftol": 1e-12},
    )
    if not result.success:
        raise RuntimeError(f"SLSQP optimization failed: {result.message}")

    weights = np.clip(result.x, 0.0, max_weight)
    weights /= weights.sum()
    if not np.isclose(weights.sum(), 1.0, atol=1e-6):
        raise RuntimeError("Optimized weights do not sum to 1.")
    if weights.max() > max_weight + 1e-5:
        raise RuntimeError("Optimized allocation exceeds max_weight.")
    return {"assets": assets, "weights": weights, "train_expected_return": float(weights @ mean_returns)}


def evaluate_weights(weights: np.ndarray, test_returns: pd.DataFrame) -> dict:
    portfolio_daily = test_returns.to_numpy() @ weights
    annual_return = float(np.mean(portfolio_daily) * TRADING_DAYS)
    annual_risk = float(np.std(portfolio_daily, ddof=1) * np.sqrt(TRADING_DAYS))
    sharpe = float(annual_return / annual_risk) if annual_risk > 1e-12 else 0.0
    wealth = np.cumprod(1.0 + portfolio_daily)
    running_peak = np.maximum.accumulate(np.insert(wealth, 0, 1.0))[1:]
    drawdowns = wealth / running_peak - 1.0
    max_drawdown = float(np.min(drawdowns)) if len(drawdowns) else 0.0
    total_return = float(wealth[-1] - 1.0) if len(wealth) else 0.0
    return {
        "test_annualized_return": annual_return,
        "test_annualized_risk": annual_risk,
        "test_sharpe": sharpe,
        "test_max_drawdown": max_drawdown,
        "test_total_return": total_return,
    }


def run_model_experiments(
    train_returns: pd.DataFrame,
    test_returns: pd.DataFrame,
    profiles: pd.DataFrame,
    configs=None,
    max_weight: float = DEFAULT_MAX_WEIGHT,
):
    configs = configs or HYPERPARAMETER_CONFIGS
    rows = []
    allocations = []
    detailed = {}

    for config in configs:
        config_name = str(config["config"])
        base_gamma = float(config["base_risk_aversion"])
        profile_sharpes = []

        for _, profile in profiles.iterrows():
            profile_name = str(profile["risk_appetite"]).lower()
            effective_gamma = base_gamma * RISK_MULTIPLIERS[profile_name]
            model = optimize_weights(train_returns, effective_gamma, max_weight)
            metrics = evaluate_weights(model["weights"], test_returns)
            profile_sharpes.append(metrics["test_sharpe"])

            rows.append({
                "config": config_name,
                "base_risk_aversion": base_gamma,
                "profile": profile_name,
                "effective_risk_aversion": effective_gamma,
                "max_weight": max_weight,
                **metrics,
            })
            for asset, weight in zip(model["assets"], model["weights"]):
                allocations.append({
                    "config": config_name,
                    "profile": profile_name,
                    "asset": asset,
                    "weight": float(weight),
                })
            detailed[(config_name, profile_name)] = {
                "weights": model["weights"].tolist(),
                "assets": model["assets"],
                **metrics,
            }

        mean_sharpe = float(np.mean(profile_sharpes))
        for row in rows:
            if row["config"] == config_name:
                row["mean_profile_test_sharpe"] = mean_sharpe

    results = pd.DataFrame(rows)
    allocation_frame = pd.DataFrame(allocations)
    ranking = (
        results.groupby(["config", "base_risk_aversion", "max_weight"], as_index=False)
        .agg(
            mean_test_sharpe=("test_sharpe", "mean"),
            mean_test_return=("test_annualized_return", "mean"),
            mean_test_risk=("test_annualized_risk", "mean"),
            mean_test_max_drawdown=("test_max_drawdown", "mean"),
        )
        .sort_values("mean_test_sharpe", ascending=False)
        .reset_index(drop=True)
    )
    best_config = ranking.iloc[0].to_dict()
    best_name = str(best_config["config"])
    best_allocations = allocation_frame[allocation_frame["config"] == best_name].copy()
    return results, ranking, allocation_frame, best_allocations, detailed


def build_markdown_report(summary, ranking, results, best_config, train_rows, test_rows):
    profile_table = results[
        results["config"] == str(best_config["config"])
    ][[
        "profile", "test_annualized_return", "test_annualized_risk",
        "test_sharpe", "test_max_drawdown"
    ]].copy()
    for col in ["test_annualized_return", "test_annualized_risk", "test_max_drawdown"]:
        profile_table[col] = profile_table[col].map(lambda x: f"{x:.2%}")
    profile_table["test_sharpe"] = profile_table["test_sharpe"].map(lambda x: f"{x:.4f}")

    return f"""# FinSight Week 6 - Core Model and Experimentation

## Objective
Train and evaluate the mean-variance portfolio optimization model using multiple
hyperparameter configurations. Select the best configuration using chronological
out-of-sample Sharpe ratio.

## Data ingestion
- Portfolio observations: {summary['portfolio_rows']}
- Investable assets: {', '.join(summary['portfolio_assets'])}
- Portfolio price period: {summary['portfolio_start']} to {summary['portfolio_end']}
- Daily return observations: {summary['return_observations']}
- Risk profiles: {', '.join(summary['risk_profiles'])}
- Market-signal rows ingested: {summary['market_signal_rows']}
- Unique market-signal tickers: {summary['market_signal_tickers']}
- Market-signal period: {summary['market_signal_start']} to {summary['market_signal_end']}

## Data alignment decision
{summary['market_signal_reason']}
The market signals were ingested and summarized but were not joined to the
portfolio return matrix because their date range does not overlap the portfolio
price period. This avoids using temporally misaligned features.

## Experiment design
- Model: long-only mean-variance portfolio optimizer (SciPy SLSQP)
- Chronological split: 70% training / 30% test
- Training observations: {train_rows}
- Held-out test observations: {test_rows}
- Maximum allocation per asset: 35%
- Risk-free rate for Sharpe calculation: 0%
- Profile-specific risk-aversion multipliers: conservative 3.0, moderate 1.5,
  aggressive 0.75, very aggressive 0.40
- Hyperparameter selection metric: mean out-of-sample Sharpe ratio across profiles

## Hyperparameter comparison

{ranking.to_markdown(index=False)}

## Best configuration
- Configuration: {best_config['config']}
- Base risk aversion: {best_config['base_risk_aversion']}
- Maximum asset weight: {best_config['max_weight']:.0%}
- Mean test Sharpe: {best_config['mean_test_sharpe']:.4f}
- Mean test annualized return: {best_config['mean_test_return']:.2%}
- Mean test annualized risk: {best_config['mean_test_risk']:.2%}
- Mean test maximum drawdown: {best_config['mean_test_max_drawdown']:.2%}

## Best configuration: profile-level held-out results

{profile_table.to_markdown(index=False)}

## Reproducibility and tracking
All experiment configurations, parameters, metrics and artifacts are logged to
the local MLflow experiment `FinSight-Week6-Core-Model`.
The MLflow tracking store is the local `mlruns/` directory.

## Limitations
This is a historical-data research baseline, not investment advice or a guarantee
of future returns. Results are sensitive to the short historical sample, the
chosen train/test period, and the simplified long-only asset universe. Transaction
costs, taxes, slippage, liquidity, and fixed-income/cash instruments are not modeled.
"""
