# FinSight Week 3 - Data Pipeline and Baseline Model

## Objective
Build a reproducible data ingestion, cleaning, return-analysis and baseline
portfolio optimization workflow for the four supplied investor profiles.

## Data validation
- Raw portfolio rows: 180
- Cleaned price observations: 180
- Daily return observations: 179
- Investable assets: 8
- Market benchmark excluded from investable assets: Yes
- Market-signal records loaded for inspection: 900
- Duplicate portfolio dates removed: 0

## Methodology
- Historical daily percentage returns
- Annualization factor: 252 trading days
- Annualized covariance matrix
- Long-only allocation
- Fully invested portfolio (weights sum to 100%)
- Maximum allocation per asset: 35%
- Minimum-volatility and maximum-return anchor portfolios
- Profile risk appetite ranked using supplied maximum drawdown tolerance
- Profile expected return and drawdown fields are reported as profile targets,
  not guaranteed or hard-constrained outcomes

## Supplied investor profiles

| risk_appetite   |   investment_horizon_yrs |   expected_return_pct |   max_drawdown_pct |   min_equity_pct |   max_equity_pct |
|:----------------|-------------------------:|----------------------:|-------------------:|-----------------:|-----------------:|
| conservative    |                        3 |                   7.5 |                2.5 |               10 |               40 |
| moderate        |                        7 |                   9   |               10   |               40 |               70 |
| aggressive      |                       15 |                  10.2 |               16.2 |               65 |               95 |
| very_aggressive |                       20 |                  11   |               20   |               80 |              110 |

## Baseline portfolio metrics

| profile         |   expected_return |   annualized_risk |   sharpe_ratio |   target_risk |   risk_appetite_rank |   profile_target_return_pct |   profile_max_drawdown_pct |   investment_horizon_yrs |   equity_exposure_pct |   min_equity_pct |   max_equity_pct | equity_band_status                |
|:----------------|------------------:|------------------:|---------------:|--------------:|---------------------:|----------------------------:|---------------------------:|-------------------------:|----------------------:|-----------------:|-----------------:|:----------------------------------|
| conservative    |           0.08844 |           0.08545 |        1.03505 |       0.08545 |              0.15    |                         7.5 |                        2.5 |                        3 |                   100 |               10 |               40 | not_satisfied_by_current_universe |
| moderate        |           0.15958 |           0.09664 |        1.65122 |       0.09664 |              0.41667 |                         9   |                       10   |                        7 |                   100 |               40 |               70 | not_satisfied_by_current_universe |
| aggressive      |           0.23069 |           0.11531 |        2.00073 |       0.11531 |              0.68333 |                        10.2 |                       16.2 |                       15 |                   100 |               65 |               95 | not_satisfied_by_current_universe |
| very_aggressive |           0.29066 |           0.13845 |        2.09933 |       0.13845 |              0.95    |                        11   |                       20   |                       20 |                   100 |               80 |              110 | within_profile_band               |

## Data quality

| asset      |   raw_missing_values |   non_positive_prices |   raw_observations |   cleaned_missing_values |
|:-----------|---------------------:|----------------------:|-------------------:|-------------------------:|
| RELIANCE   |                    0 |                     0 |                180 |                        0 |
| TCS        |                    0 |                     0 |                180 |                        0 |
| HDFCBANK   |                    0 |                     0 |                180 |                        0 |
| INFY       |                    0 |                     0 |                180 |                        0 |
| ICICIBANK  |                    0 |                     0 |                180 |                        0 |
| WIPRO      |                    0 |                     0 |                180 |                        0 |
| BAJFINANCE |                    0 |                     0 |                180 |                        0 |
| HCLTECH    |                    0 |                     0 |                180 |                        0 |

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
