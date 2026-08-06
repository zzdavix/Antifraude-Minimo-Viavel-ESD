import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from scoring_service.models.db_models import EventModel


def append_event(
    session: Session,
    *,
    aggregate_type: str,
    aggregate_id: str,
    player_id: str,
    event_type: str,
    payload: dict,
    metadata: dict,
    occurred_at: datetime | None = None,
) -> EventModel:
    event = EventModel(
        event_id=uuid.uuid4(),
        aggregate_type=aggregate_type,
        aggregate_id=aggregate_id,
        player_id=player_id,
        event_type=event_type,
        payload=payload,
        metadata_=metadata,
        occurred_at=occurred_at or datetime.now(timezone.utc),
    )
    session.add(event)
    session.flush()
    return event


def get_recent_player_events(session: Session, player_id: str, limit: int) -> list[EventModel]:
    stmt = (
        select(EventModel)
        .where(EventModel.player_id == player_id, EventModel.aggregate_type == "player")
        .order_by(EventModel.occurred_at.desc())
        .limit(limit)
    )
    return list(session.scalars(stmt))


def get_related_player_ids(
    session: Session,
    *,
    device_fingerprint: str | None,
    ip: str | None,
    exclude_player_id: str,
    window_seconds: int,
    occurred_at: datetime,
) -> list[str]:
    conditions = []
    if device_fingerprint:
        conditions.append(EventModel.payload["device_fingerprint"].astext == device_fingerprint)
    if ip:
        conditions.append(EventModel.payload["ip"].astext == ip)
    if not conditions:
        return []

    window_start = occurred_at - timedelta(seconds=window_seconds)
    stmt = select(EventModel.player_id.distinct()).where(
        EventModel.aggregate_type == "player",
        EventModel.player_id != exclude_player_id,
        EventModel.occurred_at >= window_start,
        or_(*conditions),
    )
    return list(session.scalars(stmt))
