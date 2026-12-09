# ADR 0004 — Importação idempotente e reversível

- **Status:** aceito (2026-12-10)
- **Contexto:** quem importa extrato reimporta, por engano ou porque o banco exporta períodos sobrepostos. Uma importação também pode conciliar errado, e a pessoa precisa voltar atrás sem consertar lançamento por lançamento.
- **Decisão:**
  - **Idempotência em dois níveis.**
    - Arquivo: `UNIQUE (usuario_id, sha256 dos bytes)`. Reenviar devolve o lote existente.
    - Linha: `hash_dedup` com índice único parcial. É o FITID do banco quando existe; senão, usuário + conta + data + valor + descrição normalizada + **número da ocorrência**. O contador separa duas compras idênticas no mesmo dia, e o hash torna seguro reimportar períodos sobrepostos.
  - **Efeitos registrados no item.** Cada efeito colateral (`transacao_criada`, `marcou_pago`, `fatura_paga`, `acerto`) é anotado no `importacao_itens` com a referência. Desfazer percorre os itens e reverte cada efeito. Se a conta foi despagada à mão depois, a reversão não força, porque checa se o `pago_em` ainda é o do extrato. Apagar o lote libera os hashes.
  - **Atomicidade.** O lote inteiro é uma transação de banco: um erro inesperado não deixa meio extrato gravado. Uma linha ruim não derruba o arquivo: vira item `invalido` com motivo.
  - **Conciliação antes de categorizar,** em ordem fixa: transferência interna → Pix do casal → fatura → conta fixa → renda → parcela/duplicata. Uma transferência nunca deve virar despesa por ter um valor parecido com o de uma conta.
- **Desempenho** (medido com `scripts/benchmark_importacao.py`): a primeira versão levava 38 s para 5.000 linhas, com custo crescente por linha. Foram três correções medidas uma a uma:
  1. Índice de lançamentos existentes por valor, que tira uma varredura O(n·m).
  2. Um flush por lote em vez de um por linha.
  3. Itens inseridos já com o status final, dentro de um bloco `no_autoflush`, em vez de INSERT seguido de UPDATE.

  Resultado: **3,4 s para 5.000 linhas (0,68 ms por linha), constante entre 500 e 5.000.**
- **Trade-off conhecido:** o processamento é síncrono na requisição. Para extratos de até 5.000 linhas (o limite do sistema), ~3 s é aceitável. Acima disso, o caminho é uma fila (worker + status do lote por polling), e o modelo de dados já suporta isso (`status = processando`).
