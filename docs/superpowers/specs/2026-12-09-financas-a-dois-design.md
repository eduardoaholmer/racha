# Finanças a dois — design

Data: 2026-12-09
Referência visual: `2026-12-09-visao-geral-referencia.html` (canvas "Controle Financeiro — Dashboard", artboard Visão geral).

## Objetivo

Transformar o controle financeiro pessoal num app de finanças de casal: duas pessoas, cada uma com login próprio, ligadas a um **lar**. A Visão geral mostra saldo previsto, contas a pagar por dia de vencimento, divisão da casa com acerto, cartões com faturas, moradia como % do salário e contas em destaque.

## Decisões

| Tema | Decisão |
|---|---|
| Casal | Dois logins, um lar (`lares` + `lar_membros`, máx. 2), entrada por código de convite (sem e-mail) |
| Modelo de dados | `transacoes` continua sendo o livro-razão único; novas tabelas pequenas só para o que não é lançamento |
| Visibilidade | `lar_id` nulo = pessoal (só quem lançou); preenchido = da casa (os dois membros) |
| Dados existentes | Ficam pessoais (`lar_id` nulo) |
| Contas fixas | `recorrencias` como modelo; lançamentos do mês gerados sob demanda, idempotentes |
| Divisão | Regra do lar: `METADE` (padrão) ou `PROPORCIONAL_RENDA` |
| Acerto | Registro próprio (`acertos`), nunca transação |
| Fatura | Calculada a partir das compras; só o pagamento é gravado (`faturas_pagas`) |
| Parcelas | N transações ligadas por `parcela_grupo` |
| Moradia / reserva | Papel da categoria (`NENHUM`, `MORADIA`, `RESERVA`) |
| Destaques | Flags `estimado` e `destaque` na recorrência |
| Cálculo | Todo no backend, em `app/services/` (funções puras); o front só formata |

## 1. Lar, convite e visibilidade

**Tabelas**
- `lares`: `id`, `nome`, `regra_divisao` (`METADE` | `PROPORCIONAL_RENDA`, padrão `METADE`), `meta_reserva` (numeric, nulo), `created_at`.
- `lar_membros`: `lar_id`, `usuario_id` (UNIQUE — um lar por pessoa), `cor` (hex, padrão `#4f46e5` para o primeiro e `#fb923c` para o segundo), `entrou_em`.
- `convites`: `id`, `lar_id`, `codigo` (8 caracteres, UNIQUE), `criado_por`, `expira_em` (+7 dias), `usado_em`, `usado_por`.
- `usuarios` ganha `orcamento_dia_a_dia` (numeric, padrão 0).

**Fluxo**
1. Sem lar o sistema funciona sozinho; sidebar mostra "Não compartilhado".
2. `POST /lar/convites` cria o lar se não existir (o autor vira membro) e devolve código + link `/convite/{codigo}`.
3. `POST /lar/convites/{codigo}/aceitar`: falha se expirado, usado, lar cheio (2) ou se o usuário já está num lar.
4. `GET /lar` devolve lar, membros (nome, cor, renda total do mês corrente) e regra. `PUT /lar` altera nome, regra e meta da reserva.

**Visibilidade** — uma função `escopo_visivel(usuario)` em `crud/utils.py` gera o filtro `(usuario_id = eu AND lar_id IS NULL) OR lar_id = meu_lar`, usada por transações, categorias, recorrências e cartões. Itens da casa são editáveis por qualquer membro. A renda do parceiro é exposta só como total mensal.

## 2. Contas a pagar e recorrências

**`recorrencias`**: `id`, `descricao`, `valor_previsto`, `tipo`, `categoria_id`, `dia_vencimento` (1–31, limitado ao último dia do mês), `inicio` (date), `fim` (date, nulo), `usuario_id`, `lar_id`, `pago_por` (usuário, nulo = quem lançou), `cartao_id` (nulo), `estimado` (bool), `destaque` (bool), `ativa` (bool).

