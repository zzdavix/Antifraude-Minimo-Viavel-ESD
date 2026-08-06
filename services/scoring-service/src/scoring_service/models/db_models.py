import uuid
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, FetchedValue, ForeignKey, Numeric, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class EventModel(Base):
    """Event Store (Event Sourcing) — append-only, ver trigger em 01_event_store.sql."""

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
    """Transactional Outbox — gravado na mesma transação do EventModel correspondente."""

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


class PlayerRiskSummaryModel(Base):
    """Read model (CQRS) — projeção derivada do Event Store, consumida pelo quarantine-service e admin-panel."""

    __tablename__ = "player_risk_summary"
    __table_args__ = {"schema": "read_model"}

    player_id: Mapped[str] = mapped_column(String, primary_key=True)
    last_score: Mapped[float] = mapped_column(Numeric(5, 2))
    risk_level: Mapped[str] = mapped_column(String)
    factors: Mapped[dict] = mapped_column(JSONB)
    last_event_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
