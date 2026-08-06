import uuid

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import select

from quarantine_service.config import settings
from quarantine_service.infrastructure import feature_flag_repo, read_model_repo
from quarantine_service.infrastructure.db import session_scope
from quarantine_service.models.db_models import EventModel, QuarantineCaseModel

router = APIRouter()


def _case_to_dict(case: QuarantineCaseModel) -> dict:
    return {
        "case_id": str(case.case_id),
        "player_id": case.player_id,
        "status": case.status,
        "score_at_trigger": float(case.score_at_trigger),
        "reason": case.reason,
        "saga_state": case.saga_state,
        "opened_at": case.opened_at.isoformat(),
        "closed_at": case.closed_at.isoformat() if case.closed_at else None,
        "released_by": case.released_by,
        "released_reason": case.released_reason,
    }


@router.get("/api/v1/flags")
def list_flags() -> dict:
    with session_scope() as session:
        return feature_flag_repo.get_flags(session, settings.feature_flag_cache_ttl_seconds)


@router.get("/api/v1/quarantine/queue")
def get_queue(status: str | None = Query(default=None), limit: int = Query(default=50, le=200)) -> list[dict]:
    with session_scope() as session:
        cases = read_model_repo.get_queue(session, status, limit)
        return [_case_to_dict(case) for case in cases]


@router.get("/api/v1/quarantine/{case_id}")
def get_case(case_id: uuid.UUID) -> dict:
    with session_scope() as session:
        case = read_model_repo.get_case(session, case_id)
        if case is None:
            raise HTTPException(status_code=404, detail="case not found")
        return _case_to_dict(case)


@router.get("/api/v1/players/{player_id}/score")
def get_player_score(player_id: str) -> dict:
    with session_scope() as session:
        cases = read_model_repo.get_queue_for_player(session, player_id)
        return {"player_id": player_id, "cases": [_case_to_dict(case) for case in cases]}


@router.get("/api/v1/players/{player_id}/history")
def get_player_history(player_id: str, limit: int = Query(default=50, le=500)) -> list[dict]:
    with session_scope() as session:
        stmt = (
            select(EventModel)
            .where(EventModel.player_id == player_id)
            .order_by(EventModel.occurred_at.desc())
            .limit(limit)
        )
        events = session.scalars(stmt).all()
        return [
            {
                "event_id": str(event.event_id),
                "event_type": event.event_type,
                "aggregate_type": event.aggregate_type,
                "payload": event.payload,
                "occurred_at": event.occurred_at.isoformat(),
            }
            for event in events
        ]
