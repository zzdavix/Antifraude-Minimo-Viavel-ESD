# ADR-003 — Circuit Breaker + Anti-corruption Layer na integração com o Backend da Plataforma

**Status:** Aceito

## Contexto

O passo `BLOCK_PLATFORM` da SAGA ([ADR-002](./ADR-002-saga-orchestration.md)) depende de uma
chamada síncrona HTTP a um sistema externo — o Backend da Plataforma de jogos. Dois problemas
distintos precisavam de solução:

1. **Resiliência:** se o Backend da Plataforma cair ou ficar lento, chamadas repetidas e
   bloqueantes do orquestrador podem esgotar conexões/threads e degradar o próprio
   quarantine-service (falha em cascata).
2. **Acoplamento de modelo:** o contrato externo do Backend da Plataforma (nomes de campos,
   vocabulário de domínio) não deve vazar para dentro do domínio antifraude, sob risco de qualquer
   mudança no sistema legado se propagar por toda a base de código.

## Decisão

- **Circuit Breaker** (`pybreaker`): toda chamada ao Backend da Plataforma passa por um
  `CircuitBreaker(fail_max=3, reset_timeout=15)`. Após 3 falhas consecutivas o circuito abre e as
  chamadas seguintes falham imediatamente (`CircuitBreakerError`) sem tocar a rede, até o
  `reset_timeout` expirar e o circuito testar novamente em `half-open`. Um `AuditListener` grava
  toda mudança de estado (`CIRCUIT_OPENED`/`CIRCUIT_CLOSED`/`CIRCUIT_HALF_OPENED`) como evento
  imutável no Event Store, conectando o Circuit Breaker de volta ao Event Sourcing
  ([ADR-001](./ADR-001-event-sourcing-cqrs.md)) para auditoria.
- **Anti-corruption Layer**: o módulo `acl/platform_backend_client.py` (função
  `translate_block_request`) traduz o modelo interno (`reason`, `correlation_id`) para o contrato
  externo (`motive_code`, `correlation_ref`, `subject_id`) antes de qualquer chamada HTTP. O
  `platform-backend-mock` foi desenhado com nomes de campo deliberadamente diferentes do modelo
  interno exatamente para forçar essa tradução a ser real, não um passthrough.

**Implementação:** `services/quarantine-service/.../resilience/circuit_breaker.py`,
`services/quarantine-service/.../acl/contracts.py`,
`services/quarantine-service/.../acl/platform_backend_client.py`,
`services/platform-backend-mock/main.py` (inclui `/admin/chaos` para forçar falha determinística
nos testes de resiliência).

## Consequências

**Positivas**
- Falha do sistema externo não derruba nem trava o orquestrador — degrada graciosamente para o
  caminho de compensação da SAGA.
- Mudanças no contrato do Backend da Plataforma ficam isoladas em um único módulo (`acl/`).
- O estado do breaker é observável via `GET /health` e auditável via Event Store.

**Negativas (trade-offs)**
- Timeout do circuito (`reset_timeout=15s`) é um valor fixo de MVP; em produção precisaria ser
  calibrado com dados reais de latência/disponibilidade do backend real.
- Falsos positivos são possíveis: uma falha transitória isolada (não relacionada a uma queda real)
  ainda conta para o `fail_max`.
