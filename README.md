# FinSight Wealth Platform

A research demonstration of portfolio optimization using historical Indian equity
prices, investor risk profiles, a FastAPI service and a Streamlit dashboard.

## Project structure

```text
api/                 FastAPI application
dashboard/           Streamlit dashboard
data/                Portfolio, risk-profile and market-signal CSV files
notebooks/           Exploratory and Week 3 notebooks
reports/             Week 3 and Week 6 evidence
scripts/              Final demo and API load-test utilities
src/                 Data loading and optimization modules
tests/               Unit and API integration tests
run_week3.py         Week 3 pipeline and baseline report generator
run_week6.py         Week 6 MLflow experiment runner
MODEL_CARD.md        Model description, intended use and limitations
```

## Environment setup (Windows PowerShell)

```powershell
cd "C:\Projects\FinSight Wealth Platform"
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

The project expects the three source CSV files in `data/`:
- `finsight_portfolio_data.csv`
- `finsight_risk_profiles.csv`
- `finsight_market_signals.csv`

## Week 3 - Data pipeline and baseline

```powershell
python run_week3.py
python -m pytest tests/test_week3.py -v
```

Outputs are written to `reports/`, with supporting covariance, correlation and
asset-summary CSVs in `data/`. The workflow uses forward fill only; it does not
back-fill earlier prices from later observations.

## Week 6 - Core model and experiments

```powershell
python run_week6.py
python -m pytest tests/test_week6.py -v
```

The runner evaluates three risk-aversion configurations and logs parameters,
metrics and artifacts to the local MLflow store. It sets the local file-store
compatibility environment variable automatically.

To view experiment tracking:

```powershell
mlflow ui --backend-store-uri ./mlruns
```

Then open `http://127.0.0.1:5000`.

## Week 9 - API and dashboard

Start the API:

```powershell
uvicorn api.main:app --reload
```

Open API documentation at `http://127.0.0.1:8000/docs`.

Start the dashboard in a second terminal:

```powershell
streamlit run dashboard/app.py
```

The API and dashboard use the shared optimizer in `src/optimizer.py`.

## Week 12 - Demo and load test

```powershell
python scripts/final_demo.py
python -m pytest -q
```

For an HTTP load test, keep the API running and use another terminal:

```powershell
python scripts/load_test.py --requests 100 --concurrency 10
```

The script reports success rate, throughput and latency percentiles. Measure on
the target computer before making performance claims.

## Risk-profile and universe limitation

The provided investable universe contains eight equities and no bonds, cash or
other non-equity instruments. Every generated allocation therefore has 100%
equity exposure. This cannot satisfy the conservative, moderate or aggressive
profile maximum-equity limits in the supplied profile CSV. The API and dashboard
surface this limitation; a mixed-asset dataset is required for compliant
multi-asset allocations.

Profile return targets and maximum drawdown tolerances are reference attributes,
not guaranteed results or hard constraints. Historical performance does not
guarantee future performance. This project is educational and does not provide
personalized investment advice.

## Automated tests

```powershell
python -m pytest -q
```

GitHub Actions runs the same test suite for pushes and pull requests to `main`.
