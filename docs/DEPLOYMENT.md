# Deploy

**Estado:** o app **não está publicado**. Tudo abaixo foi testado localmente com a imagem de produção (`docker compose -f docker-compose.prod.yml`). Publicar exige criar contas em serviços externos, o que fica a critério do dono do projeto.

## A imagem

```bash
docker build -t racha .
```

- **Multi-stage:** Node 22 compila o PWA; Python 3.12 slim roda `app.producao:app` como o usuário `racha` (UID 10001, sem root).
- **API em `/api`** e PWA em `/` com fallback para `index.html`. Por ser mesma origem, não há CORS.
- **Cache:** `sw.js`, `index.html` e o manifest saem com `no-cache`; `assets/*` (nomes com hash) com `max-age=1 ano, immutable`.
- **Compressão:** gzip acima de 1 KB.
- **Inicialização:** `scripts/iniciar.sh` roda `alembic upgrade head` e depois o uvicorn com `--proxy-headers`. Se a migração falha, o container não sobe.
- **Healthcheck:** `GET /api/pronto`, que verifica o banco e a versão da migração.

## Variáveis de ambiente

| Variável | Obrigatória | Para quê |
|---|---|---|
| `DATABASE_URL` | sim | `postgresql://usuario:senha@host:5432/banco` |
| `SECRET_KEY` | sim | Assina os JWT. Em produção, ≥ 32 caracteres aleatórios ou o app não sobe. Gere com `python -c "import secrets; print(secrets.token_hex(32))"` |
| `AMBIENTE` | já é `producao` na imagem | Liga as validações de produção e desliga `/docs` |
| `URL_PUBLICA` | sim | URL pública, usada nos links das notificações e do calendário |
| `CORS_ORIGINS` | não | Só se o front ficar em outra origem |
| `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`, `VAPID_SUBJECT` | não | Web Push. Sem elas, os avisos ficam desligados e o resto funciona. Gere com `python -m scripts.gerar_vapid` |
| `DEMO` | não | `true` protege as contas `@demo.dev` de exclusão e deixa `/api/docs` público |
| `WORKER_EMBUTIDO` | não | `true` roda o ciclo de lembretes dentro do app, para plataformas com um único serviço |
| `FORWARDED_ALLOW_IPS` | não | IPs do proxy confiável (padrão `127.0.0.1`), para o limite de taxa ver o IP real do cliente |
| `PORT` | não | Porta do uvicorn (padrão 8000; várias plataformas definem sozinhas) |

Segredos ficam no ambiente da plataforma ou num `.env` fora do git. O `.env.example` lista os nomes, sem valores reais.

## Opção 1: VPS com Docker Compose

```bash
cp .env.example .env      # preencha os valores
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml exec app python -m scripts.seed_demo   # opcional
```

Coloque um proxy com HTTPS na frente (Caddy faz o certificado sozinho: `seu.dominio { reverse_proxy localhost:8000 }`) e defina `FORWARDED_ALLOW_IPS` com o IP do proxy. Backup: `pg_dump` agendado do volume `postgres_prod`.

## Opção 2: demo pública gratuita (plano sugerido, não executado)

Para uma demo de portfólio, a combinação de menor custo é **um serviço web gratuito que rode Docker** (ex.: Render ou Koyeb) com **Postgres gratuito gerenciado** (ex.: Neon):

1. Criar o banco e copiar a `DATABASE_URL`.
2. Criar o serviço apontando para o repositório, usando o `Dockerfile` da raiz.
3. Definir `SECRET_KEY`, `DATABASE_URL`, `URL_PUBLICA`, `DEMO=true` e `WORKER_EMBUTIDO=true`.
4. Depois do primeiro deploy: `python -m scripts.seed_demo` no shell da plataforma.
5. Reset diário da demo: um job agendado (cron da plataforma ou GitHub Actions `schedule`) rodando `python -m scripts.seed_demo --resetar`.

Pontos de atenção:

- **Serviço adormecido:** planos gratuitos costumam suspender o serviço sem tráfego. O primeiro acesso demora, e lembretes agendados não disparam enquanto ele dorme. Para a demo isso é aceitável; para uso real, não.
- **Banco gratuito com prazo ou pausa por inatividade:** confira a política atual do provedor. O seed recria tudo em segundos.
- **Abuso na demo:** cadastro e login já têm limite de taxa, e as contas demo não podem ser apagadas. O reset diário desfaz alterações.

## Ensaiar localmente

```bash
PORTA=8020 URL_PUBLICA=http://localhost:8020 docker compose -p racha-prod -f docker-compose.prod.yml up -d --build
curl localhost:8020/api/pronto
```

Foi assim que as medições de Lighthouse (`docs/metricas/`) e a verificação da CSP foram feitas.

## Atualizar e reverter

- **Atualizar:** construir a nova imagem e subir. As migrações rodam na inicialização.
- **Reverter código:** subir a imagem anterior. Se a versão nova trouxe migração, rodar `alembic downgrade -1` antes, com a imagem nova. Todas as migrações têm `downgrade`, e a mais recente foi testada nos dois sentidos.
- **PWA:** quem estiver com o app aberto vê "Nova versão do Racha disponível" e atualiza com um toque. O service worker não troca sozinho no meio do uso.
