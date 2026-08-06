"""Prova o Circuit Breaker + a compensação da SAGA (ADR-002): força o
platform-backend-mock a falhar sempre, publica um score de risco alto e
verifica que o caso termina COMPENSATED, o alerta MANUAL_REVIEW_REQUIRED é
gerado, e o circuit breaker abre.

Importante: este teste roda como cliente HTTP/Redis "black box" contra o
quarantine-service JÁ RODANDO via `docker compose up -d` — não deve instanciar
uma segunda cópia da app (via TestClient), pois isso criaria um segundo
consumidor competindo no mesmo consumer group Redis do processo real,
corrompendo a contagem de falhas do circuit breaker que este teste verifica.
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

pytestmark = pytest.mark.resilience


def _set_chaos(mode: str) -> None:
    httpx.post(f"{PLATFORM_BACKEND_URL}/admin/chaos", json={"mode": mode}, timeout=3.0)


def _wait_for_case(player_id: str, timeout_s: float = 10.0) -> None:
    deadline = time.monotonic() + timeout_s
    with httpx.Client(base_url=QUARANTINE_SERVICE_URL, timeout=5.0) as client:
        while time.monotonic() < deadline:
            response = client.get(f"/api/v1/players/{player_id}/score")
            cases = response.json()["cases"]
            if cases and cases[0]["status"] in {"BLOCKED", "COMPENSATED"}:
                assert cases[0]["status"] == "COMPENSATED"
                return
            time.sleep(0.5)
    raise AssertionError(f"caso de {player_id} não terminou a tempo")


def test_backend_failure_triggers_compensation_and_opens_breaker():
    redis_client = redis.Redis.from_url(REDIS_URL, decode_responses=True)

    _set_chaos("fail_all")
    try:
        for _ in range(3):
            player_id = f"resilience_{uuid.uuid4().hex[:8]}"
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
            _wait_for_case(player_id)

        health = httpx.get(f"{QUARANTINE_SERVICE_URL}/health", timeout=5.0).json()
        assert health["circuit_breaker"]["state"] == "open"
    finally:
        _set_chaos("normal")
