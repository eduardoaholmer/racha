# Guia de estudo do Racha

Objetivo: conseguir explicar e modificar qualquer parte do projeto sem ajuda. Como a evolução foi feita em par com IA, este guia é o que transforma "o projeto tem" em "eu sei". Siga na ordem; cada etapa tem leitura, exercício e perguntas de revisão. Marque `[x]` quando conseguir responder às perguntas **sem olhar o código**.

**Ritmo sugerido:** uma etapa a cada 2 ou 3 dias (cerca de 4 semanas).

Antes de começar:

```bash
docker compose up -d --build && docker compose run --rm backend alembic upgrade head
docker compose exec backend python -m scripts.seed_demo --resetar
docker compose exec backend pytest -q
```

Crie uma branch `estudo/` para os exercícios e não faça merge dela.

---

## Etapa 1: o modelo e o dinheiro
- [ ] Ler `docs/DATABASE.md`, `backend/app/models/transacao.py`, `lar.py`, `categoria.py`.
- [ ] Ler `app/services/dinheiro.py`, `datas.py`, `divisao.py` e os testes `tests/test_calculos.py`, `test_datas_dinheiro.py`.

**Exercício:** escreva um teste para `partes_justas` com total R$ 100,01 e divisão meio a meio. Quem fica com o centavo? Por quê?
**Desafio:** adicione a regra de divisão `PERSONALIZADA` (ex.: 70/30 fixo). Model, migração, serviço, schema e teste.

**Revisão:**
1. Por que `Decimal` e não `float`? Mostre um exemplo em que float erra.
2. O que é competência? Dê o exemplo da compra no cartão depois do fechamento.
3. Por que o segundo membro fica com `total − parte` em vez de arredondar as duas partes?

## Etapa 2: quem vê o quê
- [ ] Ler `app/crud/escopo.py`, `app/api/deps.py`, `tests/test_visibilidade.py`.
- [ ] Seguir uma requisição de `GET /transacoes` da rota até o SQL. Ligue `echo=True` no engine (`app/db/session.py`) só na sua branch para ver a consulta.

**Exercício:** crie um teste em que a Bia tenta `PUT /transacoes/{id}` num lançamento pessoal do Edu. Qual status deve voltar e por quê?
**Desafio:** escreva uma política de Row-Level Security no Postgres para `transacoes` (só no papel, ou numa branch) e explique o que ela acrescenta ao `filtro_visivel`.

**Revisão:**
1. Por que 404 e não 403 para o recurso de outra casa?
2. Onde está a garantia de que uma pessoa só participa de uma casa?
3. Cite três lugares do código que usam `filtro_visivel`.

## Etapa 3: idempotência
- [ ] Ler `docs/adr/0002-fila-offline-idempotente.md`, `app/crud/transacao.py` (o `client_id`), `frontend/src/lib/fila.js`, `context/FilaContext.jsx`, `tests/test_idempotencia.py`.
- [ ] Reproduzir no navegador: pare o backend (`docker compose stop backend`), lance uma despesa, veja "1 pendente", suba o backend e confira que entrou uma vez só.

**Exercício:** explique, desenhando uma linha do tempo, por que `if not existe: inserir` falha com duas requisições ao mesmo tempo e a restrição `UNIQUE` não.
**Desafio:** faça a geração de contas fixas (`services/recorrencias.py`) aguentar duas chamadas simultâneas. Ela já aguenta? Prove com um teste.

**Revisão:**
1. Quem gera o `client_id`, e por que não o servidor?
2. O que acontece ao sair com lançamentos pendentes?
3. Liste as cinco operações idempotentes do projeto e a restrição de cada uma (`DATABASE.md`).

## Etapa 4: importação (a parte mais densa; reserve uma semana)
- [ ] Ler `docs/specs/02-importacao.md`, ADRs 0003 e 0004.
- [ ] Ler na ordem:
  - `importacao/parsers.py`
  - `normalizacao.py`
  - `conciliacao.py`
  - `classificador.py`
  - `pipeline.py`
- [ ] Importar `docs/demo/extratos/nubank_conta_dez.csv` pela tela e abrir cada item: por que cada um foi lançado, conciliado ou mandado para revisão?
- [ ] Rodar `python -m scripts.avaliar_categorizacao` e `python -m scripts.benchmark_importacao`.

**Exercícios:**
1. Escreva um perfil novo de CSV para um banco fictício com colunas `data;historico;valor` e teste com um arquivo seu.
2. Calcule à mão a probabilidade do Naive Bayes para uma descrição curta com dois exemplos de treino. Confira com o código.
3. Rode o `cProfile` no benchmark (`python -m cProfile -s cumtime -m scripts.benchmark_importacao | head -40`) e encontre a função mais cara hoje.

**Desafio:** suporte a extrato em PDF de **um** banco. Onde entra, o que muda nos limites de tamanho e que riscos de segurança aparecem?

