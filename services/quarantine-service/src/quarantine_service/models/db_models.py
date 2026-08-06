import uuid
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, FetchedValue, ForeignKey, Numeric, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class EventModel(Base):
    """Event Store (Event Sourcing) — mesmo append-only do scoring-service;
    aqui os agregados são 'quarantine_case' e 'circuit_breaker'."""

    __tablename__ = "events"
    __table_args__ = {"schema": "event_store"}

    event_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    aggregate_type: Mapped[str] = mapped_column(String)
    aggregate_id: Mapped[str] = mapped_column(String)
    player_id: Mapped[str] = mapped_column(String)
    event_type: Mapped[str] = mapped_column(String)
    payload: Mapped[dict] = mapped_column(JSONB)
    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, default=dict)
    # sequence_no é BIGSERIAL no schema (server-side). server_default=FetchedValue()
    # diz ao SQLAlchemy para NÃO enviar essa coluna no INSERT e buscar o valor
    # gerado pelo Postgres depois — sem isso ele manda NULL explicitamente e
    # viola o NOT NULL do BIGSERIAL.
    sequence_no: Mapped[int] = mapped_column(BigInteger, server_default=FetchedValue())
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class OutboxMessageModel(Base):
    __tablename__ = "messages"
    __table_args__ = {"schema": "outbox"}

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    event_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("event_store.events.event_id"))
    channel: Mapped[str] = mapped_column(String)
    payload: Mapped[dict] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(String, default="PENDING")
    attempts: Mapped[int] = mapped_column(default=0)
    last_error: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    dispatched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class FeatureFlagModel(Base):
    __tablename__ = "flags"
    __table_args__ = {"schema": "feature_flags"}

    key: Mapped[str] = mapped_column(String, primary_key=True)
    value: Mapped[dict] = mapped_column(JSONB)
    description: Mapped[str | None] = mapped_column(String, nullable=True)
    updated_by: Mapped[str | None] = mapped_column(String, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class QuarantineCaseModel(Base):
    """Read model (CQRS) que alimenta a fila do admin-panel e a SagaTimeline —
    saga_state guarda o histórico de passos da orquestração (ver saga/steps.py)."""

    __tablename__ = "quarantine_queue"
    __table_args__ = {"schema": "read_model"}

    case_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    player_id: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(String)
    score_at_trigger: Mapped[float] = mapped_column(Numeric(5, 2))
    reason: Mapped[str] = mapped_column(String)
    saga_state: Mapped[list] = mapped_column(JSONB, default=list)
    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    released_by: Mapped[str | None] = mapped_column(String, nullable=True)
    released_reason: Mapped[str | None] = mapped_column(String, nullable=True)
