# ADR-002 — Orquestração da Quarentena via SAGA (Orchestration Pattern)

**Status:** Aceito (submetido originalmente em `ADRs.pdf`, Projeto 02 — 10/07/2026)

## Contexto

Aplicar uma quarentena é um processo distribuído que envolve: calcular o risco (Scoring service),
avaliar regras (Quarantine service), restringir o usuário no Backend da Plataforma (sistema
externo) e alertar via Notification service. Como não existe uma transação ACID única entre o
motor antifraude e o backend da plataforma, falhas parciais podem deixar o sistema em estado
inconsistente (ex.: bloqueado no antifraude, mas ativo no jogo).

## Decisão

Implementar o fluxo de quarentena utilizando o Padrão SAGA (Orquestração), tendo o Quarantine
service como orquestrador centralizado:

1. O orquestrador reage ao evento de score atualizado (consumido do Redis Stream `scores`).
2. Caso o threshold seja violado, inicia a SAGA solicitando bloqueio ao Backend da Plataforma.
3. **Sucesso:** registra a confirmação (`PLAYER_BLOCKED`) e aciona o Notification service.
4. **Falha:** executa a **compensação** (reverte a marcação interna de quarentena, status
   `COMPENSATED`) e emite um alerta `MANUAL_REVIEW_REQUIRED` para intervenção manual do Analista
   de Fraude.

Cada passo é registrado em `saga_state` (JSONB) no read model `read_model.quarantine_queue`,
renderizado como linha do tempo no Painel Admin (`SagaTimeline.tsx`).

**Implementação:** `services/quarantine-service/.../saga/orchestrator.py` (fluxo),
`services/quarantine-service/.../saga/steps.py` (decisão de desfecho, testável isoladamente),
`services/quarantine-service/.../resilience/circuit_breaker.py` +
`services/quarantine-service/.../acl/platform_backend_client.py` (chamada protegida ao backend
externo — ver [ADR-003](./ADR-003-circuit-breaker-acl.md)).

## Consequências

**Positivas**
- Garante consistência eventual e resiliência a falhas parciais sem a necessidade de *two-phase
  commit* (2PC).
- O estado da quarentena fica visível e rastreável no Painel Admin.

**Negativas (trade-offs)**
- Acoplamento temporal: o orquestrador precisa conhecer os passos dos serviços envolvidos.
- Exige que as APIs do Backend da Plataforma sejam estritamente idempotentes (o
  `platform-backend-mock` simula isso: bloquear um `subject_id` já bloqueado é uma operação segura
  de repetir).
