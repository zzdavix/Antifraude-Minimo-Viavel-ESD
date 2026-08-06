from sqlalchemy.orm import Session

from quarantine_service.models.db_models import EventModel, OutboxMessageModel


def write_outbox_message(session: Session, event: EventModel, *, channel: str, payload: dict) -> OutboxMessageModel:
    message = OutboxMessageModel(event_id=event.event_id, channel=channel, payload=payload)
    session.add(message)
    session.flush()
    return message
