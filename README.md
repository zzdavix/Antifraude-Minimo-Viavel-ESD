# Motor de Antifraude (POC 2)

Motor de risk scoring multifatorial para uma plataforma de jogos com premiação real: detecta
comportamento suspeito (bots, multi-conta, conluio coordenado, multi-dispositivo) em tempo real e
coloca jogadores em quarentena automaticamente, com possibilidade de revisão manual por um
analista.

Projeto da disciplina de Engenharia de Sistemas Distribuídos 2026.1 — ver [CONTEXT.md](./CONTEXT.md)
para o contexto completo do projeto e [docs/adr/](./docs/adr/) para todas as decisões
arquiteturais.

**Vídeo da apresentação:** _(adicionar link do YouTube unlisted / Google Drive aqui antes da
entrega final)_

---

## Padrões arquiteturais aplicados

| Padrão | Onde | Como observar |
|---|---|---|
| **Event Sourcing** | `event_store.events` (append-only + trigger de imutabilidade) | `GET /api/v1/players/{id}/history` no quarantine-service, ou `SELECT * FROM event_store.events ORDER BY sequence_no` |
| **CQRS** | Escrita via `scoring-service`/`quarantine-service`; leitura via `read_model.*` | Painel Admin (`localhost:5173`) só faz `GET`; escrever passa por `/api/v1/events` ou `/api/v1/quarantine/{id}/release` |
| **SAGA (Orchestration)** | `quarantine-service/.../saga/orchestrator.py` | `saga_state` de qualquer caso em `GET /api/v1/quarantine/{case_id}`, renderizado como timeline no Painel Admin |
| **Circuit Breaker** | `quarantine-service/.../resilience/circuit_breaker.py` (pybreaker) | `GET /health` do quarantine-service mostra `circuit_breaker.state`; ver [teste de resiliência](#testes) |
| **Anti-corruption Layer** | `quarantine-service/.../acl/platform_backend_client.py` | Contrato de `platform-backend-mock` usa nomes deliberadamente diferentes do modelo interno |
| **Feature Flag** | `feature_flags.flags` + `feature_flag_repo.py` nos dois serviços Python | `GET /api/v1/flags` (scoring), `PUT /api/v1/flags/{key}` (quarantine) |
| **Transactional Outbox** | `outbox.messages` + `OutboxRelay` nos dois serviços Python | Evento e mensagem de outbox são gravados na mesma transação; ver [ADR-005](./docs/adr/ADR-005-transactional-outbox.md) |

Detalhes e trade-offs de cada decisão estão em [docs/adr/](./docs/adr/) (ADR-001 a ADR-006).

## Arquitetura

Diagramas C4 (níveis 1 e 2) em [`Diagramas C4/`](./Diagramas%20C4/). Fluxo ponta a ponta:

```
Backend da Plataforma (evento) → scoring-service (score multifatorial)
  → Redis Stream "scores" → quarantine-service (SAGA)
    → sucesso: platform-backend-mock bloqueia + notification-service alerta
    → falha: compensação interna + alerta de revisão manual
  → Painel Admin (fila + timeline da SAGA, CQRS read-only + liberação manual)
```

## Estrutura do repositório

```
.
├── docker-compose.yml
├── infra/postgres/init/          # Event Store, Outbox, Read Models, Feature Flags (SQL)
├── docs/adr/                     # ADR-001 a ADR-006
├── scripts/scenarios/            # simulação de bot, multi-conta, conluio, multi-device
├── load-tests/k6_burst_events.js
└── services/
    ├── scoring-service/          # Python 3.12 + FastAPI — risk scoring multifatorial
    ├── quarantine-service/       # Python 3.12 + FastAPI — orquestrador da SAGA
    ├── platform-backend-mock/    # Python + FastAPI — simula o sistema externo (com /admin/chaos)
    ├── notification-service/     # Node.js + NestJS — alertas
    └── admin-panel/              # React + TypeScript + Tailwind — painel CQRS read-only
```

## Como subir o ambiente

```bash
docker compose up --build
```

Isso sobe (com healthcheck em cada serviço de aplicação):

| Serviço | Porta | Papel |
|---|---|---|
| postgres | 5432 | Event Store + Read Models + Feature Flags (schemas separados) |
| redis | 6379 | Cache de leitura + Redis Streams |
| scoring-service | 8001 | `POST /api/v1/events`, `GET /api/v1/flags` |
| quarantine-service | 8002 | Comandos/queries de quarentena, `PUT /api/v1/flags/{key}` |
| platform-backend-mock | 8003 | Simula o backend externo, `/admin/chaos` para testes de resiliência |
| notification-service | 3000 | `POST/GET /api/v1/notifications` |
| admin-panel | 5173 | Painel do analista (`localhost:5173`) |

O schema do Postgres é criado automaticamente pelos scripts em `infra/postgres/init/` na primeira
subida do volume. Se precisar recriar do zero: `docker compose down -v && docker compose up --build`.

Credenciais Postgres: `antifraude` / `antifraude` / db `antifraude_db`. API key de dev para o
scoring-service: header `X-Api-Key: dev-local-key`.

### Gerando eventos de teste

```bash
cd scripts/scenarios
pip install -r requirements.txt
python bot_scenario.py              # bot: mesmo device, alta velocidade, apostas idênticas
python multi_account_scenario.py    # várias contas no mesmo device/IP
python collusion_scenario.py        # grupo coordenado apostando os mesmos valores
python multi_device_scenario.py     # 1 jogador, muitos devices em pouco tempo
```

## Testes

| Tipo | Comando | O que prova |
|---|---|---|
| Unitário | `cd services/scoring-service && python -m pytest tests/unit -q` | scoring engine, fatores de risco |
| Unitário | `cd services/quarantine-service && python -m pytest tests/unit -q` | decisão da SAGA, tradução do ACL, circuit breaker |
| Unitário | `cd services/notification-service && npx jest` | criação/filtro de notificações |
| Unitário | `cd services/admin-panel && npm run test` | renderização da fila de quarentena |
| Integração | `python -m pytest tests/integration -q -m integration` (nos dois serviços Python, com `docker compose up -d`) | evento → score → outbox → fila |
| Resiliência | `cd services/quarantine-service && python -m pytest tests/resilience -q -m resilience` (com `docker compose up -d`) | Circuit Breaker abre + SAGA compensa quando o backend externo falha |
| Carga | `k6 run load-tests/k6_burst_events.js` (com `docker compose up -d`) | p95 de latência e taxa de erro sob rajada de eventos |

**Todos os testes acima foram executados com sucesso contra a stack real** (`docker compose up
--build`, 7/7 containers healthy): 23 testes unitários, 9 testes de integração, 1 teste de
resiliência (Circuit Breaker abre após 3 falhas + SAGA compensa + notifica revisão manual) e o
teste de carga k6 (4222 requisições, 0% de erro, p95 = 316ms, dentro do limite de 500ms). Também
validado manualmente: fluxo completo bot → score alto → SAGA → bloqueio real no
platform-backend-mock → notificação, o mesmo fluxo com o backend em `chaos fail_all` →
compensação → circuit breaker `open`, e o trigger de imutabilidade do Event Store rejeitando
`UPDATE`. Ver ["Ferramentas de IA utilizadas"](#ferramentas-de-ia-utilizadas) abaixo para o relato
completo, incluindo os bugs reais encontrados e corrigidos nessa validação.

## Limitações conhecidas e desvios conscientes do Stack Tecnológico original

Documentados em detalhe nos ADRs correspondentes:

- **Sem Unleash self-hosted** — Feature Flag implementado com tabela própria ([ADR-004](./docs/adr/ADR-004-feature-flag.md)).
- **Sem Celery** — mensageria via Redis Streams puro ([ADR-006](./docs/adr/ADR-006-redis-streams.md)).
- **Sem envio de e-mail no notification-service** — o alerta fica registrado como log estruturado + histórico consultável, sem SMTP/provedor externo ([ADR-007](./docs/adr/ADR-007-notification-sem-email.md)).
- **Sem API Gateway dedicado** — `scoring-service` expõe `POST /api/v1/events` como entrada única, com API key simples (sem OAuth2/JWT completo).
- **Sem OpenTelemetry/Grafana/Loki** — observabilidade via logging estruturado nos serviços; o próprio enunciado trata isso como diferencial, não obrigatório.
- **Sem Alembic** — schema versionado via SQL numerado em `infra/postgres/init/`.

## Divisão de responsabilidades

Ver [CONTEXT.md](./CONTEXT.md#9-divisão-de-responsabilidades) para a divisão original por
integrante. O código deste commit foi gerado com assistência intensiva de IA sob prazo apertado —
ver seção abaixo.

## Ferramentas de IA utilizadas

> Seção obrigatória segundo o enunciado do Projeto Final. A omissão desta seção desclassifica a
> entrega, independentemente da qualidade técnica do restante do projeto.

**Ferramenta:** Claude Code (Claude Sonnet 5, Anthropic), via CLI, usado diretamente no
repositório local.

**Em quais partes atuou:**
- **Planejamento:** leitura do `CONTEXT.md`, `ADRs.pdf` e `Stack_Tecnologico_Antifraude.pdf`
  existentes, e do enunciado do professor, para desenhar um plano de implementação que cobrisse os
  7 padrões arquiteturais prometidos (Event Sourcing, CQRS, SAGA, Circuit Breaker, Anti-corruption
  Layer, Feature Flag, Transactional Outbox) dentro do prazo restante até a entrega.
- **Geração de código:** todo o código de aplicação dos 5 serviços (`scoring-service`,
  `quarantine-service`, `platform-backend-mock`, `notification-service`, `admin-panel`), os
  scripts SQL de schema (`infra/postgres/init/`), os scripts de simulação de cenários de fraude
  (`scripts/scenarios/`), o script de carga (`load-tests/k6_burst_events.js`) e o pipeline de CI
  (`.github/workflows/ci.yml`) foram gerados pela IA.
- **Testes:** suítes de teste unitário, de integração, de resiliência e o smoke test do
  admin-panel foram escritas pela IA junto com o código de produção correspondente.
- **Documentação:** os ADR-003 a ADR-006 (novos) e a reformatação dos ADR-001/002 existentes em
  Markdown, além deste README, foram redigidos pela IA a partir das decisões tomadas durante a
  implementação.

**Como foi orientada:** o time forneceu o `CONTEXT.md` do projeto e o PDF do enunciado do
professor como contexto inicial; a partir daí, a IA leu a documentação já aprovada (ADRs e Stack
Tecnológico do Projeto 02), identificou lacunas e inconsistências entre esses dois documentos
(ex.: "Redis Pub/Sub" vs. "Redis Streams+Celery"), propôs um plano técnico concreto (estrutura de
arquivos, schema de dados, contratos de API, sequenciamento com orçamento de tempo) e pediu
aprovação explícita antes de começar a escrever código.

**Avaliação honesta:**
- **O que funcionou bem:** a geração de código seguiu de forma consistente os padrões
  arquiteturais definidos no plano; testes unitários (scoring engine, decisão da SAGA, tradução do
  ACL, circuit breaker, notification-service, admin-panel) foram escritos e **executados
  localmente com sucesso** durante o desenvolvimento, incluindo checagem de import de cada
  aplicação Python sem precisar de banco/Redis reais.
- **O que precisou de correção (revisão manual, antes de qualquer teste em runtime):**
  (1) a liberação manual de um caso de quarentena não gerava um evento no Event Store nem chamava
  o ACL para desbloquear o jogador no backend externo — corrigido para manter a auditoria completa
  e o efeito colateral externo coerentes; (2) o endpoint de liberação não validava se o caso
  estava em um status liberável, permitindo liberar um caso já liberado ou ainda pendente —
  adicionada validação com HTTP 409; (3) o nome do evento de mudança de estado do circuit breaker
  usava uma formatação de string frágil (`"open".upper()` gerava `CIRCUIT_OPEN` em vez de
  `CIRCUIT_OPENED`) — trocado por um mapeamento explícito; (4) datas sem timezone vindas do
  cliente não eram normalizadas para UTC antes de serem usadas nos cálculos de
  velocidade/persistência — corrigido.
- **O que precisou de correção (só descoberto depois, testando contra a stack real em Docker):**
  (5) `sequence_no` do Event Store (BIGSERIAL no schema) estava mapeado no SQLAlchemy só com
  `autoincrement=True`, que **não** é suficiente para uma coluna que não é chave primária — o ORM
  enviava `NULL` explicitamente no INSERT e violava o `NOT NULL`, quebrando todo `POST
  /api/v1/events` com 500. Corrigido com `server_default=FetchedValue()` nos dois serviços. Esse
  bug só existia sob um banco Postgres de verdade — nenhum teste unitário (que não toca o DB)
  pegava isso, e é exatamente o tipo de problema que a limitação abaixo previa. (6) o healthcheck
  do `notification-service` usava `http://localhost:3000`, mas a imagem `node:20-alpine` resolve
  `localhost` para `::1` (IPv6) primeiro enquanto o Node só escuta em `0.0.0.0` (IPv4) — container
  ficava `unhealthy` mesmo com a aplicação funcionando; trocado para `127.0.0.1` explícito.
  (7) os testes de integração/e2e/resiliência originais usavam `TestClient(app)` para "subir" a
  aplicação dentro do próprio processo de teste — mas como o serviço real já estava rodando no
  container (`docker compose up -d`), isso criava um **segundo consumidor competindo no mesmo
  consumer group do Redis Streams**, corrompendo a contagem de falhas que o teste de resiliência
  verificava (o circuit breaker via só parte das falhas). Reescritos como testes "black box" via
  HTTP/Redis puro contra o serviço já rodando, sem instanciar uma segunda cópia da app.
- **O que foi descartado:** a ideia inicial de usar SQLAlchemy assíncrono (asyncpg) foi descartada
  em favor de SQLAlchemy síncrono rodando em threadpool do FastAPI, para reduzir risco de bugs de
  concorrência sob o prazo curto — trade-off documentado, não uma limitação escondida.
- **Falso positivo descartado:** em uma primeira checagem, mensagens com acentuação (ex.:
  "marcação", "intervenção") pareciam corrompidas ao inspecionar respostas da API pelo terminal.
  Investigação byte-a-byte (Postgres → Redis → resposta HTTP crua) confirmou que os dados estavam
  corretos em UTF-8 em todas as camadas o tempo todo — o problema era o terminal local
  (`sys.stdout.encoding` = `cp1252` no Git Bash/Windows) exibindo mal os caracteres, não um bug no
  sistema. Registrado aqui para deixar claro que essa hipótese foi verificada e descartada, não
  ignorada.
- **Limitação do processo, resolvida durante a sessão:** o ambiente de desenvolvimento inicial
  usado pela IA não tinha Docker instalado, então os testes de integração, resiliência e carga
  foram escritos sem poder ser executados. O usuário pediu ajuda para instalar o Docker Desktop
  (via `winget`, que travou no download e foi contornado com download direto via BITS; a instalação
  em si falhou uma vez por falta de espaço em disco no `C:`, resolvida esvaziando a Lixeira). Com o
  Docker funcionando, a IA rodou `docker compose up --build` (7/7 containers healthy) e validou a
  stack real — encontrando e corrigindo os bugs (5)-(7) acima, que nenhuma quantidade de revisão
  manual de código teria pego. Essa é a evidência mais concreta do valor de testar contra
  infraestrutura real em vez de só revisar código estaticamente.
