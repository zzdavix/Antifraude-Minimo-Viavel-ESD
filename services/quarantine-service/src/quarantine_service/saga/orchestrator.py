import uuid
from datetime import datetime, timezone

from quarantine_service.acl import platform_backend_client
from quarantine_service.infrastructure import event_store_repo, outbox_repo, read_model_repo
from quarantine_service.infrastructure.db import session_scope
from quarantine_service.saga import steps

REASON_THRESHOLD_EXCEEDED = "RISK_THRESHOLD_EXCEEDED"


def run(score_event: dict) -> str:
    """SAGA Orchestration (ADR-002): o quarantine-service é o orquestrador
    central. Reage a um score que violou o threshold, tenta bloquear o
    jogador no Backend da Plataforma (via ACL + Circuit Breaker) e, em caso de
    falha, executa compensação (reverte a marcação interna) + aciona revisão
    manual do analista."""
    case_id = uuid.uuid4()
    player_id = score_event["player_id"]
    correlation_id = score_event.get("correlation_id", str(case_id))
    saga_state = [
        steps.saga_step(
            "INITIATED", "OK", f"score={score_event['score']} threshold={score_event['threshold']}"
        )
    ]

    with session_scope() as session:
        event_store_repo.append_event(
            session,
            aggregate_type="quarantine_case",
            aggregate_id=str(case_id),
            player_id=player_id,
            event_type="QUARANTINE_INITIATED",
            payload={"case_id": str(case_id), "score_event": score_event},
            metadata={"source_service": "quarantine-service", "correlation_id": correlation_id},
        )
        read_model_repo.upsert_case(
            session,
            case_id=case_id,
            player_id=player_id,
            status="PENDING_BLOCK",
            score_at_trigger=score_event["score"],
            reason=REASON_THRESHOLD_EXCEEDED,
            saga_state=saga_state,
        )

    result = platform_backend_client.block_player(
        player_id=player_id, reason=REASON_THRESHOLD_EXCEEDED, correlation_id=correlation_id
    )
    outcome = steps.decide_block_outcome(result, score_event)
    saga_state = [*saga_state, outcome["step"]]

    with session_scope() as session:
        event_type = "PLAYER_BLOCKED" if outcome["status"] == "BLOCKED" else "QUARANTINE_COMPENSATED"
        event_store_repo.append_event(
            session,
            aggregate_type="quarantine_case",
            aggregate_id=str(case_id),
            player_id=player_id,
            event_type=event_type,
            payload={"case_id": str(case_id), "result": result.model_dump()},
            metadata={"source_service": "quarantine-service", "correlation_id": correlation_id},
        )
        read_model_repo.upsert_case(
            session,
            case_id=case_id,
            player_id=player_id,
            status=outcome["status"],
            score_at_trigger=score_event["score"],
            reason=REASON_THRESHOLD_EXCEEDED,
            saga_state=saga_state,
        )

        alert_event = event_store_repo.append_event(
            session,
            aggregate_type="quarantine_case",
            aggregate_id=str(case_id),
            player_id=player_id,
            event_type="NOTIFICATION_REQUESTED",
            payload={"type": outcome["alert_type"], "message": outcome["message"]},
            metadata={"source_service": "quarantine-service", "correlation_id": correlation_id},
        )
        outbox_repo.write_outbox_message(
            session,
            alert_event,
            channel="stream:quarantine_alerts",
            payload={
                "type": outcome["alert_type"],
                "player_id": player_id,
                "case_id": str(case_id),
                "message": outcome["message"],
                "occurred_at": datetime.now(timezone.utc).isoformat(),
            },
        )

    return outcome["status"]
