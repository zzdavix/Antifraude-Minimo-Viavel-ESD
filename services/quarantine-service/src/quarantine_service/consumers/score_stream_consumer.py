import json
import threading

from quarantine_service.infrastructure.redis_client import redis_client
from quarantine_service.saga import orchestrator

STREAM_KEY = "scores"
GROUP_NAME = "quarantine-service"
CONSUMER_NAME = "quarantine-service-1"


class ScoreStreamConsumer:
    """Consome o stream 'scores' publicado pelo Transactional Outbox do
    scoring-service via consumer group Redis (XREADGROUP) — dá replay e
    at-least-once delivery nativamente, sem precisar de Celery/broker
    separado (ver ADR-006)."""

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
        self._thread = threading.Thread(target=self._run, daemon=True, name="score-stream-consumer")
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
                print(f"[score-stream-consumer] error: {exc}")
                self._stop_event.wait(1)

    def _poll_once(self) -> None:
        entries = redis_client.xreadgroup(
            GROUP_NAME, CONSUMER_NAME, {STREAM_KEY: ">"}, count=10, block=self._poll_timeout_ms
        )
        for _stream, messages in entries or []:
            for message_id, fields in messages:
                self._handle_message(message_id, fields)

    def _handle_message(self, message_id: str, fields: dict) -> None:
        try:
            score_event = json.loads(fields["data"])
            self._process(score_event)
        finally:
            redis_client.xack(STREAM_KEY, GROUP_NAME, message_id)

    def _process(self, score_event: dict) -> None:
        event_id = score_event.get("event_id")
        dedupe_key = f"dedupe:score:{event_id}"
        if not redis_client.set(dedupe_key, "1", nx=True, ex=3600):
            return  # já processado — garante idempotência do consumer
        if score_event.get("quarantine_triggered"):
            orchestrator.run(score_event)


consumer = ScoreStreamConsumer()
