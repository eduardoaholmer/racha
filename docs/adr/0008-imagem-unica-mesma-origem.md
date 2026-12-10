# ADR 0008 — Produção em uma imagem e uma origem; token no localStorage com CSP

- **Status:** aceito (2026-12-10)

## Contexto

O PWA precisa de três coisas que interagem:

- o service worker faz cache das leituras da API e precisa reconhecer essas chamadas;
- a fila offline reenvia lançamentos sem a página aberta;
- a hospedagem precisa caber num plano gratuito, de preferência com um só serviço.

## Decisão

1. **Uma imagem, uma origem.** O FastAPI de produção (`app/producao.py`) monta a API em `/api` e serve o PWA compilado em `/`, com fallback para `index.html`. Desenvolvimento continua com Vite e API separados.
2. **JWT no `localStorage`**, anexado em `Authorization: Bearer`. A fila offline e o service worker usam o mesmo mecanismo.
3. **Compensação para XSS:** CSP estrita (`script-src 'self'`, sem inline nem `eval`, `connect-src 'self'`, `frame-ancestors 'none'`), código sem `innerHTML`, expiração do token em 30 minutos e limpeza dos dados locais ao sair.

## Alternativas consideradas

- **Front em CDN e API em outro domínio:** dois deploys, CORS e configuração de cache do SW por origem. Ganha CDN, mas para um app de dois usuários por casa isso não paga a complexidade.
- **Nginx na frente do uvicorn no mesmo container:** um processo a mais para supervisionar. O `StaticFiles` do Starlette com cabeçalhos de cache resolve nesta escala, e a gzip foi adicionada depois que o Lighthouse mostrou o bundle trafegando sem compressão.
- **Cookie `HttpOnly` + `SameSite=Strict`:** é a opção mais segura contra roubo de token por XSS. Exigiria proteção CSRF nas rotas de escrita e cuidado com `credentials` no service worker e na fila. Fica registrado como o próximo passo de segurança (`SECURITY.md`, "Limites conhecidos").

## Consequências

- Um serviço web basta. Com `WORKER_EMBUTIDO=true`, até os lembretes rodam no mesmo processo.
- Mesma origem: sem CORS em produção, e a CSP pode usar `'self'` em quase tudo.
- O risco residual é um XSS que contorne a CSP ler o token. A expiração curta limita a janela.
- O SW identifica chamadas da API pelo cabeçalho `Authorization`, não pela URL. Funciona igual em desenvolvimento (porta diferente) e em produção (`/api`).
