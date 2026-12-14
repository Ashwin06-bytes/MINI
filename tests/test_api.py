"""FastAPI contract smoke tests."""

from __future__ import annotations

from fastapi.testclient import TestClient

from fedguard.backend.app import app

client = TestClient(app)


def test_health_and_overview_contracts() -> None:
    health = client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.json()["version"] == "0.1.0"

    overview = client.get("/api/v1/overview")
    assert overview.status_code == 200
    assert overview.json()["total_banks"] == 5


def test_scoring_contract_and_validation() -> None:
    response = client.post(
        "/api/v1/scoring/evaluate",
        json={
            "transaction_id": "tx-1",
            "amount": 1000.0,
            "merchant_category": "travel",
            "channel": "online",
            "country_mismatch": True,
            "velocity_1h": 3,
            "device_trust_score": 0.8,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["transaction_id"] == "tx-1"
    assert 0.0 <= body["fraud_probability"] <= 1.0
    assert body["model_version"] == "not-trained"

    invalid = client.post(
        "/api/v1/scoring/evaluate",
        json={
            "transaction_id": "tx-2",
            "amount": -1.0,
            "merchant_category": "travel",
            "channel": "online",
            "country_mismatch": False,
            "velocity_1h": 0,
            "device_trust_score": 0.8,
        },
    )
    assert invalid.status_code == 422
