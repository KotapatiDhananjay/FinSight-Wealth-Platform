# FinSight Week 6 - Core Model and Experimentation

## Objective
Train and evaluate the mean-variance portfolio optimization model using multiple
hyperparameter configurations. Select the best configuration using chronological
out-of-sample Sharpe ratio.

## Data ingestion
- Portfolio observations: 180
- Investable assets: RELIANCE, TCS, HDFCBANK, INFY, ICICIBANK, WIPRO, BAJFINANCE, HCLTECH
- Portfolio price period: 2025-01-02 to 2025-09-10
- Daily return observations: 179
- Risk profiles: conservative, moderate, aggressive, very_aggressive
- Market-signal rows ingested: 900
- Unique market-signal tickers: 20
- Market-signal period: 2023-01-03 to 2024-12-31

## Data alignment decision
Market-signal dates do not overlap the portfolio price period; signals are ingested and documented but not merged to avoid temporal leakage/misalignment.
The market signals were ingested and summarized but were not joined to the
portfolio return matrix because their date range does not overlap the portfolio
price period. This avoids using temporally misaligned features.

## Experiment design
- Model: long-only mean-variance portfolio optimizer (SciPy SLSQP)
- Chronological split: 70% training / 30% test
- Training observations: 125
- Held-out test observations: 54
- Maximum allocation per asset: 35%
- Risk-free rate for Sharpe calculation: 0%
- Profile-specific risk-aversion multipliers: conservative 3.0, moderate 1.5,
  aggressive 0.75, very aggressive 0.40
- Hyperparameter selection metric: mean out-of-sample Sharpe ratio across profiles

## Hyperparameter comparison

| config   |   base_risk_aversion |   max_weight |   mean_test_sharpe |   mean_test_return |   mean_test_risk |   mean_test_max_drawdown |
|:---------|---------------------:|-------------:|-------------------:|-------------------:|-----------------:|-------------------------:|
| C        |                  100 |         0.35 |           1.61903  |          0.146887  |        0.091519  |               -0.0259739 |
| B        |                   50 |         0.35 |           0.839169 |          0.0722997 |        0.0976503 |               -0.0397426 |
| A        |                   20 |         0.35 |          -0.234698 |         -0.0440781 |        0.114213  |               -0.0664257 |

## Best configuration
- Configuration: C
- Base risk aversion: 100.0
- Maximum asset weight: 35%
- Mean test Sharpe: 1.6190
- Mean test annualized return: 14.69%
- Mean test annualized risk: 9.15%
- Mean test maximum drawdown: -2.60%

## Best configuration: profile-level held-out results

| profile         | test_annualized_return   | test_annualized_risk   |   test_sharpe | test_max_drawdown   |
|:----------------|:-------------------------|:-----------------------|--------------:|:--------------------|
| conservative    | 20.71%                   | 9.03%                  |        2.2925 | -2.02%              |
| moderate        | 18.41%                   | 9.00%                  |        2.0465 | -2.05%              |
| aggressive      | 13.83%                   | 9.05%                  |        1.5278 | -2.26%              |
| very_aggressive | 5.81%                    | 9.53%                  |        0.6094 | -4.06%              |

## Reproducibility and tracking
All experiment configurations, parameters, metrics and artifacts are logged to
the local MLflow experiment `FinSight-Week6-Core-Model`.
The MLflow tracking store is the local `mlruns/` directory.

## Limitations
This is a historical-data research baseline, not investment advice or a guarantee
of future returns. Results are sensitive to the short historical sample, the
chosen train/test period, and the simplified long-only asset universe. Transaction
costs, taxes, slippage, liquidity, and fixed-income/cash instruments are not modeled.
