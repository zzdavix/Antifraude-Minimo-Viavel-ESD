# ADR-004 — Feature Flag com tabela própria em vez de Unleash self-hosted

**Status:** Aceito

## Contexto

O `Stack_Tecnologico_Antifraude.pdf` (Projeto 02) previa Unleash self-hosted para o padrão Feature
Flag, permitindo ligar/desligar fatores de risco e ajustar o threshold de quarentena sem novo
deploy. A implementação do MVP aconteceu sob um prazo de horas (Projeto 03), e subir uma instância
própria de Unleash exigiria seu próprio Postgres/API, seed de projeto e ambiente, e um cliente SDK
— setup não trivial para o ganho de pontos de arquitetura, já que o padrão Feature Flag em si não
depende de qual motor o implementa.

## Decisão

Implementar Feature Flag como uma tabela própria (`feature_flags.flags`, chave/valor JSONB) lida
pelos serviços com cache TTL em memória (5s), em vez de Unleash real:

- `scoring-service` lê os flags a cada evento (via cache) para decidir quais fatores de risco
  estão habilitados e seus pesos, e o threshold de quarentena.
- `quarantine-service` expõe `PUT /api/v1/flags/{key}` como o comando de escrita — o mesmo
  contrato que uma UI de administração de flags (como a do Unleash) forneceria.

**Implementação:** `infra/postgres/init/04_feature_flags.sql` +
`infra/postgres/init/05_seed_feature_flags.sql`,
`services/scoring-service/.../infrastructure/feature_flag_repo.py`,
`services/quarantine-service/.../infrastructure/feature_flag_repo.py`,
`services/quarantine-service/.../api/commands.py` (`update_flag`).

## Consequências

**Positivas**
- Padrão Feature Flag continua plenamente demonstrável (ligar/desligar fator, mudar threshold,
  ver o scoring reagir sem redeploy) sem o custo de operar uma instância extra.
- Sem dependência de rede externa ao cluster local para uma funcionalidade crítica do fluxo de
  scoring.

**Negativas (trade-offs)**
- Sem UI de administração dedicada (fica a cargo de chamadas diretas à API ou, futuramente, uma
  tela no Painel Admin).
- Sem rollout percentual/gradual nativo (feature nativa de ferramentas como Unleash) — hoje é
  liga/desliga binário por fator.
- **Trabalho futuro:** migrar para Unleash real (ou LaunchDarkly) se o projeto evoluir além do MVP
  e precisar de rollout gradual, segmentação de usuários ou auditoria de mudanças de flag mais
  rica que `updated_by`/`updated_at`.
