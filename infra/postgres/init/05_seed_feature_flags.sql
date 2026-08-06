-- Seed inicial das flags de risco. Pesos somam 1.0 quando todos os fatores
-- estão habilitados; o scoring engine renormaliza se algum fator for
-- desligado (ver scoring_engine.py).

INSERT INTO feature_flags.flags (key, value, description) VALUES
 ('risk.threshold.quarantine', '{"value": 75}', 'Score mínimo (0-100) para acionar a SAGA de quarentena'),
 ('risk.factors.device_fingerprint.enabled', '{"enabled": true, "weight": 0.3}', 'Fator: reincidência/reuso de device fingerprint'),
 ('risk.factors.velocity.enabled', '{"enabled": true, "weight": 0.3}', 'Fator: velocidade de ações do jogador'),
 ('risk.factors.choice_pattern.enabled', '{"enabled": true, "weight": 0.2}', 'Fator: padrão repetitivo/não-humano de escolhas'),
 ('risk.factors.account_correlation.enabled', '{"enabled": true, "weight": 0.2}', 'Fator: correlação entre contas (fingerprint/IP compartilhado)');
