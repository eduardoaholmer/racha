# Plano mestre

Objetivo: transformar o controle financeiro de casal em um produto de portfólio com profundidade técnica defensável em entrevista. Ordem aprovada: **1 → 2 → 4 → 3 → 5 → 6**. Estado de cada item em [`PROGRESS.md`](PROGRESS.md).

## Base já existente (milestone "finanças a dois")

Lar com dois logins e convite, visibilidade pessoal/casa, contas fixas com geração sob demanda, cartões com fatura calculada, saldo previsto, divisão com acerto, moradia, reserva, destaques. 43 testes de backend. Detalhes em `docs/superpowers/specs/2026-12-09-financas-a-dois-design.md`.

## Frentes

| # | Frente | Entrega principal | Spec |
|---|---|---|---|
| 1 | Identidade + PWA | Marca **Racha**, design system dark-first, shell mobile (abas + FAB), PWA instalável, offline com fila de lançamentos idempotente, Web Share Target | `specs/01-identidade-pwa.md` |
| 2 | Importação inteligente | Pipeline OFX/CSV → normalização → dedup → conciliação → categorização aprendida → fila de revisão, com rastreabilidade | `specs/02-importacao.md` |
| 4 | Notificações e agenda | Web Push (VAPID) com inscrições por dispositivo, lembretes agendados idempotentes com retentativa, feed iCal privado | `specs/04-notificacoes-agenda.md` |
| 3 | Automações | Motor de regras (condições/ações) usado pela importação, sugestão de regras, orçamentos com alerta, fechamento mensal | `specs/03-automacoes.md` |
| 5 | Assistente sem LLM | Normalização PT-BR, intenção, entidades (período, categoria, valor, pessoa), consultas reais, base de ajuda, confiança e fallback | `specs/05-assistente.md` |
| 6 | Engenharia e portfólio | CI, lint/tipos, build de produção em imagem única, logs estruturados, health, segurança, demo fictícia, README EN/PT, material de carreira, auditoria | `specs/06-engenharia.md` |

## Princípios

- Cálculo e regras como funções puras testáveis; I/O nas bordas.
- Idempotência em tudo que pode repetir: geração de contas fixas, importação, fila offline, lembretes, automações.
- Sem serviço pago e sem LLM.
- Cada frente termina com testes passando, verificação no navegador, docs atualizadas e commits.
