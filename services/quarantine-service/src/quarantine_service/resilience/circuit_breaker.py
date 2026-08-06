import pybreaker

from quarantine_service.config import settings
from quarantine_service.infrastructure.db import session_scope
from quarantine_service.infrastructure.event_store_repo import append_event


_EVENT_TYPE_BY_STATE = {
    "open": "CIRCUIT_OPENED",
    "closed": "CIRCUIT_CLOSED",
    "half-open": "CIRCUIT_HALF_OPENED",
}


class AuditListener(pybreaker.CircuitBreakerListener):
    """Conecta o Circuit Breaker de volta ao Event Sourcing: toda mudança de
    estado (closed -> open -> half-open -> closed) vira um evento imutável,
    permitindo auditar quando/por que o breaker abriu."""

    def state_change(self, cb, old_state, new_state) -> None:
        event_type = _EVENT_TYPE_BY_STATE.get(new_state.name, f"CIRCUIT_{new_state.name.upper()}")
        with session_scope() as session:
            append_event(
                session,
                aggregate_type="circuit_breaker",
                aggregate_id="platform-backend",
                player_id="system",
                event_type=event_type,
                payload={
                    "old_state": old_state.name if old_state else None,
                    "new_state": new_state.name,
                    "fail_counter": cb.fail_counter,
                },
                metadata={"source_service": "quarantine-service"},
            )


breaker = pybreaker.CircuitBreaker(
    fail_max=settings.circuit_breaker_fail_max,
    reset_timeout=settings.circuit_breaker_reset_timeout,
    listeners=[AuditListener()],
)
