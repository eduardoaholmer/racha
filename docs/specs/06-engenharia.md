# Frente 6 — Engenharia e portfólio

## Objetivo
Deixar o projeto com o que um time espera de um serviço em produção, sem adicionar tecnologia só para o currículo.

## Entregas
| Item | Como | Onde |
|---|---|---|
| CI | GitHub Actions: ruff, mypy, migrações do zero, `alembic check`, pytest com Postgres, seed, avaliação do assistente, pip-audit; oxlint, vitest, build, npm audit; build da imagem | `.github/workflows/ci.yml` |
| Build de produção | Imagem multi-stage, sem root, API em `/api` + PWA em `/`, gzip, cache por tipo de arquivo, migração no boot | `Dockerfile`, `app/producao.py`, `scripts/iniciar.sh` |
| Operação | `/saude`, `/pronto`, `X-Request-ID`, logs JSON com lista de campos permitidos, 500 sem vazamento, worker embutido opcional | `core/middleware.py`, `core/logs.py`, `worker.py` |
| Segurança | Limite de taxa, cabeçalhos, CSP, segredo forte obrigatório, exportação e exclusão de conta, dependências sem CVE conhecida | `SECURITY.md` |
| Demo | Casal fictício, 4 meses relativos a hoje, criado pela API, com extrato importado | `scripts/seed_demo.py` |
| Medição | Lighthouse antes/depois sobre a imagem de produção | `TESTING.md`, `docs/metricas/` |
| Documentação | ARCHITECTURE, DATABASE, SECURITY, DEPLOYMENT, ADRs, README EN/PT, material de carreira | `docs/` |

## Fora do escopo (decisão)
- Kubernetes, Terraform, mensageria, Redis: não há problema nesta escala que eles resolvam. Os pontos em que entrariam estão anotados (`SECURITY.md`, ADR 0005).
- Deploy público: plano pronto em `DEPLOYMENT.md`; depende de criar contas externas, o que exige autorização.
