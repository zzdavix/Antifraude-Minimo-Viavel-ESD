"""Testes "black box" contra o scoring-service JÁ RODANDO (docker compose up
-d): posta um evento via HTTP e verifica que o Transactional Outbox relay
(rodando dentro do processo real) despacha a mensagem para o Redis Stream
'scores' — sem TestClient/instância paralela da app."""

import json
import os
import time

import httpx
import pytest
import redis

SCORING_SERVICE_URL = os.environ.get("SCORING_SERVICE_URL", "http://localhost:8001")
REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
API_KEY = os.environ.get("API_KEY", "dev-local-key")

pytestmark = pytest.mark.integration


def test_outbox_message_is_dispatched_to_redis_stream():
    redis_client = redis.Redis.from_url(REDIS_URL, decode_responses=True)
    player_id = f"outbox_test_{int(time.time() * 1000)}"

    with httpx.Client(base_url=SCORING_SERVICE_URL, timeout=5.0) as client:
        response = client.post(
            "/api/v1/events",
            json={"player_id": player_id, "event_type": "LOGIN", "payload": {}},
            headers={"X-Api-Key": API_KEY},
        )
        assert response.status_code == 202
        event_id = response.json()["event_id"]

    deadline = time.monotonic() + 5
    matching: list = []
    while time.monotonic() < deadline and not matching:
        entries = redis_client.xrange("scores", count=200)
        matching = [entry for entry in entries if json.loads(entry[1]["data"])["event_id"] == event_id]
        if not matching:
            time.sleep(0.3)

    assert matching, "mensagem não encontrada no Redis Stream 'scores' a tempo"
