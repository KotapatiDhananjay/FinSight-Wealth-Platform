# FinSight Snapshot Audit and Validation Notes

## Changes applied
- Reworked Week 3 baseline to use the supplied risk-profile CSV for risk-appetite
  ordering and to report profile targets and equity bands.
- Removed backward filling from the Week 3 price-cleaning path to avoid filling
  earlier observations using later prices.
- Added explicit reporting for the all-equity-universe limitation.
- Replaced the legacy import-time optimizer with a shared cached model interface.
- Connected FastAPI and Streamlit to the same optimizer and 35% per-asset cap.
- Added API validation and integration tests.
- Added an HTTP load-test script, final demo script, model card and CI workflow.
- Replaced the invalid `.gitignore` contents with actual ignore patterns.
- Replaced the UTF-16 full-environment `requirements.txt` with a concise UTF-8
  dependency list.
- Repaired the Week 3 notebook, which previously referenced a missing
  `BaselineOptimizer` class.

## Validation performed in the available environment
- Week 3 pipeline: completed successfully and regenerated its report/CSV/chart outputs.
- Full automated test suite: **26 passed**.
- Final demo script: completed successfully.
- Live API test: 40/40 successful HTTP responses at concurrency 8.
- Load-test reference result: 139.36 requests/second, 55.49 ms mean latency,
  14.64 ms p50 and 226.68 ms p95. These figures describe the validation
  environment only and are not a performance guarantee for another computer.

## Validation not repeated here
The MLflow package is not installed in this validation runtime, so the
`run_week6.py` tracking runner could not be executed here. The saved Week 6
results/report were present in the uploaded snapshot, and the Week 6 unit tests
passed as part of the 26-test suite. The runner includes the local file-store
compatibility environment setting and `requirements.txt` installs MLflow.

## Before final submission
On the Windows project environment, install the updated requirements and run:
```powershell
python run_week3.py
python run_week6.py
python -m pytest -q
python scripts/final_demo.py
```
Then start the API and run the load test from a second terminal. Confirm the
dashboard opens. Review the Git diff before the one final commit and push.
