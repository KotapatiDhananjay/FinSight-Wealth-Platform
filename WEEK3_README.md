# FinSight Week 3 - Data Pipeline and Baseline Model

## Objective
Create a repeatable workflow for loading the supplied data, validating and
cleaning historical prices, calculating returns and generating baseline
portfolios for the four investor risk profiles.

## Data
- Portfolio prices: 180 observations
- Price period: 2025-01-02 to 2025-09-10
- Investable equities: 8
- Risk profiles: 4
- Market-signal records: 900 (loaded and reported, not merged into the price series)

## Methodology
- Daily percentage returns
- 252 trading-day annualization
- Annualized covariance matrix
- Long-only portfolio weights
- Fully invested portfolio
- Maximum allocation per asset: 35%
- Minimum-volatility and maximum-return anchor portfolios
- Risk appetite ordered from the supplied profile drawdown tolerance

## Run
```powershell
python run_week3.py
python -m pytest tests/test_week3.py -v
```

## Main outputs
- `reports/baseline_metrics.csv`
- `reports/baseline_allocations.csv`
- `reports/baseline_portfolios.json`
- `reports/data_quality_report.csv`
- `reports/WEEK3_BASELINE_REPORT.md`
- `reports/correlation_matrix.png`
- `reports/risk_return_chart.png`
- `data/correlation_matrix.csv`
- `data/covariance_matrix.csv`
- `data/asset_performance_summary.csv`

## Important limitation
The dataset contains only equities. Every output portfolio has 100% equity
exposure, so profile maximum-equity bands below 100% cannot be enforced without
adding non-equity instruments. The report marks those profiles explicitly.
