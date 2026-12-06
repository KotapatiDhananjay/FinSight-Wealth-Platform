from pathlib import Path
import json
import os
import sys

# Required by MLflow versions that gate the local file-store backend.
os.environ.setdefault("MLFLOW_ALLOW_FILE_STORE", "true")

import matplotlib.pyplot as plt
import mlflow
import pandas as pd

from src.week6_experiment import (
    HYPERPARAMETER_CONFIGS,
    build_markdown_report,
    chronological_split,
    load_project_data,
    run_model_experiments,
)

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
REPORTS_DIR = ROOT / "reports"
REPORTS_DIR.mkdir(exist_ok=True)


def main():
    print("\n========== FINSIGHT WEEK 6 EXPERIMENTS ==========\n")

    data = load_project_data(DATA_DIR)
    train_returns, test_returns = chronological_split(data["returns"], 0.70)

    print("Portfolio:", data["summary"]["portfolio_rows"], "rows")
    print("Assets:", len(data["summary"]["portfolio_assets"]))
    print("Risk profiles:", data["summary"]["risk_profiles"])
    print("Market signal rows:", data["summary"]["market_signal_rows"])
    print("Train observations:", len(train_returns))
    print("Test observations:", len(test_returns))

    tracking_dir = ROOT / "mlruns"
    tracking_dir.mkdir(exist_ok=True)
    mlflow.set_tracking_uri(tracking_dir.resolve().as_uri())
    mlflow.set_experiment("FinSight-Week6-Core-Model")

    experiment_rows = []
    allocation_frames = []
    run_ids = []

    for config in HYPERPARAMETER_CONFIGS:
        config_name = config["config"]
        base_gamma = float(config["base_risk_aversion"])

        results, ranking, allocations, best_allocations, detailed = run_model_experiments(
            train_returns,
            test_returns,
            data["profiles"],
            configs=[config],
            max_weight=0.35,
        )

        aggregate = ranking.iloc[0].to_dict()

        with mlflow.start_run(run_name=f"config_{config_name}_gamma_{base_gamma:g}") as run:
            mlflow.log_params({
                "configuration": config_name,
                "base_risk_aversion": base_gamma,
                "max_weight": 0.35,
                "train_fraction": 0.70,
                "train_observations": len(train_returns),
                "test_observations": len(test_returns),
                "asset_count": len(data["summary"]["portfolio_assets"]),
                "risk_profile_count": len(data["profiles"]),
                "optimizer": "SciPy SLSQP mean-variance",
                "selection_metric": "mean_test_sharpe",
            })
            mlflow.log_metrics({
                "mean_test_sharpe": float(aggregate["mean_test_sharpe"]),
                "mean_test_annualized_return": float(aggregate["mean_test_return"]),
                "mean_test_annualized_risk": float(aggregate["mean_test_risk"]),
                "mean_test_max_drawdown": float(aggregate["mean_test_max_drawdown"]),
            })
            for _, row in results.iterrows():
                safe_profile = row["profile"].replace(" ", "_")
                mlflow.log_metric(f"sharpe_{safe_profile}", float(row["test_sharpe"]))
                mlflow.log_metric(f"return_{safe_profile}", float(row["test_annualized_return"]))
                mlflow.log_metric(f"risk_{safe_profile}", float(row["test_annualized_risk"]))

            experiment_rows.append(results)
            allocation_frames.append(allocations)
            run_ids.append((config_name, run.info.run_id))

        print(
            f"Config {config_name}: gamma={base_gamma:g}, "
            f"mean held-out Sharpe={aggregate['mean_test_sharpe']:.4f}"
        )

    all_results = pd.concat(experiment_rows, ignore_index=True)
    all_allocations = pd.concat(allocation_frames, ignore_index=True)

    ranking = (
        all_results.groupby(["config", "base_risk_aversion", "max_weight"], as_index=False)
        .agg(
            mean_test_sharpe=("test_sharpe", "mean"),
            mean_test_return=("test_annualized_return", "mean"),
            mean_test_risk=("test_annualized_risk", "mean"),
            mean_test_max_drawdown=("test_max_drawdown", "mean"),
        )
        .sort_values("mean_test_sharpe", ascending=False)
        .reset_index(drop=True)
    )

    best = ranking.iloc[0].to_dict()
    best_config_name = str(best["config"])
    best_allocations = all_allocations[
        all_allocations["config"] == best_config_name
    ].copy()

    results_path = REPORTS_DIR / "week6_experiment_results.csv"
    ranking_path = REPORTS_DIR / "week6_configuration_comparison.csv"
    allocations_path = REPORTS_DIR / "week6_best_allocations.csv"
    summary_path = REPORTS_DIR / "week6_data_summary.json"
    report_path = REPORTS_DIR / "WEEK6_EXPERIMENT_REPORT.md"
    chart_path = REPORTS_DIR / "week6_configuration_comparison.png"

    all_results.to_csv(results_path, index=False)
    ranking.to_csv(ranking_path, index=False)
    best_allocations.to_csv(allocations_path, index=False)
    summary_path.write_text(json.dumps(data["summary"], indent=2), encoding="utf-8")

    report = build_markdown_report(
        data["summary"], ranking, all_results, best,
        len(train_returns), len(test_returns)
    )
    report_path.write_text(report, encoding="utf-8")

    plt.figure(figsize=(9, 5))
    plt.bar(ranking["config"], ranking["mean_test_sharpe"])
    plt.xlabel("Hyperparameter configuration")
    plt.ylabel("Mean held-out Sharpe ratio")
    plt.title("Week 6: Out-of-sample configuration comparison")
    plt.grid(axis="y", alpha=0.25)
    plt.tight_layout()
    plt.savefig(chart_path, dpi=160)
    plt.close()

    best_run_id = dict(run_ids)[best_config_name]
    with mlflow.start_run(run_id=best_run_id):
        for path in (results_path, ranking_path, allocations_path, summary_path, report_path, chart_path):
            mlflow.log_artifact(str(path), artifact_path="week6_outputs")

    print("\nBEST CONFIGURATION")
    print(f"Config: {best_config_name}")
    print(f"Base risk aversion: {best['base_risk_aversion']}")
    print(f"Mean held-out Sharpe: {best['mean_test_sharpe']:.4f}")
    print(f"Mean held-out return: {best['mean_test_return']:.2%}")
    print(f"Mean held-out risk: {best['mean_test_risk']:.2%}")

    print("\nGenerated:")
    for path in (results_path, ranking_path, allocations_path, summary_path, report_path, chart_path):
        print(path.relative_to(ROOT))

    print("\nMLflow tracking directory:", tracking_dir)
    print("Run: mlflow ui --backend-store-uri ./mlruns")
    print("\nWEEK 6 EXPERIMENTS COMPLETED")


if __name__ == "__main__":
    main()
