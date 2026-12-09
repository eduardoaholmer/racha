# Guia de engenharia

## Estrutura e responsabilidades

| Caminho | Responsabilidade |
| --- | --- |
| `backend/app/api/` | Rotas, autenticação da requisição, parâmetros HTTP e respostas de erro. |
| `backend/app/schemas/` | Contratos Pydantic de entrada e saída. |
| `backend/app/services/` | Regras de negócio, confirmação das gravações e tratamento de conflitos conhecidos. |
| `backend/app/repositories/` | Consultas e operações de persistência. |
| `backend/app/models/` e `backend/app/db/` | Mapeamento SQLAlchemy, restrições e sessões de banco. |
| `backend/alembic/versions/` | Histórico executável de alterações no schema. |
| `frontend/src/api/`, `frontend/src/context/` e `frontend/src/pages/` | Cliente HTTP, sessão React e telas. |
| `frontend/src/components/` e `frontend/src/lib/` | Componentes reutilizáveis, formatação pt-BR, tema e ícones de categoria. |
| `backend/tests/` e `.github/workflows/ci.yml` | Testes de integração e verificações do PR. |

## Padrões do projeto

- Obtenha a identidade pela dependência de autenticação e filtre consultas pelo dono. Antes de vincular uma transação a uma categoria, confirme que a categoria pertence ao mesmo usuário.
- Use `Decimal` e `NUMERIC(12,2)` para dinheiro. Derive o tipo da transação da categoria. Preserve a validação de valor positivo e a proteção do histórico ao excluir categorias.
- Coloque o limite da transação no serviço. Em conflitos de integridade previstos, faça rollback e devolva o erro de domínio correspondente. Mantenha os códigos HTTP e campos consumidos pelo cliente.
- Concentre chamadas do navegador em `frontend/src/api/`. Trate carregamento, erros e expiração. Mantenha a chave de assinatura e a conexão do banco no servidor.
- No front, use as variáveis de `index.css` em vez de cores fixas e confira as telas nos temas claro e escuro e em largura de celular. Formate dinheiro e datas com `frontend/src/lib/format.js`.
- Para evoluir o banco, crie uma revisão Alembic e confira o resultado em PostgreSQL. Registre decisões duráveis com contexto, decisão e consequências. Consulte as [ADRs](docs/decisoes.md) e a [modelagem](docs/database/modelagem.md).
- Trabalhe em uma branch por etapa e abra um PR ao final. Faça commits pequenos em português, por exemplo `fix(auth): validar expiração do token`. Na raiz, `npm ci` instala Husky e commitlint.

## Verificações locais

**Back-end.** Use Python 3.12 em um ambiente virtual. Os testes precisam de um PostgreSQL exclusivo com nome terminado em `_test`. O comando abaixo cria um banco descartável com a porta publicada apenas em loopback.

```sh
docker run --name financeiro-pg-test --rm -d -p 127.0.0.1:55432:5432 -e POSTGRES_USER=financeiro -e POSTGRES_PASSWORD=teste_local -e POSTGRES_DB=financeiro_test postgres:16-alpine
```

Aguarde `docker exec financeiro-pg-test pg_isready -h 127.0.0.1 -U financeiro -d financeiro_test` informar que o banco aceita conexões. Configure a URL no terminal em que vai executar o pytest.

```sh
# Bash
export TEST_DATABASE_URL='postgresql://financeiro:teste_local@127.0.0.1:55432/financeiro_test'
```

```powershell
# PowerShell
$env:TEST_DATABASE_URL = 'postgresql://financeiro:teste_local@127.0.0.1:55432/financeiro_test'
```

Execute os comandos a partir da raiz.

```sh
cd backend
python -m pip install -r requirements-dev.txt
python -m ruff check app alembic tests
python -m pytest -q
```

A fixture aplica as migrations e desfaz as gravações de cada teste ao final. Para encerrar o banco descartável, execute `docker stop financeiro-pg-test`.

**Front-end.** Em outro terminal, a partir da raiz, com Node.js 22.12 ou superior da linha 22, execute os comandos abaixo.

```sh
cd frontend
npm ci
npm run lint
npm test
npm run build
```

**Aplicação completa.** Siga a [demonstração local](README.md#demonstração-local). Confira o login da conta fictícia, o saldo do mês inicial e a resposta de `/health/ready`. O workflow do PR também verifica a reaplicação do seed com o mesmo volume.
