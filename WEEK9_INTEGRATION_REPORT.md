# Week 9 - Integration and Testing

## Scope completed
- Unified the API and Streamlit dashboard on the shared `src.optimizer` model interface.
- Removed import-time console output and duplicated optimizer logic from the API path.
- Added input validation for risk profile and capital.
- Added API routes: `/`, `/health`, `/profiles`, `/profiles/{profile_name}`,
  `/optimize`, and `/compare`.
- API response includes allocation percentages, capital amounts, historical
  return/volatility/Sharpe/drawdown metrics and profile constraint warnings.
- Added API integration tests in `tests/test_api.py`.
- Added an HTTP concurrency test utility at `scripts/load_test.py`.

## Consistency rules
- Long-only portfolio.
- Weights sum to 100%.
- Maximum allocation per asset is 35%.
- API and dashboard use the same model outputs.
- Unknown profiles and non-positive capital are rejected.

## Important model-universe warning
The available data has eight equities and no bonds/cash. Thus the API explicitly
reports 100% equity exposure and marks profiles with a maximum equity band below
100% as not satisfied by the current universe. This is not hidden or represented
as a compliant allocation.

## Verification
Run:
```powershell
python -m pytest -q
```

For a live API load test, use two terminals:
```powershell
uvicorn api.main:app --host 127.0.0.1 --port 8000
```
```powershell
python scripts/load_test.py --requests 100 --concurrency 10
```
The load-test script prints successful responses, throughput, mean latency,
p50 and p95 latency. A local validation run in the available container completed
40/40 successful requests at concurrency 8: 139.36 requests/second, 55.49 ms
mean latency and 226.68 ms p95 latency. These are environment-specific reference
measurements, not a benchmark of the user's Windows laptop or a production server.
