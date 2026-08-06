-- Event Store (padrão Event Sourcing — ADR-001)
-- Tabela append-only: nenhuma linha é alterada ou apagada depois de gravada.
-- O histórico completo de um jogador é reconstruído lendo esta tabela, nunca
-- por um "score final" mutável.

CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE SCHEMA IF NOT EXISTS event_store;

CREATE TABLE event_store.events (
    event_id       UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    aggregate_type TEXT NOT NULL,           -- 'player' | 'quarantine_case' | 'circuit_breaker'
    aggregate_id   TEXT NOT NULL,
    player_id      TEXT NOT NULL,           -- denormalizado para filtro rápido mesmo em eventos de quarentena
    event_type     TEXT NOT NULL,           -- LOGIN, BET_PLACED, DEVICE_CHANGED, SCORE_CALCULATED,
                                             -- QUARANTINE_INITIATED, PLAYER_BLOCKED, QUARANTINE_COMPENSATED,
                                             -- QUARANTINE_RELEASED, CIRCUIT_OPENED, CIRCUIT_CLOSED, ...
    payload        JSONB NOT NULL,
    metadata       JSONB NOT NULL DEFAULT '{}',  -- correlation_id, causation_id, source_service
    sequence_no    BIGSERIAL,
    occurred_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    recorded_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_events_player_occurred ON event_store.events (player_id, occurred_at);
CREATE INDEX idx_events_aggregate ON event_store.events (aggregate_type, aggregate_id, sequence_no);
CREATE INDEX idx_events_type ON event_store.events (event_type);

-- Imutabilidade real: qualquer tentativa de UPDATE/DELETE falha explicitamente.
CREATE OR REPLACE FUNCTION event_store.prevent_mutation() RETURNS TRIGGER AS $$
BEGIN
    RAISE EXCEPTION 'event_store.events é append-only: UPDATE/DELETE não são permitidos (event_id=%)',
        COALESCE(OLD.event_id, NULL);
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_events_immutable
    BEFORE UPDATE OR DELETE ON event_store.events
    FOR EACH ROW EXECUTE FUNCTION event_store.prevent_mutation();
