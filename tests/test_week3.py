import numpy as np
import pandas as pd

from src.baseline_optimizer import (
    MAX_WEIGHT,
    RISK_APPETITE,
    optimize_all_profiles,
)


def sample_returns():
    rng = np.random.default_rng(42)
    n = 300

    # Different return/risk characteristics for eight sample assets.
    means = np.array([0.0003, 0.0005, 0.0007, 0.0009,
                      0.0010, 0.0004, 0.0012, 0.0006])
    volatilities = np.array([0.008, 0.010, 0.012, 0.015,
                             0.018, 0.009, 0.022, 0.013])

    data = {}
    for i in range(len(means)):
        data[f"ASSET_{i + 1}"] = (
            rng.normal(means[i], volatilities[i], n)
        )

    return pd.DataFrame(data)


def test_all_profiles_returned():
    results = optimize_all_profiles(sample_returns())
    assert set(results) == set(RISK_APPETITE)


def test_weights_sum_to_one():
    results = optimize_all_profiles(sample_returns())
    for result in results.values():
        assert np.isclose(sum(result["weights"].values()), 1.0, atol=1e-5)


def test_allocation_constraints():
    results = optimize_all_profiles(sample_returns())
    for result in results.values():
        for weight in result["weights"].values():
            assert weight >= -1e-8
            assert weight <= MAX_WEIGHT + 1e-5


def test_metrics_are_valid():
    results = optimize_all_profiles(sample_returns())
    for result in results.values():
        assert np.isfinite(result["expected_return"])
        assert np.isfinite(result["risk"])
        assert np.isfinite(result["sharpe_ratio"])
        assert result["risk"] >= 0


def test_risk_appetite_order():
    values = list(RISK_APPETITE.values())
    assert values == sorted(values)

def test_supplied_profile_data_is_used():
    profiles = pd.read_csv("data/finsight_risk_profiles.csv")
    results = optimize_all_profiles(sample_returns(), profiles=profiles)
    assert set(results) == set(profiles["risk_appetite"].str.lower())
    ordered = sorted(
        results.items(),
        key=lambda item: item[1]["max_drawdown_pct"]
    )
    appetite_values = [item[1]["risk_appetite"] for item in ordered]
    assert appetite_values == sorted(appetite_values)


def test_supplied_profile_allocations_respect_asset_cap():
    profiles = pd.read_csv("data/finsight_risk_profiles.csv")
    results = optimize_all_profiles(sample_returns(), profiles=profiles)
    for result in results.values():
        weights = np.array(list(result["weights"].values()))
        assert np.isclose(weights.sum(), 1.0, atol=1e-5)
        assert weights.max() <= MAX_WEIGHT + 1e-5
