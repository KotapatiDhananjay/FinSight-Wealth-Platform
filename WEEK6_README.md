# FinSight Week 6 - Core Model and Experimentation

## Requirement
Train and evaluate the portfolio optimizer using at least two hyperparameter
configurations, track experiments with MLflow and select the best configuration
using chronological held-out evidence.

## Run (Windows PowerShell)
```powershell
python run_week6.py
python -m pytest tests/test_week6.py -v
```

The runner automatically enables MLflow's local file-store compatibility
setting for the current process. It writes its local experiment database to
`mlruns/`; do not commit that directory.

## Experiment design
- Long-only mean-variance optimizer (SciPy SLSQP)
- 70% chronological training / 30% held-out test
- Three base risk-aversion configurations: 20, 50 and 100
- Maximum asset weight: 35%
- Selection metric: mean held-out Sharpe ratio across the four profiles

## Data alignment
Portfolio prices cover 2025, while market signals cover 2023-2024. Market
signals are loaded and summarized but are not joined to the portfolio return
matrix because their date range does not overlap the price period.

## Outputs
- `reports/week6_experiment_results.csv`
- `reports/week6_configuration_comparison.csv`
- `reports/week6_best_allocations.csv`
- `reports/week6_data_summary.json`
- `reports/WEEK6_EXPERIMENT_REPORT.md`
- `reports/week6_configuration_comparison.png`
