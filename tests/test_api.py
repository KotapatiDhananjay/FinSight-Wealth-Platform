from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_profiles_endpoint_returns_four_profiles():
    response = client.get("/profiles")
    assert response.status_code == 200
    assert set(response.json()["profiles"]) == {
        "conservative", "moderate", "aggressive", "very_aggressive"
    }


def test_profile_details_are_read_from_dataset():
    response = client.get("/profiles/aggressive")
    assert response.status_code == 200
    body = response.json()
    assert body["investment_horizon_years"] == 15
    assert body["expected_return_target_percent"] == 10.2


def test_optimize_returns_valid_allocation_and_metrics():
    response = client.post(
        "/optimize",
        json={"risk_profile": "aggressive", "capital": 100000},
    )
    assert response.status_code == 200
    body = response.json()
    weights = [item["percentage"] for item in body["allocation"].values()]
    amounts = [item["amount"] for item in body["allocation"].values()]
    assert len(weights) == 8
    assert abs(sum(weights) - 100.0) < 1e-3
    assert abs(sum(amounts) - 100000) < 1.0
    assert body["portfolio_metrics"]["historical_annualized_volatility_percent"] >= 0
    assert body["equity_band_status"] == "not_satisfied_by_current_universe"


def test_optimize_rejects_unknown_profile():
    response = client.post(
        "/optimize",
        json={"risk_profile": "unknown", "capital": 100000},
    )
    assert response.status_code == 404


def test_optimize_rejects_non_positive_capital():
    response = client.post(
        "/optimize",
        json={"risk_profile": "moderate", "capital": 0},
    )
    assert response.status_code == 422


def test_compare_endpoint_returns_all_profiles():
    response = client.get("/compare?capital=50000")
    assert response.status_code == 200
    assert len(response.json()["profiles"]) == 4
