# Sistema de Controle Financeiro

Aplicação full stack de finanças a dois: cada pessoa tem seu login, as contas da casa são divididas e cada um vê o próprio saldo previsto do mês.

## Stack

- **Frontend:** React (Vite) + React Router + Recharts
- **Backend:** Python + FastAPI + SQLAlchemy + Alembic
- **Banco de dados:** PostgreSQL
- **Infra:** Docker + Docker Compose

## Funcionalidades

- Autenticação (cadastro, login, JWT, proteção de rotas)
- **Nossa casa**: convite por código para a segunda pessoa; contas da casa visíveis para os dois, gastos pessoais só para quem lançou
- **Visão geral** por mês: saldo previsto, contas a pagar por dia de vencimento, divisão da casa com acerto via Pix, cartões com próximas faturas, moradia como % do salário e contas em destaque
- **Contas fixas** (aluguel, salário, assinaturas) que geram o lançamento de cada mês
- **Cartões**: fatura calculada pelas compras e pelo dia de fechamento, parcelamento, limite livre
- **Reserva**: quanto foi guardado (categorias com papel "Reserva"), meta e evolução
- Transações com gráficos, categorias com papel (moradia, reserva) e ícone
- Tema claro e escuro

## Como rodar

1. Copie o arquivo de variáveis de ambiente e gere uma `SECRET_KEY`:

   ```bash
   cp .env.example .env
   python -c "import secrets; print(secrets.token_hex(32))"
   # cole o resultado em SECRET_KEY no .env
   ```

2. Suba os containers:

   ```bash
   docker compose up --build
   ```

3. Acesse:
   - Frontend: http://localhost:5173
   - API (Swagger): http://localhost:8000/docs

4. Aplique as migrations do banco (primeira vez e a cada atualização):

   ```bash
   docker compose run --rm backend alembic upgrade head
   ```

5. Testes:

   ```bash
   docker compose exec backend pytest
   docker compose exec frontend npm test
   ```

Se o frontend rodar em outra porta, inclua a origem em `CORS_ORIGINS` no `.env`.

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

✅ Finanças a dois funcionando de ponta a ponta: backend com 43 testes automatizados e frontend verificado no navegador.