**`transacoes` ganha**: `lar_id`, `pago_por`, `vencimento` (date, nulo), `pago_em` (date, nulo), `recorrencia_id`, `competencia` (date, primeiro dia do mês), `cartao_id`, `parcela_grupo` (uuid), `parcela_num`, `parcela_total`, `pulada` (bool). UNIQUE parcial `(recorrencia_id, competencia)`.

**Geração sob demanda** — `services/recorrencias.gerar_mes(db, escopo, competencia)` cria, para cada recorrência ativa e vigente sem lançamento naquela competência, uma transação com `data = vencimento`, `pago_em` nulo. Chamada no início de todo endpoint que lê um mês. Conflito na UNIQUE é ignorado (`ON CONFLICT DO NOTHING`). Excluir um lançamento gerado marca `pulada = true` (fica oculto, não volta).

**Lançamento comum**: sem vencimento, `pago_em = data`.

**Status** calculado: `pago` (tem `pago_em`), `atrasado` (vencimento < hoje e sem `pago_em`), `aberto`.

**Contas a pagar são as que eu pago**: despesas com vencimento que são pessoais minhas ou da casa com `pago_por` = eu, mais as faturas dos cartões de que sou titular. Compras de cartão não aparecem individualmente (estão na fatura).

**Endpoints**: CRUD `/recorrencias`; `GET /contas-a-pagar?mes=AAAA-MM` → total do mês, total em aberto, nº pagas/total, próxima data em aberto, dias distintos com contagem, itens; `POST|DELETE /transacoes/{id}/pagar`.

## 3. Renda e saldo previsto (pessoal)

`GET /saldo-previsto?mes=` com o mês inteiro (pago ou não):

| Linha | Cálculo |
|---|---|
| Salário | Σ receitas pessoais do usuário na competência |
| Metade da casa | parte justa do usuário nas despesas da casa (seção 4) |
| Contas pessoais | Σ despesas pessoais (`lar_id` nulo) do usuário com vencimento **ou** no cartão — compras da casa no cartão já estão em "metade da casa" |
| Dia a dia | max(`orcamento_dia_a_dia`, Σ despesas pessoais sem vencimento e sem cartão) |

**Competência**: toda transação ganha `competencia` (1º dia do mês a que pertence). Lançamento comum = mês da `data`; compra no cartão = mês da fatura; recorrência = mês gerado. Todas as leituras por mês filtram por `competencia`.
| Sobra | salário − as três acima |

Cada linha com % sobre o salário (0 se salário = 0). Página **Nossa renda** lista receitas e recorrências de receita.

## 4. Divisão da casa e acerto

- Despesas da casa da competência, excluindo `pulada`. Compras de cartão contam uma a uma, com `pago_por` = titular do cartão.
- `pago_por` padrão = quem lançou.
- Parte justa: `METADE` → 50%; `PROPORCIONAL_RENDA` → renda_i / Σ rendas (50% se Σ = 0).
- Arredondamento: `Decimal`, `ROUND_HALF_UP` em centavos; o 2º membro recebe `total − parte do 1º`.
- Saldo do membro = pago − parte justa; positivo recebe.
- **`acertos`**: `id`, `lar_id`, `competencia`, `de_usuario`, `para_usuario`, `valor`, `feito_em`. Pendente = devido − Σ acertos já feitos na competência no mesmo sentido.
- `GET /divisao?mes=` → total, pago por membro, % pago, parte justa, linhas (descrição, valor, quem pagou), acerto pendente. `POST /acertos` registra o pendente atual.
- Lar sem segundo membro: o card mostra o convite em vez da divisão.

## 5. Cartões e faturas

**`cartoes`**: `id`, `nome`, `cor`, `limite`, `dia_fechamento`, `dia_vencimento`, `usuario_id` (titular), `lar_id`.

**Competência da compra**: data ≤ fechamento do mês → fatura do mês; senão do mês seguinte. A fatura da competência M vence no `dia_vencimento` de M (se `dia_vencimento` ≤ `dia_fechamento`, vence em M+1).

