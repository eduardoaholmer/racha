# Frente 4 — Notificações e agenda

## Objetivo

Avisar no momento certo, sem a pessoa abrir o app: conta vencendo, fatura fechando, acerto do mês pendente. E colocar os vencimentos na agenda que ela já usa.

## Web Push (sem serviço pago)

- **Protocolo:** Web Push com chaves **VAPID** (RFC 8292). O backend assina e criptografa a mensagem (`pywebpush`) e a entrega ao serviço de push do próprio navegador (FCM no Chrome, Mozilla no Firefox, Apple no Safari). Não há conta em terceiros nem custo.
- **Chaves:** geradas por `scripts/gerar_vapid.py`, no `.env` (`VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`, `VAPID_SUBJECT`). Sem chaves, o recurso fica desligado e a tela explica isso; nada quebra.
- **Inscrições por aparelho** (`inscricoes_push`): `endpoint` único, chaves `p256dh`/`auth`, apelido do aparelho (tirado do user-agent), último sucesso e falhas seguidas. Uma inscrição reenviada do mesmo navegador é **upsert** pelo endpoint, que passa a pertencer a quem está logado (o aparelho mudou de dono).
- **Permissão:** só pedida num clique explícito ("Ativar neste aparelho"), nunca ao abrir o app. Estados tratados: sem suporte, negada, ativa. No iPhone, só funciona com o app instalado na tela inicial; a tela avisa.

## Lembretes: planejar e despachar (outbox)

Separar **o que avisar** de **enviar** deixa as duas partes testáveis e o envio resiliente.

1. **Planejador** (`app/notificacoes/planejador.py`, função pura): recebe contas e faturas em aberto, o acerto pendente e as preferências, e devolve lembretes com uma **chave estável**, por exemplo `conta:123:D-3`.
   - Conta: N dias antes (preferência de 0 a 7, padrão 3) e no dia, no horário preferido (padrão 9h, America/Sao_Paulo).
   - Fatura: um dia antes do fechamento e N dias antes do vencimento.
   - Acerto: dia 1 do mês seguinte, se ainda houver valor pendente.
2. **Persistência idempotente** (`lembretes`): `UNIQUE (usuario_id, chave)` + `INSERT … ON CONFLICT DO NOTHING`. O worker pode planejar a cada minuto sem duplicar nada.
3. **Despachante** (`app/notificacoes/despachante.py`): pega os lembretes vencidos com `SELECT … FOR UPDATE SKIP LOCKED`, o que permite mais de um worker sem enviar duas vezes.
   - Antes de enviar, **revalida**: a conta foi paga no meio-tempo? Então cancela.
   - Envia para cada aparelho ativo do usuário.
   - **Falhas:** HTTP 404/410 significa inscrição morta, que é desativada. Outro erro gera retentativa com backoff exponencial (1, 5, 30 min) até 4 tentativas, depois `falhou`. Sucesso em pelo menos um aparelho marca o lembrete como `enviado`.
4. **Worker** (`python -m app.worker`, serviço próprio no compose): um laço de 60 s que planeja, despacha e dorme. Sem APScheduler nem Celery: um laço com funções testáveis basta para esta escala, e a troca por fila fica documentada.

## Preferências

`preferencias_notificacao` (uma linha por usuário, criada com padrões no primeiro acesso): contas vencendo, dias de antecedência, fatura, acerto e horário.

## Agenda (iCalendar, RFC 5545)

- Um **link privado de assinatura** (`/calendario/{token}.ics`) funciona no Google Agenda, Apple Calendar e Outlook, sem OAuth. Traz as contas a pagar e as faturas dos próximos 12 meses como eventos de dia inteiro, com `UID` estável (a agenda atualiza em vez de duplicar).
- **Segurança do link:** o token tem 32 bytes aleatórios. O banco guarda **só o SHA-256**, e o link aparece uma vez, na criação. Ele pode ser **revogado e regerado**. Token inválido devolve 404 sem diferenciar "não existe" de "revogado".
- **Gerador próprio** (`app/notificacoes/ical.py`): escape de `,` `;` `\` e quebra de linha, dobra de linhas em 75 octetos, CRLF. Testado contra a especificação.
- **Limitação:** Google e Outlook buscam o link pela internet. Em localhost não funciona; depende do deploy (Frente 6).

## Critérios de aceitação

1. Um teste de notificação pelo app chega ao Chrome (verificado com `registration.getNotifications()`).
2. Rodar o planejador duas vezes não duplica lembretes; uma conta paga antes do horário não é avisada.
3. Uma inscrição que responde 410 é desativada; erro 500 gera nova tentativa com backoff e para depois de 4.
4. O `.ics` passa num parser de terceiros (`icalendar`) e tem escape e dobra corretos; um token revogado devolve 404.
5. A tela de notificações explica cada estado de permissão e funciona no celular.
