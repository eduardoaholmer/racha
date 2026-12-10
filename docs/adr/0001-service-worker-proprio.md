# ADR 0001 — Service worker próprio (injectManifest) em vez do gerado

- **Status:** aceito (2026-12-10)
- **Contexto:** o PWA precisa de três coisas que um SW gerado automaticamente (modo `generateSW`) não faz bem juntas: (1) cache de leitura da API *autenticada* em outra origem no desenvolvimento e em `/api` em produção; (2) receber arquivos via **Web Share Target** (POST multipart para `/compartilhar`); (3) apagar dados financeiros do aparelho no logout. Mais tarde, (4) receber **Web Push**.
- **Decisão:** `vite-plugin-pwa` em modo `injectManifest` com `src/sw.js` escrito à mão sobre os módulos do Workbox (`precacheAndRoute`, `NavigationRoute`, `NetworkFirst`, `ExpirationPlugin`). O plugin só injeta a lista de pré-cache.
- **Estratégias:**
  - App shell: pré-cache, com fallback de navegação para `index.html`.
  - API GET: `NetworkFirst` com tempo limite de 4 s, 200 entradas e 7 dias. Dado financeiro precisa ser o mais novo possível; o cache serve só quando não há rede. `StaleWhileRevalidate` mostraria números velhos mesmo online.
  - A regra de API identifica a chamada pelo cabeçalho `Authorization`, não por URL de ambiente. O SW de desenvolvimento não recebe as variáveis `VITE_*`, e foi assim que o bug apareceu no teste offline.
  - Mutações: nunca cacheadas. A fila offline fica na página (ADR 0002).
- **Consequências:** mais código para manter (cerca de 80 linhas) em troca de controle total. O Cache Storage não é criptografado; a mitigação é expirar em 7 dias e limpar no logout (ver `SECURITY.md`).
