# Contexto do Projeto — Motor de Antifraude (POC 2)

> Arquivo de contexto para uso com Claude (VS Code, claude.ai ou qualquer sessão nova).
> Cole este arquivo no início da conversa para o Claude entender o projeto completo.

---

## 1. Identificação

| Campo | Valor |
|---|---|
| Projeto | Motor de Antifraude — POC 2 |
| Disciplina | Engenharia de Sistemas Distribuídos 2026.1 |
| Repositório | https://github.com/zzdavix/Antifraude-Minimo-Viavel-ESD |
| Grupo | Adriano Dias · Davi Barros · Matheus Lobato · Pedro Caio Alonço · Rhonnye Wendell · Yan Fabber |

---

## 2. Problema e Objetivo

Plataformas de jogos com premiação real sofrem com jogadores mal-intencionados que usam bots, múltiplas contas e comportamentos coordenados para obter vantagem indevida.

O objetivo é construir um motor de risk scoring multifatorial capaz de:
- Detectar comportamentos suspeitos em tempo real
- Colocar jogadores em quarentena automaticamente quando o score ultrapassar um threshold configurável
- Permitir que analistas revisem e revertam bloqueios incorretos via painel admin
- Permitir que administradores alterem regras sem novo deploy (feature flags)

---

## 3. Stack Tecnológico

| Serviço | Tecnologia | Papel |
|---|---|---|
| scoring-service | Python 3.12 + FastAPI | Risk scoring multifatorial |
| quarantine-service | Python 3.12 + FastAPI | Orquestrador da SAGA, Circuit Breaker, ACL |
| notification-service | Node.js + NestJS | Webhooks e alertas ao analista |
| admin-panel | React + TypeScript + Tailwind | Painel de leitura (CQRS — nunca escreve no Event Store) |
| Event Store | PostgreSQL | Tabela append-only de eventos imutáveis (Event Sourcing) |
| Read Models | PostgreSQL (schemas separados) + Redis | Projeções para leitura rápida |
| Mensageria | Redis Streams + Celery | Comunicação assíncrona entre Scoring e Quarantine |
| Feature Flags | Unleash (self-hosted) | Controle de regras sem deploy |
| Circuit Breaker | pybreaker (Python) | Protege chamadas ao Backend da Plataforma externa |
| Observabilidade | OpenTelemetry + Grafana/Loki | Tracing distribuído ponta a ponta da SAGA |
| Infra | Docker Compose + GitHub Actions | Orquestração local e CI |

---

## 4. Arquitetura — Containers

### Boundary: Motor de Antifraude

#### Camada de entrada
- **API Gateway** (FastAPI) — autenticação, rate limiting e roteamento. Único ponto de entrada para eventos externos e ações do painel.
- **Painel Admin (SPA)** (React + TS + Tailwind) — interface do Analista e do Admin. Faz chamadas via API Gateway. Nunca escreve diretamente no Event Store (CQRS — só leitura).
- **Feature Flag service** (Python + Unleash) — ACL com cache em memória. Sincroniza flags com o Unleash externo periodicamente via HTTP com Circuit Breaker. A consulta é local e rápida, não gera chamada HTTP externa a cada evento.

#### Camada de processamento
- **Scoring service** (Python + FastAPI) — recebe o evento do Gateway, consulta o histórico do jogador no Event Store (leitura), persiste o evento novo no Event Store (escrita imutável), calcula o risk score multifatorial e publica o score na Fila de Mensagens via Redis.
- **Quarantine service** (Python + FastAPI) — orquestrador da SAGA. Consome o score da fila via Celery (assíncrono). Se o threshold for violado: tenta bloquear o jogador no Backend da Plataforma externa (via ACL + Circuit Breaker), persiste a decisão no Event Store e aciona o Notification service. Se a chamada externa falhar: executa compensação (reverte o bloqueio interno) e notifica o analista para intervenção manual.
- **Notification service** (Node.js + NestJS) — recebe o alerta do Quarantine service e envia ao analista via e-mail ou webhook.

#### Camada de dados
- **Event Store** (PostgreSQL) — append-only. Nenhum evento é alterado, só adicionados. Permite reconstruir todo o histórico de um jogador. Usado tanto pelo Scoring (leitura de histórico + escrita de eventos) quanto pelo Quarantine (escrita de decisões de quarentena).
- **Fila de Mensagens** (Redis Pub/Sub + Celery) — desacopla Scoring e Quarantine. O Scoring publica e segue em frente. O Quarantine consome no seu ritmo.

