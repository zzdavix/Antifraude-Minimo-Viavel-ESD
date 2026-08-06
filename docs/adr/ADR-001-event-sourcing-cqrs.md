# ADR-001 — Event Sourcing + CQRS como base do pipeline de Scoring e Quarentena

**Status:** Aceito (submetido originalmente em `ADRs.pdf`, Projeto 02 — 10/07/2026)

## Contexto

O sistema possui duas necessidades conflitantes:

1. **Escrita de alta frequência:** registrar cada ação granular do jogador (login, apostas, troca de device).
2. **Leitura de baixíssima latência:** consultas em tempo real pelo Quarantine service e pelo Painel Admin.

Um modelo CRUD tradicional (atualizar o score em uma única tabela) otimizaria a leitura, mas
destruiria o histórico de eventos, inviabilizando a auditoria das ações (explicabilidade da
fraude) e a simulação de cenários (bots, multi-contas).

## Decisão

Adotar **Event Sourcing** e **CQRS** para separar as operações:

- **Escrita (Command):** o Scoring service e o Quarantine service persistem os eventos imutáveis
  diretamente no Event Store (PostgreSQL) via chamadas SQL. A fila de mensagens é dedicada à
  comunicação assíncrona entre os domínios — o Scoring publica o cálculo de risco e o Quarantine o
  consome de forma desacoplada.
- **Leitura (Query):** o sistema utiliza projeções derivadas do Event Store (`read_model.*`) para
  alimentar análises rápidas do Painel Admin e fundamentar as decisões de quarentena.

O Scoring service não armazena um "score final" mutável; ele deriva o score processando uma janela
de eventos (`scoring_engine.compute_risk_score`, alimentado pelo histórico lido de
`event_store.events`).

**Implementação:** `infra/postgres/init/01_event_store.sql` (tabela append-only + trigger que
bloqueia UPDATE/DELETE), `infra/postgres/init/03_read_models.sql` (projeções),
`services/scoring-service/.../infrastructure/event_store_repo.py`,
`services/quarantine-service/.../infrastructure/read_model_repo.py`.

## Consequências

**Positivas**
- Auditoria total (rastreabilidade exigida para contestação).
- Facilidade na simulação de cenários injetando sequências de eventos no Event Store
  (`scripts/scenarios/`).
- Desacoplamento de performance entre a ingestão de eventos e a leitura.

**Negativas (trade-offs)**
- Aumento da complexidade operacional (versionamento de eventos e snapshots).
- Consistência eventual leve entre escrita e leitura — mitigada pelo Transactional Outbox
  ([ADR-005](./ADR-005-transactional-outbox.md)).
