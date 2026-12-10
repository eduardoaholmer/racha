# Arquitetura

Racha é um monólito modular: uma API FastAPI, um worker para lembretes e um PWA React, sobre um PostgreSQL. Em produção, API e PWA saem do **mesmo container e da mesma origem**.

## Visão geral

```mermaid
flowchart LR
    subgraph Aparelho
        UI[React 19 PWA]
        SW[Service worker<br/>precache + cache da API]
        IDB[(IndexedDB<br/>fila offline)]
        UI <--> SW
        UI <--> IDB
    end
    subgraph Container["Container app (produção)"]
        SPA[Arquivos do PWA<br/>/]
        API[FastAPI<br/>/api]
    end
    W[Worker<br/>python -m app.worker]
    DB[(PostgreSQL 16)]
    PUSH[[Serviço de push<br/>do navegador]]
    CAL[[App de agenda]]

    SW -- HTTPS mesma origem --> SPA
    SW -- /api --> API
    API --> DB
    W --> DB
    W -- Web Push VAPID --> PUSH --> SW
    CAL -- GET /api/calendario/token.ics --> API
```

Em desenvolvimento são quatro containers: `db`, `backend` (uvicorn `--reload`, API na raiz), `worker` e `frontend` (Vite com hot reload).

## Camadas do backend

| Pasta | Papel | Regra |
|---|---|---|
| `app/api/routes/` | HTTP: valida entrada (Pydantic), resolve escopo, chama serviços, serializa | Sem regra de negócio |
| `app/api/deps.py` | Sessão de banco, usuário autenticado, `Escopo` | Toda rota autenticada recebe `Escopo` |
| `app/crud/` | Consultas com visibilidade (`escopo.py`) e montagem de dados para os painéis | Nunca filtrar visibilidade "na mão" |
| `app/services/` | Cálculos puros: dinheiro, datas, divisão, faturas, previsão, recorrências | Sem I/O; testados isoladamente |
| `app/importacao/` | Pipeline de extratos (ver abaixo) | Funções puras + um orquestrador |
| `app/automacoes/` | Motor de regras por registro, orçamentos, fechamento | Operadores e ações num dicionário |
| `app/notificacoes/` | Planejador, despachante (outbox), iCal | Worker idempotente |
| `app/assistente/` | Assistente PT-BR sem LLM | Texto nunca vira SQL |
| `app/core/` | Config, segurança, logs JSON, middleware, tipos | Transversal |

**Escopo e visibilidade.** `Escopo(usuario_id, lar_id, membros)` é resolvido uma vez por requisição. `filtro_visivel(model, escopo)` devolve "meu item pessoal OU item da minha casa". Todas as consultas de dados financeiros passam por ele, inclusive as do assistente e da exportação. O teste `test_visibilidade.py` cobre os vazamentos óbvios (IDs de outra casa, item pessoal do parceiro).

## Fluxos principais

### Importação de extrato

```mermaid
flowchart TD
    A[Arquivo OFX/CSV<br/>≤ 2 MB] --> B[Parser por perfil<br/>OFX SGML/XML, Nubank, Inter, genérico]
    B --> C[Normalização<br/>descrição, estabelecimento, parcela]
    C --> D{Dedup<br/>sha256 do arquivo<br/>hash por linha + FITID}
    D -- já importado --> X[duplicado]
    D --> E[Conciliação<br/>transferência interna → acerto do casal →<br/>fatura → conta fixa → renda → parcela/duplicado]
    E -- casou --> F[conciliado: marca pago, registra efeito]
    E -- não casou --> G[Regras do usuário]
    G -- regra --> H[lançado]
    G --> I[Categorizador<br/>memória → Naive Bayes calibrado]
    I -- confiança ≥ 0,80 --> H
    I -- abaixo --> J[fila de revisão]
    J -- pessoa confirma --> H
```

Tudo que a importação muda fica registrado em `importacao_itens.efeito`, e **desfazer** reverte exatamente esses efeitos. Decisões: ADR 0003 e 0004.

### Lançamento offline

O app grava o lançamento no IndexedDB com um `client_id` (UUID). Quando a rede volta, a fila reenvia. Como `transacoes.client_id` é `UNIQUE`, reenviar duas vezes não duplica: a segunda chamada devolve o registro existente. ADR 0002.

### Lembretes

O worker roda a cada minuto. Primeiro **planeja**: insere lembretes com chave única (`conta:42:2026-12-05`), com `ON CONFLICT DO NOTHING`. Depois **despacha**: pega pendentes vencidos com `FOR UPDATE SKIP LOCKED`, envia o Web Push e faz retentativa com espera crescente. Inscrições expiradas (410) são removidas. ADR 0005.

### Assistente

`pergunta → normalização → entidades (período, categoria/estabelecimento, pessoa, valores) → intenção (TF-IDF + pistas, com mascaramento) → decidir() → consulta fixa sobre o escopo | artigo da ajuda (BM25) | pedido de esclarecimento | fallback`. O contexto da conversa volta para o cliente na resposta e é reenviado na pergunta seguinte; o servidor não guarda conversa. ADR 0007.

## Frontend

- **Roteamento:** login e visão geral no bundle inicial; as demais telas com `React.lazy` (precacheadas pelo service worker para uso offline).
- **Estado:** contextos pequenos (`Auth`, `Mes`, `Tema`, `Toast`, `Fila`) e o hook `useDados` por card; cada card carrega e falha sozinho.
- **Service worker próprio** (`src/sw.js`, Workbox em modo injectManifest): precache do app, NetworkFirst para leituras da API, share target `/compartilhar`, push e clique em notificação. ADR 0001.
- **Dinheiro:** a API devolve strings decimais; o front só formata, nunca soma.

## Produção

Uma imagem multi-stage (`Dockerfile`): Node compila o PWA; Python serve `app.producao:app`, que monta a API em `/api` e o PWA em `/` com fallback para `index.html`. Na inicialização roda `alembic upgrade head`. Healthcheck em `/api/pronto`. Detalhes e opções de hospedagem em `DEPLOYMENT.md`; decisão no ADR 0008.

## Observabilidade

- Logs JSON, uma linha por evento, com **lista de campos permitidos** (`core/logs.py`): descrição, valor e e-mail nunca entram, mesmo se alguém passar em `extra`.
- Cada requisição ganha um `X-Request-ID`; erro 500 devolve só esse código e o log guarda a pilha.
- O log de acesso usa o molde da rota (`/transacoes/{transacao_id}`), sem IDs nem query string.
- `/saude` (o processo responde) e `/pronto` (banco acessível e versão da migração).
- Eventos de domínio com duração: importação (`linhas`, `status`, `duracao_ms`), ciclo do worker (`planejados`, `despachados`).

Não há métricas agregadas (Prometheus) nem tracing distribuído; ver "Limitações" no README.
