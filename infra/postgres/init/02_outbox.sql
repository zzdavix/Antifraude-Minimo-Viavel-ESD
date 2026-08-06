-- Transactional Outbox (ADR-005)
-- Garante atomicidade entre "gravar evento no Event Store" e "publicar na fila":
-- o serviço grava a linha em event_store.events e a linha correspondente em
-- outbox.messages na MESMA transação SQL. Um relay assíncrono (fora da
-- transação) lê PENDING, publica no Redis Stream e marca DISPATCHED.

CREATE SCHEMA IF NOT EXISTS outbox;

CREATE TABLE outbox.messages (
    id            BIGSERIAL PRIMARY KEY,
    event_id      UUID NOT NULL REFERENCES event_store.events(event_id),
    channel       TEXT NOT NULL,             -- 'stream:scores' | 'stream:quarantine_alerts'
    payload       JSONB NOT NULL,
    status        TEXT NOT NULL DEFAULT 'PENDING',  -- PENDING | DISPATCHED | FAILED
    attempts      INT NOT NULL DEFAULT 0,
    last_error    TEXT,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    dispatched_at TIMESTAMPTZ
);

CREATE INDEX idx_outbox_pending ON outbox.messages (status, created_at) WHERE status = 'PENDING';
