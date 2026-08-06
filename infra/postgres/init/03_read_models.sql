-- Read Models (padrão CQRS)
-- Projeções derivadas do Event Store, otimizadas para leitura. Somente os
-- serviços de escrita (scoring-service, quarantine-service) projetam nestas
-- tabelas; o admin-panel e as queries do quarantine-service só leem daqui.

CREATE SCHEMA IF NOT EXISTS read_model;

CREATE TABLE read_model.player_risk_summary (
    player_id     TEXT PRIMARY KEY,
    last_score    NUMERIC(5,2) NOT NULL,
    risk_level    TEXT NOT NULL,             -- LOW | MEDIUM | HIGH | CRITICAL
    factors       JSONB NOT NULL,            -- breakdown por fator (explicabilidade)
    last_event_id UUID NOT NULL,
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE read_model.quarantine_queue (
    case_id           UUID PRIMARY KEY,
    player_id         TEXT NOT NULL,
    status            TEXT NOT NULL,         -- PENDING_BLOCK | BLOCKED | COMPENSATED | RELEASED | MANUAL_REVIEW
    score_at_trigger  NUMERIC(5,2) NOT NULL,
    reason            TEXT NOT NULL,
    saga_state        JSONB NOT NULL DEFAULT '[]',  -- [{step, status, at, detail}] -> timeline no admin-panel
    opened_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    closed_at         TIMESTAMPTZ,
    released_by       TEXT,
    released_reason   TEXT
);

CREATE INDEX idx_queue_status ON read_model.quarantine_queue (status, opened_at DESC);
CREATE INDEX idx_queue_player ON read_model.quarantine_queue (player_id);
