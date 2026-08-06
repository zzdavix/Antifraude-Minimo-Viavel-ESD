"""Testes "black box" contra o quarantine-service JÁ RODANDO (docker compose
up -d) — cliente HTTP puro, sem TestClient/instância paralela da app (ver
nota em tests/resilience/test_backend_down_compensation.py)."""

import os

import httpx
import pytest

QUARANTINE_SERVICE_URL = os.environ.get("QUARANTINE_SERVICE_URL", "http://localhost:8002")

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def client():
    with httpx.Client(base_url=QUARANTINE_SERVICE_URL, timeout=5.0) as test_client:
        yield test_client


def test_health_reports_circuit_breaker_state(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["circuit_breaker"]["state"] in {"closed", "open", "half-open"}


def test_update_and_read_feature_flag(client):
    response = client.put(
        "/api/v1/flags/risk.threshold.quarantine",
        json={"value": {"value": 80}, "updated_by": "test-suite"},
    )
    assert response.status_code == 200
    assert response.json()["value"]["value"] == 80

    # restaura o valor default para não afetar outros testes
    client.put(
        "/api/v1/flags/risk.threshold.quarantine",
        json={"value": {"value": 75}, "updated_by": "test-suite"},
    )


def test_release_nonexistent_case_returns_404(client):
    response = client.post(
        "/api/v1/quarantine/00000000-0000-0000-0000-000000000000/release",
        json={"analyst": "davi.barros", "reason": "teste"},
    )
    assert response.status_code == 404


def test_queue_endpoint_returns_list(client):
    response = client.get("/api/v1/quarantine/queue")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
