# ADRs — Motor de Antifraude (POC 2)

Architecture Decision Records completos do projeto. Os dois primeiros (ADR-001 e ADR-002) foram
originalmente submetidos em `ADRs.pdf` (Projeto 02, 10/07/2026) e estão reproduzidos aqui sem
mudança de conteúdo para manter todas as decisões em um único lugar, junto com os cinco novos
ADRs escritos durante a implementação (Projeto 03).

| ADR | Título | Status |
|---|---|---|
| [ADR-001](./ADR-001-event-sourcing-cqrs.md) | Event Sourcing + CQRS como base do pipeline de Scoring e Quarentena | Aceito |
| [ADR-002](./ADR-002-saga-orchestration.md) | Orquestração da Quarentena via SAGA (Orchestration Pattern) | Aceito |
| [ADR-003](./ADR-003-circuit-breaker-acl.md) | Circuit Breaker + Anti-corruption Layer na integração com o Backend da Plataforma | Aceito |
| [ADR-004](./ADR-004-feature-flag.md) | Feature Flag com tabela própria em vez de Unleash self-hosted | Aceito |
| [ADR-005](./ADR-005-transactional-outbox.md) | Transactional Outbox para atomicidade Event Store ↔ fila | Aceito |
| [ADR-006](./ADR-006-redis-streams.md) | Redis Streams em vez de Celery para a mensageria assíncrona | Aceito |
| [ADR-007](./ADR-007-notification-sem-email.md) | Notification service como log/histórico consultável, sem envio de e-mail | Aceito |
