import json
import threading

import httpx

from quarantine_service.config import settings
from quarantine_service.infrastructure.redis_client import redis_client

STREAM_KEY = "quarantine_alerts"
GROUP_NAME = "quarantine-service-alerts"
CONSUMER_NAME = "quarantine-service-alerts-1"


class AlertDispatcher:
    """Consome o stream 'quarantine_alerts' (alimentado pelo Transactional
    Outbox do orquestrador da SAGA) e encaminha via HTTP para o
    notification-service — mantém o notification-service como um receptor
    REST simples, sem acoplar ao Redis."""

    def __init__(self, poll_timeout_ms: int = 2000) -> None:
        self._poll_timeout_ms = poll_timeout_ms
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def _ensure_group(self) -> None:
        try:
            redis_client.xgroup_create(STREAM_KEY, GROUP_NAME, id="0", mkstream=True)
        except Exception as exc:
            if "BUSYGROUP" not in str(exc):
                raise

    def start(self) -> None:
        self._ensure_group()
        self._thread = threading.Thread(target=self._run, daemon=True, name="alert-dispatcher")
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=5)

    def _run(self) -> None:
        while not self._stop_event.is_set():
            try:
                self._poll_once()
            except Exception as exc:
                print(f"[alert-dispatcher] error: {exc}")
                self._stop_event.wait(1)

    def _poll_once(self) -> None:
        entries = redis_client.xreadgroup(
            GROUP_NAME, CONSUMER_NAME, {STREAM_KEY: ">"}, count=10, block=self._poll_timeout_ms
        )
        for _stream, messages in entries or []:
            for message_id, fields in messages:
                self._forward(json.loads(fields["data"]))
                redis_client.xack(STREAM_KEY, GROUP_NAME, message_id)

    def _forward(self, alert: dict) -> None:
        try:
            with httpx.Client(base_url=settings.notification_service_url, timeout=3.0) as client:
                client.post("/api/v1/notifications", json=alert)
        except httpx.HTTPError as exc:
            print(f"[alert-dispatcher] failed to reach notification-service: {exc}")


dispatcher = AlertDispatcher()