**Parcelas**: `POST /transacoes` com `parcelas = N` cria N transações (valor dividido em centavos, resto na 1ª), mesmo `parcela_grupo`, competências consecutivas.

**Fatura** = Σ compras do cartão na competência. Status: `aberta` (hoje ≤ fechamento), `fechada`, `paga` (existe em `faturas_pagas`).
**`faturas_pagas`**: `cartao_id`, `competencia`, `valor`, `pago_em` (UNIQUE cartão+competência).
**Limite livre** = limite − Σ compras do cartão em competências sem pagamento.

Endpoints: CRUD `/cartoes`; `GET /cartoes/resumo?mes=` (cartões com fatura do mês, status, vencimento, limite livre, e as faturas do mês e dos 2 seguintes); `GET /faturas/{cartao_id}/{AAAA-MM}`; `POST|DELETE /faturas/{cartao_id}/{AAAA-MM}/pagar`.

## 6. Moradia, reserva e destaques

- `categorias` ganha `papel` (`NENHUM` | `MORADIA` | `RESERVA`) e `icone` (nome de uma lista fechada).
- **Moradia** `GET /moradia?mes=&base=pessoal|casal`: pessoal = parte justa do usuário nas despesas da casa com papel MORADIA ÷ renda do usuário; casal = total MORADIA da casa ÷ Σ rendas. Itens por categoria. Faixas: ≤ 30% verde, ≤ 40% âmbar, > 40% vermelho. Escala da barra 0–60%.
- **Reserva** `GET /reserva`: aportes pagos (despesas RESERVA) − resgates (receitas RESERVA), separado em casa e pessoal; meta do lar; série mensal acumulada.
- **Destaques** `GET /destaques?mes=`: lançamentos do mês vindos de recorrências com `destaque = true`, com `estimado`, vencimento e descrição.
- **Notificações**: `GET /contas-a-pagar/alertas` → itens em aberto com vencimento ≤ hoje + 3 dias.

## 7. Frontend

- Tokens do canvas em `index.css` (claro) e `[data-theme="dark"]`; seletor de tema na sidebar com `localStorage`, padrão do sistema.
- Fontes Inter e Space Grotesk via `@fontsource`; ícones `lucide-react`.
- Componentes em `src/components/ui/`: `Card`, `Valor`, `BarraSegmentada`, `BarraReferencia`, `Pilula`, `ChipsDia`, `CartaoVisual`, `SeletorSegmentado`, `IconeCirculo`.
- `Layout` = sidebar + cabeçalho de mês; mês em `MesContext` sincronizado com `?mes=`.
- Visão geral: um componente por card, cada um com seu fetch, skeleton e erro isolado.
- Páginas: Visão geral, Transações (com os gráficos antigos), Cartões, Nossa casa, Nossa reserva, Nossa renda, Categorias, Contas da casa, `/convite/:codigo`.
- Modal "+ Adicionar" com abas Despesa, Receita, Compra no cartão, Conta fixa.
- Dinheiro vem da API como string decimal; front só formata (`Intl.NumberFormat('pt-BR')`).

## 8. Testes

- Backend: `pytest`, banco Postgres de teste (`controle_financeiro_test`) no mesmo container; fixtures criam schema via `Base.metadata.create_all`.
- Unitários em `services/` (previsão, divisão e arredondamento, competência de fatura, parcelas, geração de recorrências, moradia).
- API: convite (limite, expiração, já membro), visibilidade, acerto.
- Teste de referência com os números do canvas: sobra 5.304,28; total casa 15.332,44; acerto 533,68; moradia 5.666,22.
- Frontend: `vitest` para formatação de valores.

## Fora do escopo

Sair do lar / trocar de parceiro, envio de e-mail, importação de extrato, múltiplas moedas, notificações push.

## Entregas

1. Base: lar, convite, visibilidade, layout novo.
2. Contas a pagar e recorrências.
3. Renda e saldo previsto.
4. Divisão da casa e acerto.
5. Cartões e faturas.
6. Moradia, reserva e destaques.
