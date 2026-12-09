# Sistema de Controle Financeiro

[![CI](https://github.com/eduardoaholmer/sistema-de-controle-financeiro/actions/workflows/ci.yml/badge.svg)](https://github.com/eduardoaholmer/sistema-de-controle-financeiro/actions/workflows/ci.yml)
![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React 19](https://img.shields.io/badge/React-19-149ECA?logo=react&logoColor=white)
![PostgreSQL 16](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Docker Compose](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)

Aplicação full stack para acompanhar receitas, despesas e saldo mensal. Cada pessoa cadastra suas categorias e movimentações. O painel mostra o saldo do mês, a variação em relação ao mês anterior, a evolução dos últimos seis meses e para onde foi o dinheiro.

![Painel com saldo do mês, evolução de receitas e despesas e ranking de gastos por categoria](docs/screenshots/painel-claro.webp)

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

Abra a [aplicação local](http://localhost:5173) e clique em **Explorar com dados de demonstração**, ou entre com **`demo@example.com`** e **`ControleDemo2026!`**. Em um banco novo, a conta fictícia de Ana Ribeiro começa com nove categorias e seis meses de histórico, terminando no mês da primeira inicialização. O saldo esperado nesse mês é **R$ 3.181,25**. O volume do PostgreSQL preserva as edições entre reinícios. Para usar um volume existente, mantenha suas credenciais de banco.

## Funcionalidades

- **Painel mensal.** Saldo em destaque com a parcela da renda guardada, receitas e despesas com variação contra o mês anterior, colunas dos últimos seis meses (com tabela equivalente), ranking de gastos por categoria e últimas movimentações.
- **Transações.** Lista agrupada por dia, busca por descrição ou categoria, filtros por tipo e categoria e totais do recorte. Criação e edição em modal, valores digitados no formato brasileiro (`1.234,56`) e confirmação antes de excluir.
- **Categorias.** Receitas e despesas separadas, com ícone sugerido pelo nome. Contas novas podem começar com uma lista pronta. O tipo da categoria define se o lançamento é receita ou despesa, e a API protege categorias que já têm movimentações.
- **Conta.** Cadastro que já entra na conta criada, login por e-mail sem diferenciar maiúsculas e acesso de um clique à demonstração. O token JWT fica na memória da aba e expira em 30 minutos por padrão. Recarregar a página exige novo login.
- **Interface.** Tema claro e escuro (segue o sistema até a pessoa escolher), navegação lateral no computador e abas inferiores no celular, moeda e datas em pt-BR e telas carregadas sob demanda.
- **Dinheiro com precisão.** O banco armazena os valores em `NUMERIC(12,2)`, e a API usa `Decimal` nos cálculos.

## Arquitetura

```mermaid
flowchart LR
    UI["React no navegador"] -->|HTTP e Bearer JWT| API["Rotas FastAPI"]
    API --> S["Serviços"]
    S --> R["Repositórios SQLAlchemy"]
    R --> DB[("PostgreSQL")]
    INIT["Alembic e seed local"] --> DB
```

O front usa React 19, Vite, React Router, Recharts e ícones Lucide, com as fontes Fraunces e Manrope servidas pelo próprio app. Na API, Pydantic valida os dados, os serviços controlam as transações de banco e os repositórios fazem as consultas. O usuário autenticado define o escopo das operações. O Compose aguarda o PostgreSQL, executa as migrations e prepara a demonstração antes de liberar a API e o front. [Decisões técnicas](docs/decisoes.md) · [Modelagem do banco](docs/database/modelagem.md)

## API

O Swagger permite testar os endpoints em [localhost:8000/docs](http://localhost:8000/docs). Em **Authorize**, use o e-mail no campo `username` e a senha em `password`. As rotas de categorias, transações e dashboard exigem o token no cabeçalho `Authorization: Bearer <token>`.

| Recurso | Endpoints principais |
| --- | --- |
| Conta | `POST /auth/register`, `POST /auth/login`, `GET /auth/me` |
| Categorias | `GET` e `POST /categorias/` · `GET`, `PUT` e `DELETE /categorias/{categoria_id}` |
| Transações | `GET` e `POST /transacoes/` · `GET`, `PUT` e `DELETE /transacoes/{transacao_id}` |
| Dashboard | `GET /dashboard/resumo`, `GET /dashboard/gastos-por-categoria`, `GET /dashboard/ultimas-movimentacoes`, `GET /dashboard/evolucao` |
| Prontidão | `GET /health/ready` verifica se a API consegue consultar a tabela de usuários. |

Para consultar um período, envie ano e mês juntos, por exemplo `GET /dashboard/resumo?ano=2026&mes=2`. A evolução devolve os últimos `meses` meses (6 por padrão, até 24) terminando no período informado, com os meses sem lançamentos zerados.

## Qualidade

Em cada pull request e a cada push na `main`, o GitHub Actions executa Ruff e pytest com PostgreSQL isolado, roda o lint, os testes do Vitest e o build do React e sobe o Compose a partir de um banco vazio. O teste do Compose repete o seed e confere o login e os 84 lançamentos da demonstração. [Workflow](.github/workflows/ci.yml) · [Como rodar os testes](CLAUDE.md#verificações-locais)

## Telas

Todas as capturas usam a conta fictícia da demonstração.

| Tema escuro | Transações |
| --- | --- |
| ![Painel no tema escuro com o detalhe de um mês no gráfico](docs/screenshots/painel-escuro.webp) | ![Lista de transações agrupadas por dia, com busca e filtros](docs/screenshots/transacoes.webp) |

| Login | Celular |
| --- | --- |
| ![Tela de login com acesso de um clique à demonstração](docs/screenshots/login.webp) | <img src="docs/screenshots/celular-painel.webp" alt="Painel no celular" width="48%"> <img src="docs/screenshots/celular-nova-transacao.webp" alt="Formulário de nova transação no celular" width="48%"> |

## Como usei IA no desenvolvimento

Usei assistência de IA para revisar o repositório, implementar parte da refatoração e escrever testes e documentação. As mudanças da etapa de qualidade estão disponíveis para revisão no PR, junto com os resultados do lint, dos testes e da inicialização com Docker. [PR da etapa de qualidade](https://github.com/eduardoaholmer/sistema-de-controle-financeiro/pull/2)

## Evolução planejada

A proposta para o Nexo cobre a migração do front, a revisão de categorias sugeridas por IA e a hospedagem da demonstração. [Roadmap](docs/roadmap.md)