### Sistemas externos (fora do boundary)
- **Backend da Plataforma** — sistema de jogos existente. Envia eventos de comportamento do jogador ao Motor via HTTPS/JSON.
- **Serv. Feature Flags** (Unleash externo) — sincronizado periodicamente pelo Feature Flag service interno.
- **Notificações** — destino final dos alertas (e-mail / webhook).

---

## 5. Fluxo Principal — Ponta a Ponta

```
1. Jogador age na plataforma de jogos
2. Backend da Plataforma envia evento → API Gateway [HTTPS/JSON]
3. API Gateway autentica + verifica rate limit
4. API Gateway consulta Feature Flag service → obtém regras ativas [HTTP local/cache]
5. API Gateway encaminha evento → Scoring service [HTTP]
6. Scoring service consulta histórico do jogador → Event Store [SQL leitura]
7. Scoring service persiste evento novo → Event Store [SQL escrita, imutável]
8. Scoring service calcula risk score (evento atual + histórico + flags ativas)
9. Scoring service publica score → Fila de Mensagens [Redis Pub/Sub]
10. Quarantine service consome score ← Fila de Mensagens [Celery, assíncrono]
11a. Score abaixo do threshold → nenhuma ação
11b. Score acima do threshold → inicia SAGA de quarentena:
    - Tenta bloquear jogador no Backend da Plataforma [HTTP + Circuit Breaker]
    - Sucesso: persiste decisão → Event Store + aciona Notification service
    - Falha: executa compensação (reverte bloqueio interno) + notifica analista para intervenção manual
12. Notification service envia alerta ao analista [SMTP / webhook]
```

---

## 6. ADRs — Decisões Arquiteturais

### ADR-001 — Event Sourcing + CQRS
**Problema:** escrita de alta frequência (muitos eventos por segundo) conflita com leitura de baixíssima latência (scoring em tempo real). CRUD tradicional destruiria o histórico, impossibilitando detecção de padrões.

**Decisão:** Event Sourcing (eventos imutáveis append-only no PostgreSQL) + CQRS (escrita via Scoring/Quarantine, leitura via projeções e cache Redis).

**Trade-offs:** consistência eventual leve entre escrita e leitura; complexidade de versionamento de eventos.

### ADR-002 — SAGA (Orchestration Pattern)
**Problema:** bloquear um jogador envolve múltiplos serviços (Scoring, Quarantine, Backend externo, Notification). Não existe transação ACID única entre eles. Falhas parciais deixam o sistema inconsistente.

**Decisão:** Quarantine service como orquestrador centralizado da SAGA. Em caso de falha, executa compensação e notifica analista.

**Trade-offs:** acoplamento temporal (orquestrador conhece os passos); APIs do Backend externo precisam ser idempotentes.

Quatro ADRs adicionais foram escritos durante a implementação do Projeto 03, cobrindo lacunas e
inconsistências que ficaram em aberto entre o `ADRs.pdf` e o `Stack_Tecnologico_Antifraude.pdf`
originais — ver [docs/adr/](./docs/adr/) para o texto completo de todos os 6 ADRs:

- **ADR-003** — Circuit Breaker + Anti-corruption Layer na integração com o Backend da Plataforma
- **ADR-004** — Feature Flag com tabela própria em vez de Unleash self-hosted (trade-off de tempo)
- **ADR-005** — Transactional Outbox para atomicidade Event Store ↔ fila
- **ADR-006** — Redis Streams puro em vez de Celery (resolve a inconsistência entre "Pub/Sub" no ADR-001 e "Streams+Celery" no Stack doc)

---

## 7. Padrões Arquiteturais Aplicados

| Padrão | Onde se aplica |
|---|---|
| Event Sourcing | Scoring/Quarantine → Event Store (PostgreSQL append-only) |
| CQRS | Escrita via serviços / leitura via projeções (`read_model.*`) + cache |
| SAGA (Orchestration) | Quarantine service como orquestrador do fluxo de bloqueio |
| Circuit Breaker | Quarantine service → Backend da Plataforma externa (pybreaker) |
| Anti-corruption Layer | Quarantine service ↔ platform-backend-mock (contratos deliberadamente diferentes) |
| Feature Flag | Tabela própria (`feature_flags.flags`) — ver ADR-004 para o trade-off vs. Unleash |
| Transactional Outbox | Garante atomicidade entre escrita no Event Store e publicação na fila |

