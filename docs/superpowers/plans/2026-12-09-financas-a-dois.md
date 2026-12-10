# Finanças a dois — plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implementar o app de finanças de casal descrito na spec: lar com dois logins, contas a pagar, saldo previsto, divisão com acerto, cartões e faturas, moradia, reserva e destaques, com o visual do canvas.

**Architecture:** `transacoes` segue como livro-razão único, ganhando `competencia`, escopo (`lar_id`) e campos de vencimento/pagamento/cartão. Toda regra de cálculo fica em `backend/app/services/` como funções puras sobre dataclasses (testáveis sem banco); as rotas carregam dados, chamam o serviço e serializam. O frontend só formata valores que a API devolve.

**Tech Stack:** FastAPI 0.115, SQLAlchemy 2.0, Alembic, PostgreSQL 16, pytest + httpx; React 19 + Vite 8, React Router 7, Recharts, lucide-react, @fontsource (Inter, Space Grotesk), vitest.

**Spec:** `docs/superpowers/specs/2026-12-09-financas-a-dois-design.md` (+ `2026-12-09-visao-geral-referencia.html`)

## Global Constraints

- Dinheiro sempre `Decimal`/`NUMERIC(12,2)`; arredondamento `ROUND_HALF_UP` em centavos; API devolve string decimal.
- Mês na API: query param `mes=AAAA-MM`; competência no banco: `date` do dia 1.
- Visibilidade: `(usuario_id = eu AND lar_id IS NULL) OR lar_id = meu_lar`.
- Lar: no máximo 2 membros; convite expira em 7 dias; cores padrão `#4f46e5` (1º) e `#fb923c` (2º).
- Regra de divisão padrão `METADE`.
- Referência de moradia 30%, escala 0–60%; faixas ≤30 verde, ≤40 âmbar, >40 vermelho.
- Commits no padrão Conventional Commits (commitlint), terminando com `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Testes do backend rodam em `docker compose exec backend pytest`.

## Estrutura de arquivos

**Backend (novos)**
- `app/services/datas.py` — competência, clamp de dia, soma de meses, competência/vencimento de fatura.
- `app/services/dinheiro.py` — `centavos`, `dividir_em_parcelas`, `percentual`.
- `app/services/divisao.py` — cálculo da divisão e acerto pendente.
- `app/services/previsao.py` — saldo previsto.
- `app/services/moradia.py` — percentual de moradia e faixa.
- `app/services/faturas.py` — agregação de faturas, status, limite livre.
- `app/services/recorrencias.py` — `gerar_mes` (usa banco) + `vencimento_da_recorrencia` (puro).
- `app/crud/escopo.py` — `lar_id_de`, `filtro_visivel`, `ids_membros`.
- `app/crud/carregar.py` — carregamento de transações do mês em dataclasses para os serviços.
- `app/models/lar.py`, `convite.py`, `recorrencia.py`, `cartao.py`, `fatura_paga.py`, `acerto.py`.
- `app/schemas/lar.py`, `recorrencia.py`, `cartao.py`, `painel.py`.
- `app/api/routes/lar.py`, `recorrencia.py`, `cartao.py`, `painel.py` (contas-a-pagar, saldo-previsto, divisao, acertos, moradia, reserva, destaques).
- `alembic/versions/c1a2b3c4d5e6_financas_a_dois.py`.
- `tests/conftest.py`, `tests/test_*.py`.

**Backend (modificados)** — `models/categoria.py`, `models/transacao.py`, `models/usuario.py`, `models/enums.py`, `models/__init__.py`, `crud/categoria.py`, `crud/transacao.py`, `crud/dashboard.py`, `routes/categoria.py`, `routes/transacao.py`, `routes/auth.py` (`/auth/me` com lar), `schemas/*`, `main.py`, `alembic/env.py`, `requirements.txt`.

**Frontend** — `src/styles/tokens.css`, `src/lib/formato.js` (+ teste), `src/context/MesContext.jsx`, `src/context/TemaContext.jsx`, `src/components/ui/*`, `src/components/Layout.jsx`, `src/components/Sidebar.jsx`, `src/components/CabecalhoMes.jsx`, `src/components/AdicionarModal.jsx`, `src/pages/visao-geral/*Card.jsx`, `src/pages/*Page.jsx`, `src/api/*.js`.

---

## Entrega 1 — Base

### Task 1: Infra de testes do backend

**Files:** Create `backend/tests/__init__.py`, `backend/tests/conftest.py`, `backend/tests/test_smoke.py`, `backend/pytest.ini`; Modify `backend/requirements.txt` (+ `pytest==8.3.3`, `httpx==0.27.2`).

**Interfaces — Produces:**
- fixture `db` (Session ligada a uma conexão com transação externa; `join_transaction_mode="create_savepoint"`, rollback ao fim).
- fixture `client` (TestClient com `get_db` sobrescrito).
- helper `novo_usuario(client, nome, email) -> dict` retorna `{"id", "headers"}`.
- O banco de teste é `<db>_test`, criado se não existir; schema via `Base.metadata.create_all` uma vez por sessão.

- [ ] Escrever `test_smoke.py`: cadastra usuário, faz login, cria categoria e transação, `GET /transacoes/` devolve 1 item.
- [ ] Rodar e ver falhar (sem conftest).
- [ ] Implementar conftest (define `DATABASE_URL` de teste antes de importar `app`).
- [ ] Rodar e ver passar. Commit `test: add pytest infrastructure with transactional fixtures`.

### Task 2: Helpers de data e dinheiro (puros)

**Files:** Create `app/services/__init__.py`, `app/services/datas.py`, `app/services/dinheiro.py`, `tests/test_datas_dinheiro.py`.

**Interfaces — Produces:**
- `parse_mes(s: str) -> date` (`"2026-12"` → `date(2026,12,1)`; inválido → `ValueError`)
- `competencia_de(d: date) -> date`
- `somar_meses(comp: date, n: int) -> date`
- `dia_no_mes(comp: date, dia: int) -> date` (clamp ao último dia)
- `competencia_da_compra(d: date, dia_fechamento: int) -> date`
- `vencimento_da_fatura(comp: date, dia_fechamento: int, dia_vencimento: int) -> date`
- `centavos(v) -> Decimal`; `dividir_em_parcelas(total: Decimal, n: int) -> list[Decimal]` (resto na 1ª); `percentual(parte, total) -> Decimal` (1 casa decimal; 0 se total = 0)

**Casos de teste:** fevereiro com dia 31 → 28/29; compra no dia do fechamento fica no mês, dia seguinte vai pro próximo; dezembro + 1 = janeiro do ano seguinte; vencimento ≤ fechamento vence no mês seguinte; 100,00 / 3 → [33,34, 33,33, 33,33]; percentual(7666.22, 28000) = 27.4.

- [ ] Testes → falha → implementação → passa → commit `feat(backend): add date and money helpers`.

### Task 3: Schema novo (models + migration)

**Files:** Create os models listados; Modify `enums.py` (+ `RegraDivisao`, `PapelCategoria`), `usuario.py` (+ `orcamento_dia_a_dia`), `categoria.py` (+ `lar_id`, `papel`, `icone`), `transacao.py` (+ `lar_id`, `pago_por`, `vencimento`, `pago_em`, `competencia`, `recorrencia_id`, `cartao_id`, `parcela_grupo`, `parcela_num`, `parcela_total`, `pulada`), `models/__init__.py`, `alembic/env.py`; Create migration.

**Migration:** cria `lares`, `lar_membros`, `convites`, `cartoes`, `recorrencias`, `faturas_pagas`, `acertos`; adiciona colunas; backfill `competencia = date_trunc('month', data)` e `pago_em = data`; `competencia` NOT NULL; índice único parcial `(recorrencia_id, competencia) WHERE recorrencia_id IS NOT NULL`; índices `(lar_id, competencia)` e `(usuario_id, competencia)`.

- [ ] Teste: `test_schema.py` — cria lar, membro, cartão, recorrência, transação com todos os campos; segunda transação com mesma `(recorrencia_id, competencia)` levanta `IntegrityError`.
- [ ] Implementar; `alembic upgrade head` no banco de dev; `alembic downgrade -1 && alembic upgrade head` sem erro.
- [ ] Commit `feat(backend): add schema for households, cards, recurrences and settlements`.

### Task 4: Visibilidade em categorias e transações

**Files:** Create `app/crud/escopo.py`; Modify `crud/categoria.py`, `crud/transacao.py`, `crud/dashboard.py`, `routes/categoria.py`, `routes/transacao.py`, `schemas/categoria.py`, `schemas/transacao.py`; Test `tests/test_visibilidade.py`.

**Interfaces — Produces:**
- `lar_id_de(db, usuario_id) -> int | None`
- `ids_membros(db, lar_id) -> list[int]`
- `filtro_visivel(model, usuario_id, lar_id) -> ColumnElement[bool]`
- `TransacaoCreate` ganha `da_casa: bool = False`, `pago_por: int | None`, `vencimento: date | None`, `cartao_id: int | None`, `parcelas: int = 1` (1–48). `POST /transacoes/` devolve **lista** quando `parcelas > 1`? Não: devolve sempre a 1ª parcela (`TransacaoResponse`), as demais ficam criadas.
- `TransacaoResponse` ganha `lar_id`, `pago_por`, `vencimento`, `pago_em`, `competencia`, `cartao_id`, `parcela_num`, `parcela_total`, `usuario_id`, `status` (`pago|aberto|atrasado`).
- `CategoriaCreate` ganha `da_casa: bool = False`, `papel`, `icone`; `CategoriaUpdate` ganha `papel`, `icone`.
- `GET /transacoes/?mes=AAAA-MM` (mantém `ano`/`mes` int por compatibilidade) filtra por `competencia` e esconde `pulada`.

**Regras:** `competencia` = `competencia_de(data)`, ou `competencia_da_compra` se `cartao_id`; sem vencimento → `pago_em = data`; com cartão → `pago_em = data`, `vencimento = None`; `pago_por` só pode ser membro do lar (ou o próprio usuário); `da_casa` sem lar → 400; categoria e cartão precisam ser visíveis.

**Casos:** A e B no mesmo lar; A cria pessoal e da casa; B lista e vê só a da casa; B edita a da casa (200) e não acessa a pessoal de A (404); C fora do lar não vê nada; parcelas=3 cria 3 transações com competências consecutivas.

- [ ] Testes → falha → implementação → passa → commit `feat(backend): scope categories and transactions by household`.

### Task 5: Lar e convites

**Files:** Create `routes/lar.py`, `schemas/lar.py`, `crud/lar.py`; Modify `main.py`, `routes/auth.py`, `schemas/usuario.py`; Test `tests/test_lar.py`.

**Interfaces — Produces:**
- `GET /lar` → `{id, nome, regra_divisao, meta_reserva, membros: [{usuario_id, nome, cor, eu: bool}]}` ou 404 sem lar.
- `PUT /lar` (`nome`, `regra_divisao`, `meta_reserva`).
- `POST /lar/convites` → `{codigo, expira_em}` (cria o lar se preciso).
- `GET /lar/convites/{codigo}` → `{lar_nome, convidado_por, valido: bool}` (sem auth? com auth).
- `POST /lar/convites/{codigo}/aceitar` → lar; erros 400 com `detail` em português.
- `PUT /lar/membros/eu` (`cor`).
- `GET /auth/me` ganha `lar_id`, `orcamento_dia_a_dia`; `PUT /auth/me` altera `nome`, `orcamento_dia_a_dia`.

**Casos:** criar convite cria lar com A como membro; B aceita → 2 membros, cores padrão; C aceita outro convite do mesmo lar → 400 "lar completo"; convite expirado → 400; usado → 400; B já em lar → 400.

- [ ] Testes → falha → implementação → passa → commit `feat(backend): add household and invite endpoints`.

## Entrega 2 — Contas a pagar e recorrências

### Task 6: Recorrências e geração do mês

**Files:** Create `models/recorrencia.py` (já na Task 3), `services/recorrencias.py`, `crud/recorrencia.py`, `routes/recorrencia.py`, `schemas/recorrencia.py`; Modify `routes/transacao.py` (delete de gerada = `pulada`); Test `tests/test_recorrencias.py`.

**Interfaces — Produces:**
- `vencimento_da_recorrencia(comp: date, dia: int) -> date`
- `vigente(rec, comp) -> bool` (`inicio <= fim do mês` e `fim` nulo ou ≥ comp)
- `gerar_mes(db, usuario_ids: list[int], lar_id: int | None, comp: date) -> None` — idempotente, `INSERT … ON CONFLICT DO NOTHING`.
- CRUD `/recorrencias` (lista visível; `da_casa`, `pago_por`, `cartao_id`, `estimado`, `destaque`, `ativa`).

**Casos:** gerar duas vezes não duplica; dia 31 em fevereiro vence dia 28; recorrência com `inicio` em março não gera em fevereiro; excluir lançamento gerado marca `pulada` e não volta; recorrência com cartão gera com `cartao_id`, `pago_em = data`, `vencimento = None`.

- [ ] Testes → falha → implementação → passa → commit `feat(backend): add recurring bills with on-demand monthly generation`.

### Task 7: Cartões e faturas

**Files:** Create `services/faturas.py`, `crud/cartao.py`, `routes/cartao.py`, `schemas/cartao.py`; Test `tests/test_faturas.py`.

**Interfaces — Produces:**
- dataclass `Compra(cartao_id, competencia, valor)`
- `total_por_competencia(compras) -> dict[(cartao_id, comp), Decimal]`
- `status_fatura(hoje, comp, dia_fechamento, paga: bool) -> "aberta"|"fechada"|"paga"`
- `limite_livre(limite, compras, competencias_pagas: set) -> Decimal`
- CRUD `/cartoes`; `GET /cartoes/resumo?mes=` → `{total_mes, cartoes: [{id, nome, cor, limite, limite_livre, fatura: {competencia, valor, status, vencimento}, proximas: [{competencia, valor, status}] x3}]}`; `GET /faturas/{cartao_id}/{mes}` → compras; `POST|DELETE /faturas/{cartao_id}/{mes}/pagar`.

**Casos:** compras em 2 competências somam certo; limite livre exclui competências pagas; status nos três cenários; parcelas aparecem nas próximas faturas.

- [ ] Testes → falha → implementação → passa → commit `feat(backend): add credit cards with computed invoices`.

### Task 8: Contas a pagar e alertas

**Files:** Modify `routes/painel.py` (criar), `schemas/painel.py`, `crud/carregar.py`; Test `tests/test_contas_a_pagar.py`.

**Interfaces — Produces:**
- `GET /contas-a-pagar?mes=` → `{total, em_aberto, pagas, quantidade, proxima: date|null, dias: [{dia, quantidade, total}], itens: [{tipo: "transacao"|"fatura", id, cartao_id, descricao, valor, vencimento, status}]}`
- `POST|DELETE /transacoes/{id}/pagar`
- `GET /contas-a-pagar/alertas` → itens em aberto com vencimento ≤ hoje+3 (mês atual e anterior).

**Casos:** lista inclui pessoais com vencimento e da casa com `pago_por = eu`, exclui as do parceiro; inclui fatura do meu cartão; pagar muda status e contagem.

- [ ] Testes → falha → implementação → passa → commit `feat(backend): add bills-to-pay endpoint`.

## Entrega 3 — Renda e saldo previsto

### Task 9: Saldo previsto

**Files:** Create `services/previsao.py`; Modify `routes/painel.py`; Test `tests/test_previsao.py`.

**Interfaces — Produces:** `calcular_saldo_previsto(renda, parte_casa, contas_pessoais, gasto_dia_a_dia, orcamento) -> SaldoPrevisto(salario, casa, pessoais, dia_a_dia, sobra, pct_*)`; `GET /saldo-previsto?mes=`.

**Casos:** números do canvas (28000; 7666,22; 14529,50; 500 → 5304,28 e 27,4/51,9/1,8/18,9%); dia a dia usa o maior entre orçamento e gasto; salário zero → percentuais 0.

- [ ] Testes → falha → implementação → passa → commit `feat(backend): add forecast balance`.

## Entrega 4 — Divisão e acerto

### Task 10: Divisão e acertos

**Files:** Create `services/divisao.py`; Modify `routes/painel.py`; Test `tests/test_divisao.py`.

**Interfaces — Produces:** dataclass `ItemCasa(descricao, valor, pago_por, categoria_papel)`; `calcular_divisao(itens, membros: list[int], regra, rendas: dict[int, Decimal], acertos: list[Acerto]) -> Divisao(total, pago: dict, pct_pago: dict, parte_justa: dict, pendente: {de, para, valor} | None)`; `GET /divisao?mes=`; `POST /acertos?mes=`.

**Casos:** números do canvas (15.332,44; 8.199,90 / 7.132,54; 533,68); proporcional com rendas 28000/12000 → 70/30; rendas zero → 50/50; total ímpar em centavos fecha; acerto feito zera pendente; novo lançamento depois do acerto gera pendente residual.

- [ ] Testes → falha → implementação → passa → commit `feat(backend): add household split and settlements`.

## Entrega 6 — Moradia, reserva, destaques (backend)

### Task 11: Moradia, reserva, destaques e teste de referência

**Files:** Create `services/moradia.py`; Modify `routes/painel.py`; Test `tests/test_moradia.py`, `tests/test_referencia_canvas.py`.

**Interfaces — Produces:** `calcular_moradia(itens_moradia: list[(descricao, icone, valor_meu, valor_total)], renda_minha, renda_casal, base) -> Moradia(valor, pct, faixa, itens)`; `GET /moradia?mes=&base=`; `GET /reserva` → `{casa, pessoal, meta, serie: [{competencia, acumulado}]}`; `GET /destaques?mes=`.

**Teste de referência (API):** lar A+B, regra METADE; lança as contas do canvas (aluguel 4800 B, reserva 4000 A, apartamento 2332,54 B, cartão da casa 2150 A, condomínio 1580 A, luz 340 A, internet 129,90 A; papéis MORADIA exceto reserva), salário A 28000, contas pessoais de A somando 14529,50, orçamento dia a dia 500 → `/saldo-previsto` sobra 5304.28, `/divisao` total 15332.44 e pendente 533.68 de B para A, `/moradia` valor 5666.22 pct 20.2.

- [ ] Testes → falha → implementação → passa → commit `feat(backend): add housing, reserve and highlights`.

## Frontend

### Task 12: Tokens, tema, formatação e componentes base

**Files:** Create `src/styles/tokens.css`, `src/lib/formato.js`, `src/lib/formato.test.js`, `src/context/TemaContext.jsx`, `src/components/ui/{Card,Valor,BarraSegmentada,BarraReferencia,Pilula,ChipsDia,CartaoVisual,SeletorSegmentado,IconeCirculo,Skeleton}.jsx`, `src/components/ui/ui.css`; Modify `package.json` (+ `lucide-react`, `@fontsource/inter`, `@fontsource/space-grotesk`, dev `vitest`), `src/main.jsx`, `src/index.css`.

**Interfaces — Produces:** `formatarMoeda(v) -> "R$ 7.666,22"`, `partesMoeda(v) -> {inteiro: "5.304", centavos: "28", negativo}`, `formatarPct(v) -> "27%"`, `mesParaTexto("2026-12") -> "Dezembro 2026"`, `mesAbreviado("2027-01") -> "Jan 27"`.

- [ ] Testes vitest dos formatadores → falha → implementar → passa.
- [ ] Tokens claro/escuro, fontes, componentes. Commit `feat(frontend): add design tokens, theme and base ui components`.

### Task 13: Layout (sidebar, cabeçalho do mês, contexto)

**Files:** Create `src/context/MesContext.jsx`, `src/components/Sidebar.jsx`, `src/components/CabecalhoMes.jsx`; Modify `src/components/Layout.jsx`, `src/App.jsx`, `src/context/AuthContext.jsx` (expor `recarregarUsuario`), `src/api/lar.js`.

- [ ] Sidebar com os itens do canvas, status "Não compartilhado"/nome do parceiro, seletor de tema, sair.
- [ ] Cabeçalho com mês (setas + seletor), sino com alertas, botão Adicionar com menu.
- [ ] Rotas novas. Commit `feat(frontend): new app shell with sidebar and month header`.

### Task 14: Visão geral

**Files:** Create `src/pages/visao-geral/{VisaoGeralPage,SaldoPrevistoCard,DivisaoCard,CartoesCard,ContasPagarCard,MoradiaCard,DestaquesCard}.jsx`, `src/api/painel.js`, `src/api/cartoes.js`.

- [ ] Cada card com fetch, skeleton e erro próprios, fiel ao canvas. Commit `feat(frontend): overview page matching the design canvas`.

### Task 15: Páginas e modal Adicionar

**Files:** Create `src/pages/{NossaCasaPage,ConvitePage,ContasDaCasaPage,CartoesPage,NossaRendaPage,NossaReservaPage}.jsx`, `src/components/AdicionarModal.jsx`, `src/api/recorrencias.js`; Modify `TransacoesPage.jsx` (gráficos do dashboard antigo, filtro por competência, escopo), `CategoriasPage.jsx` (papel, ícone, da casa); Delete `DashboardPage.jsx`.

- [ ] Implementar páginas e modal. Commit `feat(frontend): add household, bills, cards, income and reserve pages`.

### Task 16: Verificação e documentação

- [ ] `docker compose exec backend pytest` tudo verde; `npm test` e `npm run build` no front.
- [ ] Roteiro no navegador: cadastro A, convite, cadastro B, aceite, contas, cartão, pagar, acerto, tema escuro.
- [ ] Atualizar `README.md` e `docs/PROGRESSO.md`. Commit `docs: document finanças a dois milestone`.
