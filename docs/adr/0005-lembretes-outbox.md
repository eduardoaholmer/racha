# ADR 0005 — Lembretes como outbox: planejar ≠ enviar

- **Status:** aceito (2026-12-10)
- **Contexto:** avisos de vencimento precisam sair no horário certo, uma vez só, mesmo com o worker reiniciando, dois workers rodando, o serviço de push falhando ou a conta sendo paga entre o planejamento e o envio.
- **Decisão:**
  1. **Planejar** é uma função pura (`notificacoes/planejador.py`) que gera lembretes com **chave estável** (`conta:123:D-3`). Gravar é `INSERT … ON CONFLICT DO NOTHING` sobre `UNIQUE (usuario_id, chave)`. Replanejar a cada minuto é seguro.
  2. **Despachar** (`notificacoes/despachante.py`) pega os vencidos com `SELECT … FOR UPDATE SKIP LOCKED`, de modo que dois workers nunca pegam o mesmo lembrete.
     - Antes de enviar, **revalida**: conta paga ou fatura quitada cancelam o aviso.
     - Erros 404/410 desativam a inscrição (o aparelho cancelou).
     - Outros erros reagendam com backoff de 1, 5 e 30 min e desistem na 4ª tentativa.
  3. **Worker** é um laço de 60 s (`app/worker.py`), num serviço separado no compose, encerrando limpo em SIGTERM.
- **Alternativas:**
  - **Celery + Redis:** mais uma peça de infraestrutura para um job por minuto. A lógica ficaria igual; só muda quem chama `ciclo()`.
  - **Agendar no momento da criação da conta:** quebra quando a pessoa muda a preferência de horário ou edita o vencimento. Replanejar a partir do estado atual é mais simples de manter correto.
- **Mudança de preferência:** apaga os lembretes pendentes, e o próximo ciclo replaneja com as preferências novas.
- **Verificação:** `tests/test_notificacoes.py` cobre idempotência, cancelamento por pagamento, 410, backoff e limite de tentativas. Um teste de protocolo decifra a mensagem como o navegador (aes128gcm, RFC 8291) e verifica o JWT VAPID (ES256, RFC 8292).
- **Limitação:** o planejamento varre os usuários com aparelho ativo a cada ciclo. Para milhares de usuários, o próximo passo é planejar por evento (conta criada ou alterada) e deixar a varredura como rede de segurança diária.