---

## 8. Estrutura do Repositório

```
.
├── docker-compose.yml
├── infra/postgres/init/          # Event Store, Outbox, Read Models, Feature Flags (SQL)
├── docs/adr/                     # ADR-001 a ADR-006
├── scripts/scenarios/            # simulação de bot, multi-conta, conluio, multi-device
├── load-tests/k6_burst_events.js
└── services/
    ├── scoring-service/          # Python 3.12 + FastAPI
    ├── quarantine-service/       # Python 3.12 + FastAPI (orquestrador SAGA)
    ├── platform-backend-mock/    # Python + FastAPI (simula o Backend da Plataforma)
    ├── notification-service/     # Node.js + NestJS
    └── admin-panel/              # React + TypeScript + Tailwind
```

### Como subir o ambiente
```bash
docker compose up --build
```
Sobe todos os 7 serviços (Postgres, Redis, scoring-service, quarantine-service,
platform-backend-mock, notification-service, admin-panel), cada um com healthcheck.
Credenciais PostgreSQL: user=`antifraude` / senha=`antifraude` / db=`antifraude_db`.
Detalhes completos de execução e testes: ver [README.md](./README.md).

**Importante:** o código foi escrito e validado com testes unitários localmente (sem Docker
disponível no ambiente de desenvolvimento usado) — os testes de integração, resiliência e carga
ainda precisam ser executados com `docker compose up -d` antes da entrega final. Ver a seção
"Ferramentas de IA utilizadas" do README para o relato completo dessa limitação.

---

## 9. Divisão de Responsabilidades

| Integrante | Serviço / Camada |
|---|---|
| Adriano Dias | Scoring service + co-responsável pelos ADRs |
| Davi Barros | Diagramas C4 (níveis 1 e 2) |
| Matheus Lobato | Event Store + Infraestrutura (Docker, CI) + co-responsável pelo Stack |
| Pedro Caio Alonço | Notification service + Feature Flag service + co-responsável pelos ADRs |
| Rhonnye Wendell | README e documentação de execução |
| Yan Fabber | Admin Panel (SPA) + CQRS Read Models + co-responsável pelo Stack |

---

## 10. Estado Atual do Projeto

### Projeto 02 (10/07/2026)
- [x] Diagrama C4 Nível 1 (Contexto)
- [x] Diagrama C4 Nível 2 (Containers)
- [x] ADR-001 (Event Sourcing + CQRS)
- [x] ADR-002 (SAGA)
- [x] Stack tecnológico documentado
- [x] Docker Compose com PostgreSQL e Redis funcionando
- [x] README com instruções de execução
- [ ] ~~CI básico no GitHub Actions~~ — não existia de fato até o Projeto 03 (corrigido abaixo)

### Projeto 03 (em andamento — prazo 07/08/2026)
- [x] Código dos 5 serviços (scoring, quarantine, platform-backend-mock, notification, admin-panel)
- [x] Os 7 padrões arquiteturais implementados (ver seção 7)
- [x] ADR-003 a ADR-006 (novos, em `docs/adr/`)
- [x] Testes unitários dos 4 serviços — executados, todos passando (23 testes)
- [x] `docker compose up --build` validado — **7/7 containers healthy**
- [x] Testes de integração (9), e2e e resiliência (1, Circuit Breaker + compensação) — **executados contra a stack real, todos passando**
- [x] Script de carga k6 — **executado via Docker: 4222 requisições, 0% erro, p95=316ms**
- [x] Scripts de simulação de cenários (bot, multi-conta, conluio, multi-device) — bot testado manualmente, aciona quarentena de verdade
- [x] CI no GitHub Actions (`.github/workflows/ci.yml`) — lint/test por serviço + job de integração via `docker compose`
- [x] README final com seção obrigatória de "Ferramentas de IA utilizadas" (inclui os bugs encontrados na validação real)
- [x] Docker Desktop instalado e stack validada localmente (06/08/2026)
- [ ] Videocast final (12–15 min, todos os integrantes)
- [ ] Link do videocast no README
