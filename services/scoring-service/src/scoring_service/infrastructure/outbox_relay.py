import json
import threading
from datetime import datetime, timezone

from sqlalchemy import select

from scoring_service.config import settings
from scoring_service.infrastructure.db import session_scope
from scoring_service.infrastructure.redis_client import redis_client
from scoring_service.models.db_models import OutboxMessageModel


class OutboxRelay:
    """Transactional Outbox — segunda metade do padrão: um relay fora da
    transação de escrita lê mensagens PENDING e publica no Redis Stream,
    marcando DISPATCHED. Roda em thread própria para não bloquear o event loop
    do FastAPI nem depender de um worker/broker externo (Celery)."""

    def __init__(self, poll_interval: float) -> None:
        self._poll_interval = poll_interval
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, daemon=True, name="outbox-relay")
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=5)

    def _run(self) -> None:
        while not self._stop_event.is_set():
            try:
                self._dispatch_batch()
            except Exception as exc:
                print(f"[outbox-relay] error: {exc}")
            self._stop_event.wait(self._poll_interval)

    def _dispatch_batch(self) -> None:
        with session_scope() as session:
            stmt = (
                select(OutboxMessageModel)
                .where(OutboxMessageModel.status == "PENDING")
                .order_by(OutboxMessageModel.id)
                .limit(50)
                .with_for_update(skip_locked=True)
            )
            for message in session.scalars(stmt):
                stream_key = message.channel.removeprefix("stream:")
                try:
                    redis_client.xadd(stream_key, {"data": json.dumps(message.payload, default=str)})
                    message.status = "DISPATCHED"
                    message.dispatched_at = datetime.now(timezone.utc)
                except Exception as exc:
                    message.attempts += 1
                    message.last_error = str(exc)
                    if message.attempts >= 5:
                        message.status = "FAILED"


relay = OutboxRelay(poll_interval=settings.outbox_poll_interval_seconds)
