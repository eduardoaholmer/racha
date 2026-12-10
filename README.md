# Racha — money for two

[![CI](https://github.com/eduardoaholmer/racha/actions/workflows/ci.yml/badge.svg)](.github/workflows/ci.yml)
![Python 3.12](https://img.shields.io/badge/python-3.12-3776AB)
![FastAPI](https://img.shields.io/badge/FastAPI-0.166-009688)
![PostgreSQL 16](https://img.shields.io/badge/PostgreSQL-16-4169E1)
![React 19](https://img.shields.io/badge/React-19-61DAFB)
![PWA](https://img.shields.io/badge/PWA-offline--first-5A0FC8)

🇧🇷 [Leia em português](README.pt-BR.md)

A personal-finance PWA for couples. Each partner has their own login; household bills are shared and split; bank statements are imported, reconciled against what was already planned, and categorized automatically; a Portuguese-speaking assistant answers questions about the data **without an LLM**. All data in this README is fictitious.

<p align="center">
  <img src="docs/img/assistente.gif" alt="Assistant answering questions about spending, a follow-up question and the household split, on a phone" width="300">
  <img src="docs/img/mobile-visao-geral.png" alt="Overview on a phone: forecast balance and household split" width="300">
</p>

![Desktop overview](docs/img/desktop-visao-geral.png)

## Why it exists

Couples' finance apps treat money as one shared pot or as two strangers. Real couples have both: personal spending that is nobody else's business and household bills that need to be split fairly, by half or in proportion to income. Bank data never arrives tidy. Racha is built around those two facts.

## What it does

| Area | Highlights |
|---|---|
| **Statement import** | OFX (SGML and XML) and CSV (Nubank account/card, Inter, generic) · idempotent (file hash + per-line hash + FITID) · **reconciliation** against planned bills, card invoices, salaries and the partner's Pix transfer · categorization by rules → memory → hand-written Naive Bayes, with calibrated confidence · uncertain lines go to a review queue · **undo** reverts exactly the recorded effects |
| **Assistant (no LLM)** | Portuguese normalization with a synonym lexicon and typo tolerance · entity extraction (periods like "últimos 3 meses", categories, merchants, people, amounts) · TF-IDF intent classifier with entity masking · BM25 help articles · asks to clarify when unsure · **every answer says what it understood** · follow-ups ("e no mês passado?") |
| **Household** | Invite by code · personal vs household visibility enforced server-side · split by half or by income · settlement suggestion · bills, cards and invoices, savings goal |
| **Automations** | Rule engine (conditions/actions in a registry) applied during import · rule suggestions learned from corrections · budgets with one alert per threshold per month · idempotent month close · detected subscriptions → recurring bill |
| **Reminders & calendar** | Web Push (VAPID) per device · idempotent outbox worker with retries · private, revocable iCal feed for due dates |
| **PWA** | Installable, dark-first brand · works offline: reads from cache, entries queued in IndexedDB with an idempotency key · Web Share Target (share a statement from the bank app straight into the import) · signing out wipes local data |
| **Privacy** | Data export (JSON) and account deletion · logs with an allow-list of fields (no descriptions, amounts or e-mails) · no third-party AI or fonts |

## Architecture

```mermaid
flowchart LR
    PWA[React PWA<br/>service worker + IndexedDB queue] -- same origin /api --> API[FastAPI]
    API --> DB[(PostgreSQL)]
    W[Worker<br/>reminders] --> DB
    W -- Web Push --> PWA
    Cal[Calendar app] -- iCal feed --> API
```

One production image serves the API at `/api` and the built PWA at `/` ([ADR 0008](docs/adr/0008-imagem-unica-mesma-origem.md)). Calculations live in pure, tested functions (`app/services/`); every data query goes through a single visibility filter (`crud/escopo.py`). Details in [ARCHITECTURE.md](docs/ARCHITECTURE.md) and [DATABASE.md](docs/DATABASE.md).

### Import pipeline

```
file → parser (by bank profile) → normalization (merchant key, installments)
     → dedup (file sha256, line hash, FITID)
     → reconciliation: internal transfer → partner settlement → card invoice → planned bill → salary → installment/duplicate
     → user rules → category memory → Naive Bayes (≥ 0.80 confidence auto, else review queue)
     → every change recorded as an effect, so the batch can be undone
```

### How the assistant works

```
"qto gastamos com mercdo mes passado?"
 → normalize + synonyms: [qto, gastar, com, mercdo, mes, passado]   ("gastamos" → gastar)
 → entities: category=Mercado (Levenshtein 1), period=November 2026
 → mask entity words, classify intent: gasto_total (TF-IDF cosine + cue words)
 → decide(): confident → fixed query over the user's scope (text never becomes SQL)
 → "You spent R$ 997.00 on Mercado in November 2026 (2 entries)" + "Understood: total spent · category Mercado · November 2026"
```

Measured on hand-written questions that are not in the training phrases, through the **same decision function the endpoint uses**:

| Set | How it was used | Intent accuracy |
|---|---|---|
| Development (88) | error analysis | 92.0% |
| Held-out (31) | written before tuning round 1 | 93.5% |
| Blind (25) | written before tuning round 2 | **84.0% measured blind**; 88.0% after a retrieval fix |

Entity extraction (category/merchant and period) scored between 93% and 100% on all three sets. History and limitations are in [ADR 0007](docs/adr/0007-assistente-sem-llm.md).

## Verified numbers

All measured locally on fictitious data; method and raw output in [TESTING.md](docs/TESTING.md).

| What | Result |
|---|---|
| Backend tests (pytest, real Postgres) | 189 passing (92% line coverage) |
| Frontend tests (vitest) | 13 passing |
| Static checks | ruff and mypy clean on all 94 backend modules |
| Import throughput (5,000 lines, full pipeline) | 3.4 s (0.68 ms/line), down from 38 s after profiling |
| Categorization, known merchants | 98.1% resolved automatically, 100% precision |
| Categorization, unseen merchants | 13.4% automatic at 79.5% precision; the rest goes to review by design |
| Lighthouse mobile, login (cold) | Performance 97, Accessibility 100, LCP 2.3 s (was 64 and 6.0 s) |
| Lighthouse mobile, logged-in screens | Performance 96–100, Accessibility 100, CLS ≤ 0.058 |

## Stack

**Backend:** Python 3.12, FastAPI, SQLAlchemy 2, Alembic, PostgreSQL 16, pywebpush, pytest, ruff, mypy.
**Frontend:** React 19, Vite, React Router, Workbox (custom service worker), Recharts, vitest, oxlint.
**Ops:** Docker multi-stage image, Docker Compose, GitHub Actions, pip-audit / npm audit, structured JSON logs.

No paid services and no LLM. Every dependency in that list is used by a feature.

## Run it

```bash
git clone https://github.com/eduardoaholmer/racha.git && cd racha
cp .env.example .env    # set SECRET_KEY: python -c "import secrets; print(secrets.token_hex(32))"
docker compose up -d --build
docker compose run --rm backend alembic upgrade head
docker compose exec backend python -m scripts.seed_demo
```

Open http://localhost:5173 and sign in as `eduardo@demo.dev` or `gabriela@demo.dev` (the password is in `scripts/seed_demo.py`). Sample statements to import are in [`docs/demo/extratos/`](docs/demo/extratos/).

Production image: `docker compose -f docker-compose.prod.yml up -d --build`. See [DEPLOYMENT.md](docs/DEPLOYMENT.md). **There is no public demo yet.**

### Tests and checks

```bash
docker compose exec backend pytest
docker compose exec backend ruff check app tests scripts && docker compose exec backend mypy app
docker compose exec backend python -m scripts.avaliar_assistente      # assistant accuracy
docker compose exec backend python -m scripts.avaliar_categorizacao   # categorization accuracy
docker compose exec backend python -m scripts.benchmark_importacao    # import throughput
docker compose exec frontend npm test && docker compose exec frontend npm run build
```

## Design decisions (ADRs)

| # | Decision |
|---|---|
| [0001](docs/adr/0001-service-worker-proprio.md) | Own service worker instead of the plugin's generated one |
| [0002](docs/adr/0002-fila-offline-idempotente.md) | Offline queue made safe by a database-enforced idempotency key |
| [0003](docs/adr/0003-categorizacao-sem-llm.md) | Categorization without an LLM: memory + calibrated Naive Bayes + review queue |
| [0004](docs/adr/0004-importacao-idempotente-e-reversivel.md) | Idempotent, reversible import; the profiling that took 5,000 lines from 38 s to 3.4 s |
| [0005](docs/adr/0005-lembretes-outbox.md) | Reminders as an outbox with `SKIP LOCKED` |
| [0006](docs/adr/0006-motor-de-regras-por-registro.md) | Rule engine as a registry of operators and actions |
| [0007](docs/adr/0007-assistente-sem-llm.md) | Assistant without an LLM, evaluated on three question sets |
| [0008](docs/adr/0008-imagem-unica-mesma-origem.md) | One image, one origin; token in localStorage behind a strict CSP |

Security model and known gaps: [SECURITY.md](docs/SECURITY.md).

## Limitations

- **Assistant:** closed vocabulary (it answers about spending, bills, the household split, invoices, budgets, savings and how to use the app); no negation handling, no multi-step reasoning. Unknown phrasing falls back to suggestions instead of guessing.
- **Categorization:** strong on merchants already seen, intentionally conservative on new ones. Synthetic evaluation data is cleaner than real statements.
- **Banks:** OFX plus three CSV layouts; PDF statements are not supported.
- **Sessions:** JWT without refresh or revocation; the token lives in localStorage behind a CSP. The cookie-based alternative is documented.
- **Scale:** the rate limiter is in-memory (one process); one household has at most two members.
- Web Push was verified at the protocol level (encryption and VAPID signature), not yet end-to-end on a real device.

## Roadmap

1. Public demo (plan in DEPLOYMENT.md) with a daily reset.
2. HttpOnly cookie sessions with CSRF protection and token revocation.
3. More bank layouts, driven by real anonymized samples.
4. Assistant: negation and comparisons between named months, grown from logged fallbacks.
5. End-to-end browser tests (Playwright) for import, offline and sign-out.

## Project history

Started as a single-user finance tracker called *sistema-de-controle-financeiro* (July 2026; the repository was renamed to `racha` in December), then extended into the couples product in December 2026 with AI pair programming (Claude Code). Commit history is real and unedited; [PROGRESS.md](docs/PROGRESS.md) tracks what was built and verified.
