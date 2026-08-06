"""E2E: publica um score já acima do threshold diretamente no stream 'scores'
(simulando o outbox relay do scoring-service) e verifica que o
score_stream_consumer do quarantine-service JÁ RODANDO (docker compose up -d)
aciona a SAGA e o caso aparece na fila com status BLOCKED (assumindo
platform-backend-mock saudável e em modo 'normal').

Roda como cliente HTTP/Redis "black box" contra o serviço real — não usa
TestClient, para não criar um segundo consumidor competindo no mesmo
consumer group Redis do processo já em execução.
"""

import json
import os
import time
import uuid

import httpx
import pytest
import redis

QUARANTINE_SERVICE_URL = os.environ.get("QUARANTINE_SERVICE_URL", "http://localhost:8002")
PLATFORM_BACKEND_URL = os.environ.get("PLATFORM_BACKEND_URL", "http://localhost:8003")
REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")

pytestmark = pytest.mark.integration


def test_high_score_event_triggers_saga_and_blocks_player():
    httpx.post(f"{PLATFORM_BACKEND_URL}/admin/chaos", json={"mode": "normal"}, timeout=3.0)

    redis_client = redis.Redis.from_url(REDIS_URL, decode_responses=True)
    player_id = f"e2e_block_{uuid.uuid4().hex[:8]}"
    score_event = {
        "event_id": str(uuid.uuid4()),
        "player_id": player_id,
        "score": 90.0,
        "risk_level": "CRITICAL",
        "factors": {},
        "threshold": 75,
        "quarantine_triggered": True,
        "occurred_at": "2026-08-06T12:00:00+00:00",
        "correlation_id": str(uuid.uuid4()),
    }
    redis_client.xadd("scores", {"data": json.dumps(score_event)})

    deadline = time.monotonic() + 10
    cases: list[dict] = []
    with httpx.Client(base_url=QUARANTINE_SERVICE_URL, timeout=5.0) as client:
        while time.monotonic() < deadline:
            cases = client.get(f"/api/v1/players/{player_id}/score").json()["cases"]
            if cases and cases[0]["status"] in {"BLOCKED", "COMPENSATED"}:
                break
            time.sleep(0.5)

    assert cases, "caso de quarentena não apareceu na fila a tempo"
    assert cases[0]["status"] == "BLOCKED"
    assert len(cases[0]["saga_state"]) >= 2
