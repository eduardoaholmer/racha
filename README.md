# Sistema de Controle Financeiro

Aplicação full stack para controle de receitas e despesas pessoais, com autenticação, dashboard e gráficos.

## Stack

- **Frontend:** React (Vite) + React Router + Recharts
- **Backend:** Python + FastAPI + SQLAlchemy + Alembic
- **Banco de dados:** PostgreSQL
- **Infra:** Docker + Docker Compose

## Funcionalidades

- Autenticação (cadastro, login, JWT, proteção de rotas)
- CRUD de Categorias, Receitas e Despesas (unificadas em "Transações")
- Dashboard com totais, saldo e últimas movimentações
- Filtro por mês
- Gráficos (Receitas x Despesas, Gastos por categoria)

## Como rodar

1. Copie `.env.example` para `.env`. Gere dois valores com `python -c "import secrets; print(secrets.token_hex(32))"` e preencha `POSTGRES_PASSWORD` e `SECRET_KEY`.
2. Execute `docker compose up --build`. O Compose aplica as migrations e prepara a conta de demonstração.
3. Acesse o front em <http://localhost:5173> ou o Swagger em <http://localhost:8000/docs>. Use `demo@example.com` e a senha `ControleDemo2026!` na demonstração local.

Defina `DEMO_ENABLED=false` para iniciar sem criar a conta de demonstração.
Se já existe um volume PostgreSQL local, mantenha no `.env` as credenciais usadas para criá-lo.

## Estrutura do projeto

```
.
├── backend/    # API em FastAPI (app/, alembic/)
├── frontend/   # Aplicação em React (src/)
├── docs/       # Documentação de progresso e modelagem do banco
└── README.md
```

Documentação detalhada de cada milestone em [`docs/PROGRESSO.md`](docs/PROGRESSO.md) e a modelagem do banco em [`docs/database/`](docs/database/).

## Status

✅ Funcional de ponta a ponta — auth, CRUDs, dashboard e gráficos implementados e validados.
