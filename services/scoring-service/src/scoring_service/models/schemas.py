from datetime import datetime

from pydantic import BaseModel, Field


class EventPayload(BaseModel):
    device_fingerprint: str | None = None
    ip: str | None = None
    amount: float | None = None
    session_id: str | None = None
    extra: dict = Field(default_factory=dict)


class EventIn(BaseModel):
    player_id: str
    event_type: str
    occurred_at: datetime | None = None
    payload: EventPayload = Field(default_factory=EventPayload)


class ScoreOut(BaseModel):
    event_id: str
    player_id: str
    score: float
    risk_level: str
    factors: dict[str, float]
    threshold: float
    quarantine_triggered: bool
