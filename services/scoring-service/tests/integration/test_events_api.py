"""Testes "black box" contra o scoring-service JÁ RODANDO (docker compose up
-d) — cliente HTTP puro, sem TestClient/instância paralela da app."""

import os

import httpx
import pytest

SCORING_SERVICE_URL = os.environ.get("SCORING_SERVICE_URL", "http://localhost:8001")
API_KEY = os.environ.get("API_KEY", "dev-local-key")

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def client():
    with httpx.Client(base_url=SCORING_SERVICE_URL, timeout=5.0) as test_client:
        yield test_client


def test_health_ok(client):
    response = client.get("/health")
    assert response.status_code == 200


def test_ingest_event_rejects_without_api_key(client):
    response = client.post("/api/v1/events", json={"player_id": "p1", "event_type": "LOGIN"})
    assert response.status_code == 401


def test_ingest_event_persists_and_scores(client):
    payload = {
        "player_id": "test_player_events_api",
        "event_type": "BET_PLACED",
        "payload": {"device_fingerprint": "fp_test", "amount": 25.0},
    }
    response = client.post("/api/v1/events", json=payload, headers={"X-Api-Key": API_KEY})
    assert response.status_code == 202
    body = response.json()
    assert body["player_id"] == payload["player_id"]
    assert 0.0 <= body["score"] <= 100.0
    assert body["threshold"] == 75.0
