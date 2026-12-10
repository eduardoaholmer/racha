# Racha — finanças a dois

App full stack de finanças para casais: cada pessoa tem login, as contas da casa são divididas, extratos bancários são importados e conciliados, e um assistente em PT-BR (sem LLM) responde perguntas sobre os dados. Projeto de portfólio: priorize decisões explicáveis e testadas sobre quantidade de tecnologia.

## Onde está o quê

- `backend/` FastAPI + SQLAlchemy 2 + Alembic + PostgreSQL. Regras de cálculo ficam em `app/services/` como funções puras; rotas só carregam dados, chamam serviços e serializam.
- `frontend/` React 19 + Vite + PWA (service worker próprio em `src/sw.js`). Mobile-first, tema escuro padrão.
- `docs/` planejamento e arquitetura. Comece por `docs/MASTER_PLAN.md` e `docs/PROGRESS.md` para saber o estado atual; `ARCHITECTURE.md`, `DATABASE.md`, `SECURITY.md`, `DEPLOYMENT.md`, `TESTING.md` e `adr/` explicam o porquê.
- Produção: `Dockerfile` na raiz (imagem única, `app.producao:app`, API em `/api`), `docker-compose.prod.yml`. Ensaiar local na porta 8020 com `-p racha-prod`.

## Rodar localmente

```bash
docker compose up -d --build                                      # o serviço migrate roda alembic + seed (se vazio) antes da API
docker compose exec backend python -m scripts.seed_demo --resetar   # recria os dados fictícios
```

Nesta máquina (Windows) as portas padrão estão ocupadas: o `docker-compose.override.yml` local (fora do git) publica front em 5180, API em 8010 e Postgres em 5436, e o `.env` tem `CORS_ORIGINS=http://localhost:5180`.

## Testes e qualidade

```bash
docker compose exec backend pytest                 # backend (banco <db>_test, transação desfeita por teste)
docker compose exec backend ruff check app tests scripts
docker compose exec backend mypy app
docker compose exec backend alembic check            # models x migrações
docker compose exec frontend npm test               # vitest
docker compose exec frontend npm run lint && docker compose exec frontend npm run build
```

## Convenções

- Commits em Conventional Commits (commitlint no hook). Termine com `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Código e mensagens de erro em português; identificadores em português, como o restante do código.
- Dinheiro: `Decimal`/`NUMERIC(12,2)`, `ROUND_HALF_UP`, API devolve string decimal. O frontend nunca faz conta de dinheiro.
- Mês na API: `?mes=AAAA-MM`. Toda transação tem `competencia` (dia 1 do mês a que pertence).
- Visibilidade: pessoal = só quem lançou; `lar_id` preenchido = os dois membros. Use `crud/escopo.py`, nunca filtre "na mão".
- Somente dados fictícios em testes, demo e documentação.
- No Windows, o bind mount não repassa eventos de arquivo: o Vite usa polling; se o backend não recarregar, `docker compose restart backend`.
- Não fazer push nem deploy sem autorização explícita.
