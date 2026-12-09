# Sistema de Controle Financeiro

Aplicação full stack para acompanhar receitas, despesas e saldo mensal. Cada pessoa cadastra suas categorias e movimentações. O dashboard reúne os lançamentos do período, calcula o saldo e mostra quanto foi gasto por categoria.

## Demonstração local

Na raiz do repositório, com Docker Compose e Python 3 disponíveis, execute os dois comandos abaixo. O primeiro prepara o `.env` uma única vez, com dois segredos aleatórios independentes. Se o seu `.env` já estiver configurado, comece pelo segundo comando. No Windows, o executável do Python também pode se chamar `py`, e no Linux ou macOS, `python3`.

```sh
python -c "
from pathlib import Path
from secrets import token_hex
import os
os.umask(0o077)
linhas = Path('.env.example').read_text(encoding='utf-8').splitlines()
with open('.env', 'x', encoding='utf-8') as arquivo:
    for linha in linhas:
        if linha in ('POSTGRES_PASSWORD=', 'SECRET_KEY='):
            linha += token_hex(32)
        print(linha, file=arquivo)
"
docker compose up --build
```

Abra a [aplicação local](http://localhost:5173) e entre com **`demo@example.com`** e **`ControleDemo2026!`**. Em um banco novo, a conta começa com um salário e três despesas fictícias no mês da primeira inicialização. O saldo esperado nesse mês é **R$ 2.549,50**. O volume do PostgreSQL preserva as edições entre reinícios. Para usar um volume existente, mantenha suas credenciais de banco.

## Funcionalidades

- Cadastro e login com e-mail e senha. O token JWT fica na memória da aba e expira em 30 minutos por padrão. Recarregar a página exige novo login.
- Criação, consulta, edição e exclusão de categorias e transações por usuário. O tipo da categoria define se o lançamento é receita ou despesa. A API protege categorias que já têm movimentações vinculadas.
- Filtro por mês, totais de receitas e despesas, saldo, gráficos e últimas movimentações. O banco armazena os valores em `NUMERIC(12,2)`, e a API usa `Decimal` nos cálculos.

## Arquitetura

```mermaid
flowchart LR
    UI["React no navegador"] -->|HTTP e Bearer JWT| API["Rotas FastAPI"]
    API --> S["Serviços"]
    S --> R["Repositórios SQLAlchemy"]
    R --> DB[("PostgreSQL")]
    INIT["Alembic e seed local"] --> DB
```

O front usa React, Vite, React Router e Recharts. Na API, Pydantic valida os dados, os serviços controlam as transações de banco e os repositórios fazem as consultas. O usuário autenticado define o escopo das operações. O Compose aguarda o PostgreSQL, executa as migrations e prepara a demonstração antes de liberar a API e o front. [Decisões técnicas](docs/decisoes.md) · [Modelagem do banco](docs/database/modelagem.md)

## API

O Swagger permite testar os endpoints em [localhost:8000/docs](http://localhost:8000/docs). Em **Authorize**, use o e-mail no campo `username` e a senha em `password`. As rotas de categorias, transações e dashboard exigem o token no cabeçalho `Authorization: Bearer <token>`.

| Recurso | Endpoints principais |
| --- | --- |
| Conta | `POST /auth/register`, `POST /auth/login`, `GET /auth/me` |
| Categorias | `GET` e `POST /categorias/` · `GET`, `PUT` e `DELETE /categorias/{categoria_id}` |
| Transações | `GET` e `POST /transacoes/` · `GET`, `PUT` e `DELETE /transacoes/{transacao_id}` |
| Dashboard | `GET /dashboard/resumo`, `GET /dashboard/gastos-por-categoria`, `GET /dashboard/ultimas-movimentacoes` |
| Prontidão | `GET /health/ready` verifica se a API consegue consultar a tabela de usuários. |

Para consultar um período, envie ano e mês juntos, por exemplo `GET /dashboard/resumo?ano=2026&mes=2`.

## Qualidade

Em cada pull request, o GitHub Actions executa Ruff e pytest com PostgreSQL isolado, verifica o lint e o build do React e sobe o Compose a partir de um banco vazio. O teste do Compose repete o seed e confere o login e as quatro movimentações da demonstração. [Workflow](.github/workflows/ci.yml) · [Como rodar os testes](CLAUDE.md#verificações-locais)

## Screenshots e GIFs

| Material previsto | O que mostrará |
| --- | --- |
| Captura do dashboard | Saldo mensal e despesas por categoria com dados fictícios. |
| GIF de um lançamento | Cadastro de uma despesa e atualização do saldo após salvar. |

## Como usei IA no desenvolvimento

Usei assistência de IA para revisar o repositório, implementar parte da refatoração e escrever testes e documentação. As mudanças da etapa de qualidade estão disponíveis para revisão no PR, junto com os resultados do lint, dos testes e da inicialização com Docker. [PR da etapa de qualidade](https://github.com/eduardoaholmer/sistema-de-controle-financeiro/pull/2)

## Evolução planejada

A proposta para o Nexo cobre a migração do front, a revisão de categorias sugeridas por IA e a hospedagem da demonstração. [Roadmap](docs/roadmap.md)
