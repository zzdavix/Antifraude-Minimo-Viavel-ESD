from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException

from scoring_service.config import settings
from scoring_service.domain.scoring_engine import PlayerHistory, compute_risk_score
from scoring_service.infrastructure import event_store_repo, feature_flag_repo, outbox_repo
from scoring_service.infrastructure.db import session_scope
from scoring_service.models.db_models import PlayerRiskSummaryModel
from scoring_service.models.schemas import EventIn, ScoreOut

router = APIRouter()


def require_api_key(x_api_key: str = Header(default="")) -> None:
    if x_api_key != settings.api_key:
        raise HTTPException(status_code=401, detail="invalid or missing X-Api-Key")


@router.post(
    "/api/v1/events",
    response_model=ScoreOut,
    status_code=202,
    dependencies=[Depends(require_api_key)],
)
def ingest_event(event_in: EventIn) -> ScoreOut:
    occurred_at = event_in.occurred_at or datetime.now(timezone.utc)
    if occurred_at.tzinfo is None:
        occurred_at = occurred_at.replace(tzinfo=timezone.utc)

    with session_scope() as session:
        flags = feature_flag_repo.get_flags(session, settings.feature_flag_cache_ttl_seconds)

        history_rows = event_store_repo.get_recent_player_events(
            session, event_in.player_id, settings.history_window_size
        )
        related_player_ids = event_store_repo.get_related_player_ids(
            session,
            device_fingerprint=event_in.payload.device_fingerprint,
            ip=event_in.payload.ip,
            exclude_player_id=event_in.player_id,
            window_seconds=settings.related_account_window_seconds,
            occurred_at=occurred_at,
        )

        history = PlayerHistory(
            fingerprints=[row.payload.get("device_fingerprint") for row in history_rows],
            timestamps=[row.occurred_at for row in history_rows],
            amounts=[row.payload.get("amount") for row in history_rows if row.payload.get("amount") is not None],
            related_player_ids=related_player_ids,
        )

        result = compute_risk_score(
            player_id=event_in.player_id,
            device_fingerprint_value=event_in.payload.device_fingerprint,
            occurred_at=occurred_at,
            amount=event_in.payload.amount,
            history=history,
            flags=flags,
        )

        player_event = event_store_repo.append_event(
            session,
            aggregate_type="player",
            aggregate_id=event_in.player_id,
            player_id=event_in.player_id,
            event_type=event_in.event_type,
            payload=event_in.payload.model_dump(),
            metadata={"source_service": "scoring-service"},
            occurred_at=occurred_at,
        )

        score_event = event_store_repo.append_event(
            session,
            aggregate_type="player",
            aggregate_id=event_in.player_id,
            player_id=event_in.player_id,
            event_type="SCORE_CALCULATED",
            payload={
                "score": result.score,
                "risk_level": result.risk_level,
                "factors": result.factors,
                "threshold": result.threshold,
                "quarantine_triggered": result.quarantine_triggered,
                "source_event_id": str(player_event.event_id),
            },
            metadata={"source_service": "scoring-service", "correlation_id": str(player_event.event_id)},
            occurred_at=occurred_at,
        )

        summary = session.get(PlayerRiskSummaryModel, event_in.player_id)
        if summary is None:
            summary = PlayerRiskSummaryModel(player_id=event_in.player_id)
            session.add(summary)
        summary.last_score = result.score
        summary.risk_level = result.risk_level
        summary.factors = result.factors
        summary.last_event_id = score_event.event_id

        outbox_repo.write_outbox_message(
            session,
            score_event,
            channel="stream:scores",
            payload={
                "event_id": str(score_event.event_id),
                "player_id": event_in.player_id,
                "score": result.score,
                "risk_level": result.risk_level,
                "factors": result.factors,
                "threshold": result.threshold,
                "quarantine_triggered": result.quarantine_triggered,
                "occurred_at": occurred_at.isoformat(),
                "correlation_id": str(player_event.event_id),
            },
        )

        return ScoreOut(
            event_id=str(score_event.event_id),
            player_id=event_in.player_id,
            score=result.score,
            risk_level=result.risk_level,
            factors=result.factors,
            threshold=result.threshold,
            quarantine_triggered=result.quarantine_triggered,
        )
