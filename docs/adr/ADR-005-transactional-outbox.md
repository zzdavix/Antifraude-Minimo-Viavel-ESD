# ADR-005 — Transactional Outbox para atomicidade Event Store ↔ fila

**Status:** Aceito

## Contexto

O ADR-001 assume como trade-off uma "consistência eventual leve entre escrita e leitura". Uma
lacuna concreta dessa consistência: se um serviço grava um evento no Event Store e, em seguida,
falha antes de publicar a mensagem correspondente na fila (Redis Stream), o evento existe mas
nunca é processado pelo consumidor downstream — um caso clássico de *dual write* sem garantias.
Isso é especialmente crítico no caminho Scoring → Quarantine: um score de risco alto que nunca
chega ao orquestrador da SAGA significa um jogador fraudulento que nunca é colocado em quarentena.

## Decisão

Adotar o padrão **Transactional Outbox**: a escrita do evento em `event_store.events` e da
mensagem correspondente em `outbox.messages` acontece na **mesma transação SQL** (mesma sessão,
mesmo commit). Um relay assíncrono, rodando em thread própria dentro de cada serviço
(`OutboxRelay`), varre `outbox.messages` com `status = 'PENDING'` fora dessa transação, publica no
Redis Stream correspondente (`XADD`) e marca `DISPATCHED` — com `SELECT ... FOR UPDATE SKIP
LOCKED` para segurança caso o serviço rode com múltiplas réplicas no futuro.

Se a publicação no Redis falhar, a mensagem permanece `PENDING` (ou `FAILED` após 5 tentativas,
registrando o erro em `last_error`) e é reprocessada no próximo ciclo do relay — o evento em si
nunca é perdido, porque já está persistido de forma imutável no Event Store antes de qualquer
tentativa de publicação.

**Implementação:** `infra/postgres/init/02_outbox.sql`,
`services/scoring-service/.../infrastructure/outbox_repo.py` +
`.../infrastructure/outbox_relay.py`, mesmo padrão replicado em
`services/quarantine-service/.../infrastructure/` (para o stream `quarantine_alerts`, consumido
pelo `AlertDispatcher` que encaminha ao notification-service).

## Consequências

**Positivas**
- Fecha a lacuna de "consistência eventual leve" citada no ADR-001 com uma garantia concreta:
  todo evento relevante eventualmente chega à fila, mesmo sob falha do relay ou do Redis.
- Não depende de um broker transacional (Kafka Transactions, etc.) — funciona com o Postgres e o
  Redis já presentes no stack.

**Negativas (trade-offs)**
- Introduz latência de publicação equivalente ao intervalo de poll do relay (`0.5s` por padrão).
- Mais uma tabela e um processo em background por serviço para operar/monitorar.
