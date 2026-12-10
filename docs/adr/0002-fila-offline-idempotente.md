# ADR 0002 — Fila offline na página + criação idempotente por `client_id`

- **Status:** aceito (2026-12-10)
- **Contexto:** lançar um gasto no mercado sem sinal é o caso de uso mais comum de um app financeiro no celular. Reenviar automaticamente é perigoso: se a requisição chega ao servidor mas a resposta se perde, um reenvio ingênuo duplica a despesa.
- **Decisão:**
  1. O aparelho gera um UUID (`client_id`) por lançamento e guarda o corpo da requisição no IndexedDB (`src/lib/fila.js`).
  2. O backend tem `transacoes.client_id UNIQUE`. `POST /transacoes/` com um `client_id` já gravado pelo mesmo usuário devolve **200 com o lançamento existente**. De outro usuário, devolve 409 (não revela nada). Numa corrida entre dois envios, quem perde captura o `IntegrityError` e devolve o registro vencedor (`app/api/routes/transacao.py`).
  3. A página sincroniza nos eventos `online`, `visibilitychange` e ao abrir o app. Para no primeiro erro de rede; um erro de validação (4xx) marca o item e não trava os demais.
- **Por que não Background Sync API:** o SW não tem acesso ao token, que fica na página; o suporte é só Chromium; e o envio ao reabrir o app cobre o caso real. Fica como melhoria se a sessão migrar para cookie (Frente 6).
- **Verificação:** `tests/test_idempotencia.py` (reenvio devolve 200 com o mesmo id; chave de outro usuário dá 409), `src/lib/fila.test.js` (ordem, parada em erro de rede, item inválido isolado) e teste manual: backend parado → lançamento vai para a fila → backend volta → dois eventos `online` seguidos → **uma** linha no banco.
