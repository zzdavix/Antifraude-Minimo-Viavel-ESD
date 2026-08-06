# ADR-006 — Redis Streams em vez de Celery para a mensageria assíncrona

**Status:** Aceito

## Contexto

Os documentos de Projeto 02 têm uma inconsistência técnica entre si: o `ADR-001` (`ADRs.pdf`)
descreve "Redis Pub/Sub e Celery" para a comunicação assíncrona entre Scoring e Quarantine,
enquanto o `Stack_Tecnologico_Antifraude.pdf` especifica "Redis Streams + Celery". Na prática,
Celery com broker Redis não consome Streams nativamente (usa filas internas próprias baseadas em
listas/BRPOP) — ou seja, "Streams + Celery" tal como descrito não é uma combinação direta sem uma
camada extra de integração.

## Decisão

Usar **Redis Streams puro** (`XADD` / `XREADGROUP` / `XACK`), sem Celery, para toda a mensageria
assíncrona do projeto: `scores` (Scoring → Quarantine) e `quarantine_alerts` (Quarantine →
notification-service, via `AlertDispatcher`).

Cada consumidor roda como uma thread em background dentro do próprio processo do serviço
(`ScoreStreamConsumer`, `AlertDispatcher`), usando um consumer group Redis dedicado — isso dá
*at-least-once delivery* e replay nativos (um novo consumidor no grupo retoma de onde parou),
sem precisar operar um worker Celery separado, broker de resultado, nem serialização de tasks.
Idempotência do lado do consumidor é garantida por uma chave de dedupe no Redis
(`SET dedupe:score:{event_id} NX EX 3600`) antes de disparar a SAGA para o mesmo evento.

**Implementação:** `services/scoring-service/.../infrastructure/outbox_relay.py` (produtor),
`services/quarantine-service/.../consumers/score_stream_consumer.py` e
`.../consumers/alert_dispatcher.py` (consumidores).

## Consequências

**Positivas**
- Menos peças móveis no `docker-compose.yml` (sem container de worker Celery nem broker
  separado — o mesmo Redis já usado para cache/outbox serve à mensageria).
- Consumer groups do Redis Streams entregam replay e at-least-once nativamente, reforçando a
  narrativa de "auditoria total" do ADR-001: nada se perde silenciosamente entre os serviços.

**Negativas (trade-offs)**
- Redis Streams não garante retenção/replay tão robustos quanto Kafka em volumes muito altos ou
  janelas de retenção longas — adequado para o volume do MVP, mas é um risco conhecido documentado
  aqui como possível evolução (Kafka) se o volume de eventos crescer significativamente.
- Sem as funcionalidades de retry/agendamento avançadas que Celery oferece nativamente (retry com
  backoff configurável, tasks periódicas) — o MVP implementa apenas retry simples via contagem de
  tentativas no Outbox ([ADR-005](./ADR-005-transactional-outbox.md)).
