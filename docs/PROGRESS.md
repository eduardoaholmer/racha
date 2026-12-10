# Progresso

**Próximo passo (retomada):** Frente 6 — Engenharia e portfólio. Frentes 1 a 5 concluídas e commitadas em `feat/financas-a-dois`.

Atualize a cada commit relevante. `[x]` = implementado **e** verificado (teste ou navegador).

## Frente 1 — Identidade + PWA
- [x] Marca (nome, logo SVG, ícones PWA) e paleta dark-first
- [x] Tokens + fontes + componentes adaptados
- [x] Shell mobile: barra de abas, FAB, lançamento rápido
- [x] Manifest + service worker (precache do app, cache da API para leitura offline)
- [x] Fila offline de lançamentos com chave de idempotência (backend `client_id`)
- [x] Web Share Target (abre a importação)
- [x] Limpeza de cache ao sair (privacidade)
- [x] Verificação no Chrome: 390px sem rolagem horizontal; backend parado → Visão geral abre do cache; lançamento offline enviado 1 vez; POST simulado em /compartilhar guarda o arquivo e redireciona; sair limpa caches
- [ ] Lighthouse (feito na Frente 6, sobre o build de produção)

## Frente 2 — Importação
- [x] Parsers OFX e CSV (registro extensível por banco)
- [x] Pipeline com normalização, validação, dedup (hash/FITID) e rastreio por lote
- [x] Conciliação: contas fixas, fatura, Pix entre o casal (acerto), parcelas
- [x] Categorização: regras + classificador aprendido + confiança
- [x] Fila de revisão e aprendizado com correções
- [x] Detecção de assinaturas
- [x] Métricas reais (tempo, acerto) e arquivos de exemplo — ver `docs/TESTING.md`
- [x] Tela de importação + revisão + desfazer, verificada no Chrome (inclusive via share target)
- [x] Regras do usuário plugadas na cascata (Frente 3)

## Frente 4 — Notificações e agenda
- [x] Web Push (VAPID) e inscrições por dispositivo
- [x] Agendador de lembretes idempotente com retentativa
- [x] Preferências de notificação
- [x] Feed iCal com token privado revogável (28 eventos verificados no Chrome; parser de terceiros nos testes)
- [x] Protocolo de push verificado sem navegador (decifra aes128gcm e valida JWT VAPID)
- [ ] Push real recebido no Chrome: depende de o usuário clicar em "Permitir" (permissão do navegador)

## Frente 3 — Automações
- [x] Motor de regras (condições/ações) e histórico de execuções
- [x] Sugestão de regras a partir das correções
- [x] Orçamentos por categoria com alertas
- [x] Fechamento mensal (idempotente; move sobra para a reserva)
- [x] Assinatura detectada → conta fixa
- [x] Tela de automações verificada no Chrome (parcelas excluídas de sugestões/assinaturas após bug visto na tela)

## Frente 5 — Assistente
- [x] Normalização, intenções, entidades, períodos
- [x] Consultas estruturadas + base de ajuda
- [x] Confiança, ambiguidade, fallback
- [x] Conjunto de avaliação com precisão medida (3 bases: dev/reservada/cega; ver TESTING.md)
- [x] Chat no app com "Entendi:", continuação e sugestões, verificado no Chrome

## Frente 6 — Engenharia e portfólio
- [ ] CI (GitHub Actions): lint, tipos, testes, build, auditoria de dependências
- [ ] Imagem de produção única (API serve o front), health, logs estruturados, erros centralizados
- [ ] Revisão de segurança (sessão, rate limit, cabeçalhos, exportação/exclusão de dados)
- [ ] Seed de demonstração com vários meses
- [ ] README EN + PT com screenshots/GIFs reais
- [ ] docs/career (deep dive, entrevista, estudo, currículo)
- [ ] Auditoria final com notas justificadas
