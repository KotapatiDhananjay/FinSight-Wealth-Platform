# Week 12 - Final Demo, Model Card and Release Readiness

## Deliverables
- `MODEL_CARD.md`: intended use, data, methodology, evaluation and limitations.
- `scripts/final_demo.py`: compact command-line demonstration for all four profiles.
- `scripts/load_test.py`: repeatable API load test.
- `.github/workflows/tests.yml`: GitHub Actions workflow for automated tests.
- `README.md`: setup, execution, API and dashboard instructions.
- `WEEK3_BASELINE_REPORT.md`, `WEEK6_EXPERIMENT_REPORT.md` and
  `WEEK9_INTEGRATION_REPORT.md`: milestone evidence.

## Local verification
The integrated project was verified with 26 passing automated tests in the available Python runtime. A 40-request live HTTP test also completed with 40 successful responses (concurrency 8); measured throughput and latency are environment-specific. The MLflow runner was not re-executed in this validation runtime because MLflow was not installed there; saved Week 6 experiment evidence remains in `reports/`. Re-run the suite and Week 6 runner in the project's Windows virtual environment before release:
```powershell
python -m pytest -q
```

## Final demo
```powershell
python scripts/final_demo.py
```

## API and dashboard
```powershell
uvicorn api.main:app --reload
```
Open `http://127.0.0.1:8000/docs` for API documentation.

In a separate terminal:
```powershell
streamlit run dashboard/app.py
```

## MLflow experiment viewer
```powershell
mlflow ui --backend-store-uri ./mlruns
```
Open `http://127.0.0.1:5000`.

## Load test
Start the API, then run:
```powershell
python scripts/load_test.py --requests 100 --concurrency 10
```
Save the measured output with the final submission. Do not claim production-grade
throughput based on a local development server.

## Release checklist
- [x] Week 3 baseline pipeline and evidence
- [x] Week 6 three-configuration experiment evidence and MLflow runner
- [x] Week 9 API/dashboard integration and integration tests
- [x] Week 12 model card, demo utility, CI workflow and load-test utility
- [ ] Re-run all commands on the user's Windows virtual environment
- [ ] Record target-machine load-test results
- [ ] Final Git commit and push after user review