**Revisão:**
1. Quais são os três níveis de deduplicação e o que cada um pega?
2. Por que a ordem da conciliação importa? Dê o exemplo do Pix com o valor do aluguel.
3. Por que o estabelecimento nunca visto tem confiança limitada abaixo de 0,80?
4. Como o desfazer sabe o que reverter? O que ele **não** desfaz?
5. Quais foram as três causas da lentidão de 38 s?

## Etapa 5: automações e lembretes
- [ ] Ler `automacoes/motor.py`, `automacoes/servico.py`, ADR 0006, `tests/test_automacoes.py`.
- [ ] Ler `notificacoes/planejador.py`, `despachante.py`, `ical.py`, `worker.py`, ADR 0005, `tests/test_notificacoes.py`.

**Exercício:** adicione o operador `termina_com` no registro do motor e um teste. Quantos arquivos você precisou mudar? Por quê?
**Desafio:** rode dois workers ao mesmo tempo (`docker compose up -d --scale worker=2`) e prove pelos logs que nenhum lembrete saiu duas vezes.

**Revisão:**
1. O que `FOR UPDATE SKIP LOCKED` faz, e o que aconteceria sem `SKIP LOCKED`?
2. Por que o token do calendário é guardado como SHA-256?
3. Por que o alerta de orçamento de 80% não sai duas vezes no mesmo mês?

## Etapa 6: assistente
- [ ] Ler `docs/specs/05-assistente.md`, ADR 0007.
- [ ] Ler na ordem: `assistente/texto.py`, `entidades.py`, `intencoes.py`, `conhecimento.py`, `assistente.py`, `consultas.py`.
- [ ] Rodar `python -m scripts.avaliar_assistente --erros` e explicar cada erro.

**Exercícios:**
1. Faça à mão o TF-IDF de duas frases curtas e o cosseno entre elas.
2. Escreva cinco perguntas novas que você acha que o assistente erra. Rode. Acertou a previsão?

**Desafio:** trate negação ("quanto gastamos **sem** contar o aluguel"). Escreva primeiro 10 perguntas de teste numa base **nova**, faça o commit, só depois implemente, e reporte a acurácia nessa base.

**Revisão:**
1. Por que mascarar as entidades antes de classificar?
2. O que `decidir()` faz quando a 1ª e a 2ª intenções estão muito próximas?
3. Por que o servidor não guarda a conversa?
4. Por que existe uma base cega, e por que ela foi commitada antes dos ajustes?

## Etapa 7: front e PWA
- [ ] Ler `frontend/src/sw.js`, `vite.config.js`, `lib/pwa.js`, `lib/useDados.js`, `components/ui/Card.jsx`, `App.jsx`, ADR 0001.
- [ ] DevTools → Application: veja o service worker, o Cache Storage e o IndexedDB com o app aberto.

**Exercício:** mude uma tela para carregar sob demanda e confira no build (`npm run build`) que virou outro arquivo.
**Desafio:** escreva um teste Playwright para o fluxo offline (o projeto ainda não tem testes de ponta a ponta).

**Revisão:**
1. Como o service worker sabe que uma requisição é da API?
2. Por que `sw.js` é servido com `no-cache` e `assets/*` com cache de um ano?
3. O que causava o CLS de 0,598 e como foi resolvido?

## Etapa 8: produção, segurança e CI
- [ ] Ler `Dockerfile`, `app/producao.py`, `scripts/iniciar.sh`, `core/middleware.py`, `core/logs.py`, `.github/workflows/ci.yml`, `docs/SECURITY.md`, `DEPLOYMENT.md`, ADR 0008.
- [ ] Subir a imagem de produção na porta 8020 (`DEPLOYMENT.md`, "Ensaiar localmente") e olhar os cabeçalhos com `curl -I`.

**Exercício:** dispare 11 logins errados seguidos e observe o 429 e o `Retry-After`.
**Desafio:** troque o token do `localStorage` por cookie `HttpOnly` com CSRF. Liste antes tudo o que quebra (fila, service worker, testes).

**Revisão:**
1. Por que o app recusa subir com `SECRET_KEY` curta em produção?
2. O que a CSP impede, e o que ela não impede?
3. O que `alembic check` encontrou ao ser ligado?
4. Que campos podem entrar no log, e onde isso é garantido?

---

## Prova final (faça sem consultar)
1. Desenhe a arquitetura no papel, com o caminho de uma linha de extrato até virar lançamento.
2. Explique em 2 minutos, em voz alta, os três problemas mais difíceis do projeto (grave e assista).
3. Implemente uma mudança pequena de ponta a ponta (ex.: o campo "observação" na transação: migração, model, schema, rota, tela, teste) em menos de 1 hora.

Quando os três passarem, o projeto é seu de verdade, no sentido que importa numa entrevista.
