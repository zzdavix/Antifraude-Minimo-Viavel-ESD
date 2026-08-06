import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from quarantine_service.models.db_models import EventModel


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
