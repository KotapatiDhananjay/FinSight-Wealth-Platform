from __future__ import annotations

from pathlib import Path
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.baseline_optimizer import MAX_WEIGHT, optimize_all_profiles

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
REPORTS = ROOT / "reports"
REPORTS.mkdir(exist_ok=True)

PORTFOLIO_FILE = DATA / "finsight_portfolio_data.csv"
PROFILE_FILE = DATA / "finsight_risk_profiles.csv"
MARKET_FILE = DATA / "finsight_market_signals.csv"


def _markdown_table(frame: pd.DataFrame) -> str:
    return frame.to_markdown(index=False)


def main() -> None:
    print("\n========== FINSIGHT WEEK 3 DATA PIPELINE + BASELINE ==========")
    for path in (PORTFOLIO_FILE, PROFILE_FILE, MARKET_FILE):
        if not path.is_file():
            raise FileNotFoundError(f"Required dataset is missing: {path}")

    raw_prices = pd.read_csv(PORTFOLIO_FILE)
    profiles = pd.read_csv(PROFILE_FILE)
    signals = pd.read_csv(MARKET_FILE)

    if "date" not in raw_prices.columns:
        raise ValueError("Portfolio dataset must contain a date column.")
    if "market_nifty50" not in raw_prices.columns:
        raise ValueError("Portfolio dataset must contain market_nifty50 benchmark.")

    raw_dates = pd.to_datetime(raw_prices["date"], errors="coerce")
    asset_columns = [
        col for col in raw_prices.columns
        if col not in {"date", "market_nifty50"}
    ]
    raw_asset_prices = raw_prices[asset_columns].apply(pd.to_numeric, errors="coerce")
    raw_asset_prices = raw_asset_prices.replace([np.inf, -np.inf], np.nan)

    quality_rows = []
    for col in asset_columns:
        quality_rows.append({
            "asset": col,
            "raw_missing_values": int(raw_asset_prices[col].isna().sum()),
            "non_positive_prices": int((raw_asset_prices[col] <= 0).sum()),
            "raw_observations": int(raw_asset_prices[col].notna().sum()),
        })
    quality = pd.DataFrame(quality_rows)

    prices = raw_asset_prices.copy()
    prices.insert(0, "date", raw_dates)
    prices = prices.dropna(subset=["date"]).sort_values("date")
    prices = prices.drop_duplicates(subset="date", keep="last").set_index("date")
    prices = prices.mask(prices <= 0)
    # Forward fill only: do not use future observations to fill earlier prices.
    prices = prices.ffill().dropna(axis=1, how="all").dropna()
    if prices.shape[1] < 2 or len(prices) < 30:
        raise ValueError("Insufficient valid price history after cleaning.")

    returns = prices.pct_change().replace([np.inf, -np.inf], np.nan).dropna()
    if len(returns) < 20:
        raise ValueError("At least 20 return observations are required.")

    quality["cleaned_missing_values"] = [
        int(prices[col].isna().sum()) if col in prices else int(0)
        for col in quality["asset"]
    ]
    quality.to_csv(REPORTS / "data_quality_report.csv", index=False)

    # Confirm the benchmark is not included in investable asset returns.
    print("Portfolio price rows:", len(prices))
    print("Daily return rows:", len(returns))
    print("Investable assets:", ", ".join(returns.columns))
    print("Risk profiles:", profiles["risk_appetite"].astype(str).tolist())
    print("Market signal rows ingested:", len(signals))

    results = optimize_all_profiles(returns, profiles=profiles)
    metric_rows, allocation_rows, json_results = [], [], {}

    for name, result in results.items():
        equity_exposure = 100.0  # Current universe contains equities only.
        lower = result["min_equity_pct"]
        upper = result["max_equity_pct"]
        equity_band_status = (
            "within_profile_band"
            if lower <= equity_exposure <= upper
            else "not_satisfied_by_current_universe"
        )
        metric_rows.append({
            "profile": name,
            "expected_return": result["expected_return"],
            "annualized_risk": result["risk"],
            "sharpe_ratio": result["sharpe_ratio"],
            "target_risk": result["target_risk"],
            "risk_appetite_rank": result["risk_appetite"],
            "profile_target_return_pct": result["expected_return_pct"],
            "profile_max_drawdown_pct": result["max_drawdown_pct"],
            "investment_horizon_yrs": result["investment_horizon_yrs"],
            "equity_exposure_pct": equity_exposure,
            "min_equity_pct": lower,
            "max_equity_pct": upper,
            "equity_band_status": equity_band_status,
        })
        for asset, weight in result["weights"].items():
            allocation_rows.append({
                "profile": name,
                "asset": asset,
                "weight": weight,
                "allocation_pct": weight * 100,
            })
        json_results[name] = {
            key: value for key, value in result.items()
            if key != "weights"
        }
        json_results[name]["weights"] = result["weights"]
        print(
            f"{name}: return={result['expected_return']:.2%}, "
            f"risk={result['risk']:.2%}, Sharpe={result['sharpe_ratio']:.4f}"
        )

    metrics = pd.DataFrame(metric_rows)
    allocations = pd.DataFrame(allocation_rows)
    metrics.to_csv(REPORTS / "baseline_metrics.csv", index=False)
    allocations.to_csv(REPORTS / "baseline_allocations.csv", index=False)
    (REPORTS / "baseline_portfolios.json").write_text(
        json.dumps(json_results, indent=2), encoding="utf-8"
    )

    returns.corr().to_csv(DATA / "correlation_matrix.csv")
    (returns.cov() * 252).to_csv(DATA / "covariance_matrix.csv")
    (pd.DataFrame({
        "annualized_expected_return": returns.mean() * 252,
        "annualized_volatility": returns.std() * np.sqrt(252),
    })).to_csv(DATA / "asset_performance_summary.csv")

    plt.figure(figsize=(10, 7))
    plt.imshow(returns.corr(), cmap="coolwarm", vmin=-1, vmax=1)
    plt.colorbar(label="Correlation")
    plt.xticks(range(len(returns.columns)), returns.columns, rotation=45, ha="right")
    plt.yticks(range(len(returns.columns)), returns.columns)
    plt.title("Asset Return Correlation Matrix")
    plt.tight_layout()
    plt.savefig(REPORTS / "correlation_matrix.png", dpi=160)
    plt.close()

    plt.figure(figsize=(9, 6))
    plt.scatter(metrics["annualized_risk"] * 100, metrics["expected_return"] * 100)
    for _, row in metrics.iterrows():
        plt.annotate(
            row["profile"].replace("_", " ").title(),
            (row["annualized_risk"] * 100, row["expected_return"] * 100),
            xytext=(5, 5), textcoords="offset points",
        )
    plt.xlabel("Annualized Risk / Volatility (%)")
    plt.ylabel("Annualized Historical Return (%)")
    plt.title("FinSight Risk-Return Profile Comparison")
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(REPORTS / "risk_return_chart.png", dpi=160)
    plt.close()

    profile_view = profiles[[
        "risk_appetite", "investment_horizon_yrs", "expected_return_pct",
        "max_drawdown_pct", "min_equity_pct", "max_equity_pct",
    ]].copy()
    report = f"""# FinSight Week 3 - Data Pipeline and Baseline Model

## Objective
Build a reproducible data ingestion, cleaning, return-analysis and baseline
portfolio optimization workflow for the four supplied investor profiles.

## Data validation
- Raw portfolio rows: {len(raw_prices)}
- Cleaned price observations: {len(prices)}
- Daily return observations: {len(returns)}
- Investable assets: {len(returns.columns)}
- Market benchmark excluded from investable assets: Yes
- Market-signal records loaded for inspection: {len(signals)}
- Duplicate portfolio dates removed: {int(raw_dates.duplicated().sum())}

## Methodology
- Historical daily percentage returns
- Annualization factor: {252} trading days
- Annualized covariance matrix
- Long-only allocation
- Fully invested portfolio (weights sum to 100%)
- Maximum allocation per asset: {MAX_WEIGHT:.0%}
- Minimum-volatility and maximum-return anchor portfolios
- Profile risk appetite ranked using supplied maximum drawdown tolerance
- Profile expected return and drawdown fields are reported as profile targets,
  not guaranteed or hard-constrained outcomes

## Supplied investor profiles

{_markdown_table(profile_view)}

## Baseline portfolio metrics

{_markdown_table(metrics.round(5))}

## Data quality

{_markdown_table(quality)}

## Equity-universe constraint
The provided investable universe contains eight equities and no bonds, cash or
other non-equity instruments. Therefore every generated portfolio has 100%
equity exposure. The supplied min/max equity bands cannot be enforced for
profiles whose maximum equity exposure is below 100%. These profiles are
explicitly marked `not_satisfied_by_current_universe`; this is a data-universe
limitation, not a claim that the allocation satisfies the profile. A mixed-asset
universe is required to enforce those bands.

## Limitations
Historical estimates are not forecasts or guarantees. The baseline does not
model transaction costs, taxes, slippage, liquidity, live market signals or
non-equity instruments. Maximum drawdown tolerance is used to order risk
appetite; it is not a guaranteed drawdown ceiling.

## Generated outputs
- `reports/baseline_metrics.csv`
- `reports/baseline_allocations.csv`
- `reports/baseline_portfolios.json`
- `reports/data_quality_report.csv`
- `reports/correlation_matrix.png`
- `reports/risk_return_chart.png`
- `data/correlation_matrix.csv`
- `data/covariance_matrix.csv`
- `data/asset_performance_summary.csv`
"""
    (REPORTS / "WEEK3_BASELINE_REPORT.md").write_text(report, encoding="utf-8")

    distinct = allocations.pivot(index="profile", columns="asset", values="weight").fillna(0)
    print("Distinct profile allocations:", len(distinct.drop_duplicates()))
    print("Week 3 outputs written to:", REPORTS)


if __name__ == "__main__":
    main()
