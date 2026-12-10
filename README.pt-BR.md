# Racha — finanças a dois

[![CI](https://github.com/eduardoaholmer/racha/actions/workflows/ci.yml/badge.svg)](.github/workflows/ci.yml)
![Python 3.12](https://img.shields.io/badge/python-3.12-3776AB)
![FastAPI](https://img.shields.io/badge/FastAPI-0.166-009688)
![PostgreSQL 16](https://img.shields.io/badge/PostgreSQL-16-4169E1)
![React 19](https://img.shields.io/badge/React-19-61DAFB)
![PWA](https://img.shields.io/badge/PWA-offline--first-5A0FC8)

🇺🇸 [Read in English](README.md)

PWA de finanças para casais:

- cada pessoa tem o próprio login;
- as contas da casa são compartilhadas e divididas;
- o extrato do banco é importado, conciliado com o que já estava previsto e categorizado sozinho;
- um assistente em português responde perguntas sobre os dados **sem usar LLM**.

Todos os dados deste README são fictícios.

<p align="center">
  <img src="docs/img/assistente.gif" alt="Assistente respondendo sobre gastos, uma pergunta de continuação e a divisão da casa, no celular" width="300">
  <img src="docs/img/mobile-visao-geral.png" alt="Visão geral no celular: saldo previsto e divisão da casa" width="300">
</p>

![Visão geral no computador](docs/img/desktop-visao-geral.png)

## Por que existe

Apps de finanças para casal tratam o dinheiro ou como um pote único ou como dois desconhecidos. Na vida real são as duas coisas: tem gasto pessoal que não é da conta de ninguém e tem conta da casa que precisa ser dividida com justiça, meio a meio ou pela renda. E o dado do banco nunca chega arrumado. O Racha foi construído em volta desses dois fatos.

## O que faz

| Área | Destaques |
|---|---|
| **Importação de extrato** | OFX (SGML e XML) e CSV (Nubank conta e cartão, Inter, genérico) · idempotente (hash do arquivo, da linha e FITID) · **conciliação** com contas fixas, faturas, salários e o Pix do parceiro · categorização por regras → memória → Naive Bayes escrito à mão, com confiança calibrada · o que for incerto vai para a fila de revisão · **desfazer** reverte exatamente os efeitos registrados |
| **Assistente (sem LLM)** | Normalização em PT-BR com léxico de sinônimos e tolerância a erro de digitação · entidades (períodos como "últimos 3 meses", categorias, estabelecimentos, pessoas, valores) · classificador de intenção TF-IDF com mascaramento de entidades · artigos de ajuda por BM25 · pergunta quando fica em dúvida · **toda resposta diz o que entendeu** · continuação ("e no mês passado?") |
| **Casa** | Convite por código · visibilidade pessoal × casa garantida no servidor · divisão meio a meio ou pela renda · sugestão de acerto · contas, cartões e faturas, meta da reserva |
| **Automações** | Motor de regras (condições e ações num registro) aplicado na importação · sugestão de regras a partir das correções · orçamentos com um alerta por limite por mês · fechamento do mês idempotente · assinatura detectada → conta fixa |
| **Avisos e agenda** | Web Push (VAPID) por aparelho · worker com outbox idempotente e retentativa · feed iCal privado e revogável com os vencimentos |
| **PWA** | Instalável, identidade própria, tema escuro padrão · funciona offline: leitura do cache e lançamentos na fila do IndexedDB com chave de idempotência · Web Share Target (compartilhar o extrato do app do banco direto para a importação) · sair apaga os dados do aparelho |
| **Privacidade** | Exportação dos dados (JSON) e exclusão da conta · logs com lista de campos permitidos (sem descrição, valor ou e-mail) · sem IA nem fontes de terceiros |

## Arquitetura

```mermaid
flowchart LR
    PWA[PWA React<br/>service worker + fila IndexedDB] -- mesma origem /api --> API[FastAPI]
    API --> DB[(PostgreSQL)]
    W[Worker<br/>lembretes] --> DB
    W -- Web Push --> PWA
    Cal[App de agenda] -- feed iCal --> API
```

Uma imagem de produção serve a API em `/api` e o PWA compilado em `/` ([ADR 0008](docs/adr/0008-imagem-unica-mesma-origem.md)). Os cálculos ficam em funções puras e testadas (`app/services/`), e toda consulta de dados passa por um único filtro de visibilidade (`crud/escopo.py`). Detalhes em [ARCHITECTURE.md](docs/ARCHITECTURE.md) e [DATABASE.md](docs/DATABASE.md).

### Pipeline de importação

```
arquivo → parser (perfil do banco) → normalização (estabelecimento, parcelas)
        → dedup (sha256 do arquivo, hash da linha, FITID)
        → conciliação: transferência interna → acerto do casal → fatura → conta fixa → salário → parcela/duplicado
        → regras do usuário → memória de categoria → Naive Bayes (≥ 0,80 lança; abaixo, revisão)
        → cada mudança vira um efeito registrado, e o lote pode ser desfeito
```

### Como o assistente funciona

```
"qto gastamos com mercdo mes passado?"
 → normaliza + sinônimos: [qto, gastar, com, mercdo, mes, passado]   ("gastamos" → gastar)
 → entidades: categoria=Mercado (Levenshtein 1), período=novembro de 2026
 → mascara as palavras das entidades e classifica: gasto_total (cosseno TF-IDF + pistas)
 → decidir(): confiante → consulta fixa no escopo do usuário (o texto nunca vira SQL)
 → "Vocês gastaram R$ 997,00 com Mercado em novembro de 2026 (2 lançamentos)" + "Entendi: quanto foi gasto · categoria Mercado · novembro de 2026"
```

A medição usa perguntas escritas à mão, diferentes das frases de treino, e passa pela **mesma função de decisão do endpoint**:

| Base | Uso | Intenção correta |
|---|---|---|
| Desenvolvimento (88) | análise de erros | 92,0% |
| Reservada (31) | escrita antes da 1ª rodada de ajustes | 93,5% |
| Cega (25) | escrita antes da 2ª rodada | **84,0% medida cega**; 88,0% depois de uma correção na busca de artigos |

Na extração de entidades (categoria/estabelecimento e período), as três bases ficaram entre 93% e 100%. Histórico e limitações no [ADR 0007](docs/adr/0007-assistente-sem-llm.md).

## Números verificados

Tudo medido localmente com dados fictícios. Método e saída bruta em [TESTING.md](docs/TESTING.md).

| O quê | Resultado |
|---|---|
| Testes de backend (pytest, Postgres real) | 189 passando (92% de cobertura de linhas) |
| Testes de frontend (vitest) | 13 passando |
| Checagem estática | ruff e mypy sem erros nos 94 módulos do backend |
| Importação de 5.000 linhas (pipeline completo) | 3,4 s (0,68 ms/linha); eram 38 s antes do profiling |
| Categorização, estabelecimentos conhecidos | 98,1% resolvidos sozinhos, 100% de precisão |
| Categorização, estabelecimentos novos | 13,4% automáticos com 79,5% de precisão; o resto vai para revisão, de propósito |
| Lighthouse mobile, login (a frio) | Performance 97, Acessibilidade 100, LCP 2,3 s (antes: 64 e 6,0 s) |
| Lighthouse mobile, telas logadas | Performance 96–100, Acessibilidade 100, CLS ≤ 0,058 |

## Stack

**Backend:** Python 3.12, FastAPI, SQLAlchemy 2, Alembic, PostgreSQL 16, pywebpush, pytest, ruff, mypy.
**Frontend:** React 19, Vite, React Router, Workbox (service worker próprio), Recharts, vitest, oxlint.
**Operação:** imagem Docker multi-stage, Docker Compose, GitHub Actions, pip-audit e npm audit, logs JSON estruturados.

Sem serviços pagos e sem LLM. Cada dependência da lista é usada por alguma funcionalidade.

## Como rodar

```bash
git clone https://github.com/eduardoaholmer/racha.git && cd racha
cp .env.example .env    # defina SECRET_KEY: python -c "import secrets; print(secrets.token_hex(32))"
docker compose up -d --build
docker compose run --rm backend alembic upgrade head
docker compose exec backend python -m scripts.seed_demo
```

Abra http://localhost:5173 e entre como `eduardo@demo.dev` ou `gabriela@demo.dev` (a senha está em `scripts/seed_demo.py`). Extratos de exemplo para importar estão em [`docs/demo/extratos/`](docs/demo/extratos/).

Para a imagem de produção, use `docker compose -f docker-compose.prod.yml up -d --build` e veja [DEPLOYMENT.md](docs/DEPLOYMENT.md). **Ainda não há demo pública.**

### Testes e checagens

```bash
docker compose exec backend pytest
docker compose exec backend ruff check app tests scripts && docker compose exec backend mypy app
docker compose exec backend python -m scripts.avaliar_assistente      # acurácia do assistente
docker compose exec backend python -m scripts.avaliar_categorizacao   # acurácia da categorização
docker compose exec backend python -m scripts.benchmark_importacao    # desempenho da importação
docker compose exec frontend npm test && docker compose exec frontend npm run build
```

## Decisões de projeto (ADRs)

| # | Decisão |
|---|---|
| [0001](docs/adr/0001-service-worker-proprio.md) | Service worker próprio em vez do gerado pelo plugin |
| [0002](docs/adr/0002-fila-offline-idempotente.md) | Fila offline segura por chave de idempotência garantida no banco |
| [0003](docs/adr/0003-categorizacao-sem-llm.md) | Categorização sem LLM: memória + Naive Bayes calibrado + revisão |
| [0004](docs/adr/0004-importacao-idempotente-e-reversivel.md) | Importação idempotente e reversível; o profiling que levou 5.000 linhas de 38 s para 3,4 s |
| [0005](docs/adr/0005-lembretes-outbox.md) | Lembretes como outbox com `SKIP LOCKED` |
| [0006](docs/adr/0006-motor-de-regras-por-registro.md) | Motor de regras como registro de operadores e ações |
| [0007](docs/adr/0007-assistente-sem-llm.md) | Assistente sem LLM, avaliado em três bases de perguntas |
| [0008](docs/adr/0008-imagem-unica-mesma-origem.md) | Uma imagem, uma origem; token no localStorage atrás de uma CSP estrita |

Modelo de segurança e lacunas conhecidas: [SECURITY.md](docs/SECURITY.md).

## Limitações

- **Assistente:** vocabulário fechado (gastos, contas, divisão, fatura, orçamentos, reserva e uso do app). Não trata negação nem faz raciocínio em várias etapas. Frase desconhecida cai em sugestões, sem chute.
- **Categorização:** forte em estabelecimentos já vistos e conservadora, de propósito, nos novos. A base sintética de avaliação é mais limpa que extratos reais.
- **Bancos:** OFX e três layouts de CSV. Extrato em PDF não é suportado.
- **Sessão:** JWT sem refresh nem revogação; o token fica no localStorage atrás de uma CSP. A alternativa com cookie está documentada.
- **Escala:** o limite de taxa fica em memória (um processo) e a casa tem no máximo duas pessoas.
- **Verificação incompleta:** o Web Push foi verificado no protocolo (criptografia e assinatura VAPID), não de ponta a ponta num aparelho real.

## Próximos passos

1. Demo pública (plano no DEPLOYMENT.md) com reset diário.
2. Sessão em cookie HttpOnly com proteção CSRF e revogação de token.
3. Mais layouts de banco, a partir de amostras reais anonimizadas.
4. Assistente: negação e comparação entre meses nomeados, a partir dos fallbacks registrados.
5. Testes de ponta a ponta no navegador (Playwright) para importação, offline e saída.

## Histórico

Começou como um controle financeiro individual chamado *sistema-de-controle-financeiro* (julho de 2026; o repositório foi renomeado para `racha` em dezembro) e virou o produto para casais em dezembro de 2026, com programação em par com IA (Claude Code). O histórico de commits é real e não foi editado; [PROGRESS.md](docs/PROGRESS.md) registra o que foi construído e verificado.
