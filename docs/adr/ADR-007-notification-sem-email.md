# ADR-007 — Notification service como log/histórico consultável, sem envio de e-mail

**Status:** Aceito

## Contexto

O `CONTEXT.md` (seção 4, Camada de entrada/processamento) e o C4 nível 2 descrevem o
`notification-service` como responsável por enviar o alerta de quarentena ao analista "via e-mail
ou webhook" / "[SMTP/HTTP]". Na implementação (Projeto 03), o serviço recebe o alerta disparado
pela SAGA (via `AlertDispatcher`, ver [ADR-006](./ADR-006-redis-streams.md)) e o registra como
histórico consultável (log estruturado + lista em memória do processo), mas não integra nenhum
provedor de e-mail real (SMTP, SendGrid, SES etc.).

Enviar e-mail de verdade exigiria: credencial de um provedor SMTP, gerenciamento desse segredo
(`Secrets Management` — item já listado como fora de escopo do MVP, mesma linha do
[ADR-004](./ADR-004-feature-flag.md)) e uma dependência de rede externa ativa durante a
demonstração — um ponto de falha a mais (bloqueio de rede, rate limit do provedor, e-mail caindo
em spam) sem valor arquitetural adicional: o padrão avaliado pelo enunciado é a existência de um
serviço de notificação desacoplado da SAGA por fila, não o canal de entrega final que ele usa.

## Decisão

Manter o `notification-service` como está: recebe o alerta via HTTP, valida o payload, registra em
log estruturado e mantém um histórico consultável por jogador, sem enviar e-mail. O evento
`NOTIFICATION_REQUESTED` já fica gravado no Event Store antes do alerta ser despachado, e o
analista acompanha os casos de quarentena diretamente pelo Painel Admin (fila + timeline da SAGA)
— o e-mail seria um canal redundante ao painel, não a única forma de o analista saber que há um
caso pendente.

**Implementação:** `services/notification-service/src/notifications/notifications.service.ts`
(cria a notificação, loga, mantém histórico em memória),
`services/quarantine-service/.../consumers/alert_dispatcher.py` (produtor do alerta).

## Consequências

**Positivas**
- Uma dependência externa a menos (provedor de e-mail + segredo de SMTP) na demonstração e no
  `docker compose up`, reduzindo pontos de falha fora do controle do time no dia da apresentação.
- O contrato do serviço (receber alerta, manter histórico consultável) continua demonstrando o
  padrão de notificação desacoplada da SAGA por fila — o que é avaliado é o desacoplamento, não o
  transporte final.
- Consistente com os desvios já documentados nos ADR-004 e ADR-006: adaptar escopo de uma
  integração externa não essencial ao MVP, com justificativa registrada, é explicitamente permitido
  pelo enunciado do projeto.

**Negativas (trade-offs)**
- O analista só é avisado se estiver olhando o Painel Admin ou o log do `notification-service` —
  não há push ativo (e-mail, SMS, notificação do navegador) fora do sistema.
- O histórico de notificações vive em memória do processo Node e é perdido a cada restart do
  container (não há persistência em banco) — aceitável para o MVP, já que o registro de auditoria
  "fonte da verdade" é o evento `NOTIFICATION_REQUESTED` no Event Store, não a lista em memória do
  `notification-service`.
- **Trabalho futuro:** plugar um provedor de e-mail/webhook real (ex.: nodemailer + Mailtrap/SES)
  no mesmo ponto de entrada HTTP do `notification-service`, sem precisar mudar o contrato consumido
  pelo `AlertDispatcher`, caso o projeto evolua além do MVP.
