# Banco de dados

PostgreSQL 16, 20 tabelas, migrações Alembic (`backend/alembic/versions/`, 9 até agora). O CI roda `alembic upgrade head` num banco vazio e `alembic check` para garantir que models e migrações não divergem. A modelagem original (3 tabelas) continua em `docs/database/` como histórico.

## Modelo

```mermaid
erDiagram
    usuarios ||--o| lar_membros : "participa (no máx. 1 casa)"
    lares ||--|{ lar_membros : "até 2"
    lares ||--o{ convites : ""
    lares ||--o{ acertos : "Pix entre o casal"
    usuarios ||--o{ categorias : cria
    usuarios ||--o{ transacoes : lança
    categorias ||--o{ transacoes : classifica
    recorrencias ||--o{ transacoes : "gera 1 por mês"
    cartoes ||--o{ transacoes : "compras"
    cartoes ||--o{ faturas_pagas : ""
    importacoes ||--|{ importacao_itens : "1 por linha"
    importacao_itens }o--o| transacoes : "criou ou conciliou"
    usuarios ||--o{ regras : ""
    categorias ||--o| orcamentos : ""
    usuarios ||--o{ fechamentos : "1 por mês"
    usuarios ||--o{ execucoes_automacao : "histórico"
    usuarios ||--o{ inscricoes_push : "1 por aparelho"
    usuarios ||--o| preferencias_notificacao : ""
    usuarios ||--o{ lembretes : "outbox"
```

## Convenções

- **Dinheiro:** `NUMERIC(12,2)` e `Decimal` no Python, com `ROUND_HALF_UP` nas divisões (`services/dinheiro.py`). A API devolve strings (`"1180.40"`).
- **Pessoal ou da casa:** as tabelas compartilháveis (`categorias`, `transacoes`, `recorrencias`, `cartoes`, `regras`, `orcamentos`, `importacoes`) têm `usuario_id` (quem criou) e `lar_id` (preenchido = visível para os dois). A regra está num lugar só: `crud/escopo.py::filtro_visivel`.
- **Competência:** toda transação guarda `competencia` (dia 1 do mês a que pertence). Uma compra no cartão em 29/11 com fechamento dia 28 pertence a dezembro; o painel filtra por competência, não por data.
- **Exclusão:** FKs para `usuarios` são `ON DELETE CASCADE` (dados pessoais somem com a conta), e `lar_id` é `SET NULL`. A rota de exclusão de conta transfere antes os itens da casa para quem fica (ver `SECURITY.md`).
- **Timestamps:** `created_at TIMESTAMPTZ NOT NULL DEFAULT now()`.

## Tabelas e restrições que importam

| Tabela | Para que serve | Restrições que garantem regra de negócio |
|---|---|---|
| `usuarios` | Conta, orçamento do dia a dia, hash do token do calendário | `email` único; `calendario_token_hash` único (o token em si nunca é guardado) |
| `lares`, `lar_membros` | A casa e quem mora nela; regra de divisão (metade ou proporcional à renda), meta da reserva | `lar_membros.usuario_id` único: uma pessoa, uma casa |
| `convites` | Código de convite com validade | `codigo` único |
| `categorias` | Tipo (receita/despesa), papel (moradia, reserva), ícone | Único por `(usuario_id, nome, tipo)` |
| `transacoes` | Receitas e despesas, pagas ou a pagar, parcelas, estabelecimento | `CHECK valor > 0`; `client_id` único (idempotência da fila offline); índices por `(usuario_id, data)`, `(usuario_id, competencia)`, `categoria_id`, `estabelecimento` |
| `recorrencias` | Contas fixas e salários; geram a transação de cada mês sob demanda | Geração idempotente: uma transação por `(recorrencia_id, competencia)` |
| `cartoes`, `faturas_pagas` | Cartão com dias de fechamento e vencimento; fatura calculada a partir das compras | `CHECK dia BETWEEN 1 AND 31`, `CHECK limite >= 0`; fatura paga única por `(cartao_id, competencia)` |
| `acertos` | Pix de acerto entre o casal num mês | `CHECK valor > 0` |
| `importacoes` | Um lote por arquivo, com contadores e duração | Único por `(usuario_id, arquivo_hash)`: o mesmo arquivo não entra duas vezes |
| `importacao_itens` | Uma linha do extrato: dados originais, normalizados, status, sugestão, confiança e **efeito aplicado** | `hash_dedup` único (índice parcial): a mesma linha não entra duas vezes nem vinda de arquivos diferentes |
| `regras` | Condições e ações em JSON, prioridade, contador de execuções | Estrutura validada pelo mesmo registro do motor |
| `orcamentos` | Teto mensal por categoria e % de alerta | Um por categoria |
| `fechamentos` | Fechamento do mês (sobra, quanto foi para a reserva) | Único por `(usuario_id, competencia)`: fechar duas vezes não move dinheiro duas vezes |
| `execucoes_automacao` | Histórico do que as automações fizeram | Único por `(usuario_id, chave)`: o alerta de 80% do orçamento sai uma vez por mês |
| `inscricoes_push` | Endpoint e chaves de push por aparelho | Endpoint único |
| `preferencias_notificacao` | O que avisar, com quantos dias e em que hora | PK = `usuario_id` |
| `lembretes` | Outbox de notificações: agendado, enviado, tentativas, erro | Único por `(usuario_id, chave)`; índice `(status, agendado_para)` para o worker |

## Idempotência pelo banco

Várias garantias são restrições `UNIQUE` em vez de verificação no código, porque a verificação no código perde para duas requisições simultâneas:

| Operação repetida | Restrição | Comportamento |
|---|---|---|
| Fila offline reenvia o lançamento | `transacoes.client_id` | Devolve o registro existente |
| Mesmo extrato enviado de novo | `importacoes (usuario_id, arquivo_hash)` | Devolve o lote anterior (`ja_existia`) |
| Mesma linha em outro arquivo | `importacao_itens.hash_dedup` | Item vira `duplicado` |
| Worker planeja o mesmo lembrete | `lembretes (usuario_id, chave)` + `ON CONFLICT DO NOTHING` | Nada acontece |
| Fechar o mês duas vezes | `fechamentos (usuario_id, competencia)` | Segunda chamada não move dinheiro |

## Migrações

| Revisão | O que faz |
|---|---|
| `aff663516ec3`, `b9ba38a434e1` | Esquema inicial e autenticação |
| `c1a2b3c4d5e6` | Finanças a dois: casa, convites, contas fixas, cartões, acertos |
| `d2b3c4d5e6f7` | `client_id` e cores da marca |
| `e3c4d5e6f7a8` | Importação de extratos |
| `f4d5e6f7a8b9` | Migração **de dados** em Python: recalcula `estabelecimento` com a mesma função do app (a versão em SQL divergia) |
| `a5e6f7a8b9c0` | Notificações e calendário |
| `b6f7a8b9c0d1` | Automações |
| `c7a8b9c0d1e2` | Alinha models e banco (timestamps `NOT NULL`), problema encontrado pelo `alembic check` |

Os testes criam o banco `<nome>_test` a partir dos models e rodam cada teste dentro de uma transação desfeita no fim (`conftest.py`).
