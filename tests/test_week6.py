import numpy as np
import pandas as pd
import pytest

from src.week6_experiment import (
    chronological_split,
    evaluate_weights,
    optimize_weights,
    run_model_experiments,
)


def synthetic_returns(seed=42, rows=180):
    rng = np.random.default_rng(seed)
    names = [f"ASSET_{i}" for i in range(8)]
    means = np.array([0.0003, 0.0004, 0.0005, 0.0006, 0.0007, 0.0008, 0.0009, 0.0010])
    vols = np.array([0.008, 0.009, 0.010, 0.011, 0.012, 0.013, 0.014, 0.015])
    values = {
        name: rng.normal(means[i], vols[i], rows)
        for i, name in enumerate(names)
    }
    return pd.DataFrame(values)


def sample_profiles():
    return pd.DataFrame({
        "risk_appetite": ["conservative", "moderate", "aggressive", "very_aggressive"]
    })


def test_chronological_split_preserves_order_and_sizes():
    data = synthetic_returns()
    train, test = chronological_split(data, 0.70)
    assert len(train) + len(test) == len(data)
    assert train.index.max() < test.index.min()


def test_optimizer_weights_are_valid():
    data = synthetic_returns()
    model = optimize_weights(data, risk_aversion=50, max_weight=0.35)
    weights = model["weights"]
    assert np.isclose(weights.sum(), 1.0, atol=1e-6)
    assert np.all(weights >= 0)
    assert np.max(weights) <= 0.35001


def test_optimizer_rejects_invalid_gamma():
    with pytest.raises(ValueError):
        optimize_weights(synthetic_returns(), risk_aversion=0)


def test_evaluation_metrics_are_finite():
    data = synthetic_returns()
    weights = np.full(8, 1 / 8)
    metrics = evaluate_weights(weights, data)
    assert all(np.isfinite(value) for value in metrics.values())


def test_multiple_hyperparameter_configurations_are_compared():
    data = synthetic_returns()
    train, test = chronological_split(data)
    configs = [
        {"config": "A", "base_risk_aversion": 20.0},
        {"config": "B", "base_risk_aversion": 50.0},
    ]
    results, ranking, allocations, best_allocations, _ = run_model_experiments(
        train, test, sample_profiles(), configs=configs
    )
    assert set(ranking["config"]) == {"A", "B"}
    assert len(results) == 8
    assert not best_allocations.empty
    assert ranking["mean_test_sharpe"].notna().all()
