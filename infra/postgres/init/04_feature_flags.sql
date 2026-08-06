-- Feature Flags (ADR-004)
-- Implementação própria (tabela + cache TTL em memória nos serviços) em vez
-- de Unleash self-hosted, para reduzir tempo de setup do MVP. Ver ADR-004
-- para o trade-off completo.

CREATE SCHEMA IF NOT EXISTS feature_flags;

CREATE TABLE feature_flags.flags (
    key         TEXT PRIMARY KEY,   -- 'risk.threshold.quarantine', 'risk.factors.device_fingerprint.enabled', ...
    value       JSONB NOT NULL,     -- {"value": 75} | {"enabled": true, "weight": 0.3}
    description TEXT,
    updated_by  TEXT,
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
