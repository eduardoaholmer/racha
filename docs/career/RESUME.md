# Currículo, LinkedIn e pitches

Textos prontos para adaptar. Regra de ouro: só use uma frase se conseguir defender cada palavra dela numa entrevista técnica (ver `STUDY_GUIDE.md`). Nada aqui inventa experiência profissional. O Racha é um **projeto pessoal**, e deve aparecer na seção "Projetos".

## O que é implementado, medido ou "a estudar"

| Afirmação | Status | Evidência |
|---|---|---|
| API REST em FastAPI + PostgreSQL com 20 tabelas e 9 migrações Alembic | Implementado | `backend/`, `docs/DATABASE.md` |
| 189 testes de backend, 13 de frontend | Medido | `docs/TESTING.md` |
| Importação de extratos OFX/CSV com conciliação e desfazer | Implementado e testado | `app/importacao/`, ADR 0004 |
| 5.000 linhas importadas em 3,4 s (eram 38 s; profiling com cProfile) | Medido localmente | `scripts/benchmark_importacao.py` |
| Categorização com Naive Bayes: 98,1% automático e 100% de precisão em estabelecimentos conhecidos | Medido em base **sintética** | `scripts/avaliar_categorizacao.py` |
| Assistente sem LLM, 84% de acurácia de intenção em base cega | Medido | ADR 0007 |
| PWA offline com fila idempotente | Implementado e verificado no navegador | ADR 0002 |
| Web Push (VAPID, aes128gcm) | Protocolo testado; **não** testado de ponta a ponta num aparelho | `tests/test_notificacoes.py` |
| CI no GitHub Actions | Implementado e verde no GitHub | [execução do PR #5](https://github.com/eduardoaholmer/sistema-de-controle-financeiro/actions/runs/48456961950) |
| Lighthouse: performance 97 no login (era 64), acessibilidade 100 | Medido localmente | `docs/metricas/` |
| Deploy em produção, usuários, uptime | **Não existe**: não cite | — |
| Row-Level Security, cookie HttpOnly + CSRF, Playwright, Redis | **A estudar** (próximos passos) | `SECURITY.md` |

Quando a demo for publicada, atualize esta tabela e os textos.

---

## Currículo (seção Projetos)

### Português, versão completa

**Racha: finanças para casais (projeto pessoal)**, Python · FastAPI · PostgreSQL · React · PWA · Docker · GitHub Actions
- App full stack em que cada pessoa tem login e as contas da casa são divididas meio a meio ou pela renda; isolamento de dados garantido no servidor por um filtro único de visibilidade, coberto por testes.
- Pipeline de importação de extratos OFX/CSV com deduplicação em 3 níveis, conciliação com contas previstas e categorização por regras, memória e Naive Bayes implementado do zero; reduzi o processamento de 5.000 linhas de 38 s para 3,4 s após profiling.
- Assistente em português sem LLM (TF-IDF, BM25, extração de entidades), avaliado em base cega: 84% de acurácia de intenção.
- PWA offline com fila de lançamentos idempotente (UUID + restrição UNIQUE), Web Push com VAPID e feed iCal.
- Imagem Docker única, CI com lint, checagem de tipos, 189 testes, auditoria de dependências e checagem de migrações; Lighthouse 97 de performance e 100 de acessibilidade no login.

### English, full version

**Racha: personal finance for couples (personal project)**, Python · FastAPI · PostgreSQL · React · PWA · Docker · GitHub Actions
- Full-stack app where each partner has their own login and household bills are split evenly or by income; data isolation enforced server-side by a single visibility filter, covered by tests.
- Bank statement import (OFX/CSV) with 3-level deduplication, reconciliation against planned bills and categorization via rules, memory and a from-scratch Naive Bayes; cut processing of 5,000 lines from 38 s to 3.4 s after profiling.
- Portuguese-language assistant without an LLM (TF-IDF, BM25, entity extraction), evaluated on a blind set: 84% intent accuracy.
- Offline-first PWA with an idempotent entry queue (UUID + UNIQUE constraint), Web Push (VAPID) and an iCal feed.
- Single Docker image; CI with linting, type checking, 189 tests, dependency auditing and migration drift checks; Lighthouse 97 performance and 100 accessibility on the login screen.

### Versões por vaga (troque só os bullets 2 e 3)

| Vaga | Ênfase | Bullet para colocar em destaque |
|---|---|---|
| **Desenvolvimento de software** | Qualidade e decisões | "Documentei 8 decisões de arquitetura (ADRs) com alternativas descartadas; 189 testes contra Postgres real, com transação desfeita por teste." |
| **Full-stack** | Ponta a ponta | "PWA React com service worker próprio, leitura offline do cache e fila no IndexedDB; code splitting e altura reservada nos cards levaram o CLS de 0,598 para 0,058." |
| **Backend** | Dados e consistência | "Idempotência garantida por restrições do banco (UNIQUE, ON CONFLICT, FOR UPDATE SKIP LOCKED) em fila offline, importação e worker de notificações." |
| **Engenharia de dados** | Pipeline e qualidade de dado | "Pipeline de ingestão de extratos: parsing por perfil, normalização de estabelecimentos, deduplicação por hash e FITID, reconciliação e trilha de efeitos reversível por lote." |
| **Automação / IA aplicada** | ML clássico e avaliação | "Classificador Naive Bayes e assistente TF-IDF/BM25 sem LLM, com calibração de confiança e avaliação em bases reservada e cega." |
| **Infra / DevOps** | Entrega e operação | "Imagem Docker multi-stage sem root, migrações no boot, healthchecks de liveness e readiness, logs JSON com lista de campos permitidos, CI com pip-audit, npm audit e alembic check." |

## Palavras-chave (ATS)

Use só as que estão no projeto:
- **Linguagens e frameworks:** Python, FastAPI, SQLAlchemy, Alembic, PostgreSQL, SQL, Pydantic, pytest, mypy, ruff, React, JavaScript, Vite, Service Worker, Workbox, IndexedDB, PWA.
- **Infra e qualidade:** Docker, Docker Compose, GitHub Actions, CI/CD, REST API, JWT, bcrypt, Content Security Policy, rate limiting, OWASP, LGPD.
- **Conceitos:** idempotência, outbox pattern, Web Push, iCalendar, testes automatizados.
- **Dados e ML:** Naive Bayes, TF-IDF, BM25, NLP, ETL, data pipeline, Lighthouse, acessibilidade (WCAG).

---

## LinkedIn

**Título (headline):** Desenvolvedor Python | FastAPI · PostgreSQL · React | Construindo apps que funcionam offline e explicam o que fazem

**Seção "Projetos" / post de lançamento:**
> Construí o Racha, um app de finanças para casais: cada pessoa com seu login, contas da casa divididas de forma justa e extrato do banco importado e conciliado sozinho.
>
> O que deu mais trabalho e mais aprendizado:
> • Importar extrato sem duplicar nada: 3 níveis de deduplicação e uma trilha de efeitos que permite desfazer um lote inteiro.
> • Um assistente que entende "qto gastamos com mercado mês passado?" sem LLM: TF-IDF, BM25 e extração de entidades, medido numa base de perguntas que eu não olhei antes de ajustar.
> • Performance medida, não chutada: 38 s → 3,4 s para 5.000 linhas, depois do profiling.
>
> Python, FastAPI, PostgreSQL, React (PWA), Docker. Código e decisões documentadas: [link do GitHub]

## GitHub

- **Descrição do repositório:** Finance PWA for couples: statement import with reconciliation, an assistant without an LLM, offline-first. FastAPI · PostgreSQL · React.
- **Topics:** `fastapi` `postgresql` `react` `pwa` `offline-first` `personal-finance` `naive-bayes` `tf-idf` `docker` `github-actions`
- Fixe o repositório no perfil e use o GIF do assistente como primeira imagem.

## Portfólio (card)

> **Racha**: finanças a dois. Importa o extrato do banco, reconhece o que já estava previsto e só pergunta o que não tem certeza. Funciona offline e responde perguntas em português sem IA externa. *FastAPI · PostgreSQL · React PWA*

---

## Pitches

### 30 segundos
"Fiz um app de finanças para casais. Cada um tem seu login, as contas da casa são divididas meio a meio ou pela renda, e o extrato do banco entra sozinho: o sistema reconhece o aluguel já previsto, o Pix entre o casal e a fatura do cartão, e só pergunta o que não tem certeza. Também tem um assistente em português que responde 'quanto gastamos com mercado mês passado' sem usar LLM. É Python com FastAPI e Postgres, e React como PWA que funciona offline."

### 2 minutos (técnico)
1. **Problema** (15 s): dinheiro do casal é meio pessoal, meio compartilhado, e o extrato do banco chega bagunçado.
2. **Arquitetura** (20 s): monólito modular em FastAPI e Postgres, worker de lembretes e PWA React numa imagem só. Todo acesso a dados passa por um filtro único de visibilidade.
3. **Parte difícil 1, importação** (35 s): deduplicação por hash de arquivo, de linha e FITID; conciliação em ordem de especificidade; categorização em cascata que só decide sozinha com confiança ≥ 0,80; desfazer por trilha de efeitos. O profiling tirou um O(n·m) e levou 5.000 linhas de 38 s para 3,4 s.
4. **Parte difícil 2, offline** (20 s): a fila no aparelho manda um UUID, e uma restrição UNIQUE no banco faz o reenvio não duplicar. Prefiro a garantia no banco à verificação no código, por causa de condição de corrida.
5. **Parte difícil 3, assistente sem LLM** (20 s): TF-IDF, BM25, entidades com tolerância a erro de digitação, e avaliação numa base cega: 84%.
6. **Fechamento** (10 s): CI com tipos, testes, auditoria de dependências e checagem de migrações; o próximo passo é sessão em cookie HttpOnly.

### Deep dive (5–10 min)
Siga a estrutura do `PROJECT_DEEP_DIVE.md`: problema → arquitetura → escolha **dois** dos seis problemas difíceis conforme a vaga (backend: idempotência e importação; dados: importação e categorização; front: offline e performance) → o que faria diferente. Tenha aberto o diagrama do `ARCHITECTURE.md` e um teste para mostrar.

---

## Como falar do uso de IA

Se perguntarem, ou proativamente quando o processo valoriza isso:
> "A evolução do projeto foi feita em par com IA (Claude Code). Eu defini o produto, as restrições (sem custo, sem LLM, dados fictícios, tudo medido) e conduzi as decisões; depois estudei o código até conseguir explicar e alterar cada parte. Posso abrir qualquer arquivo e explicar agora."

Só diga a última frase depois de passar na "prova final" do `STUDY_GUIDE.md`.
