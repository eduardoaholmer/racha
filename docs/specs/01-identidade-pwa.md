# Frente 1 — Identidade visual e PWA

## Marca

- **Nome: Racha**, de "rachar a conta". Diz o que o app faz em uma palavra brasileira.
- **Símbolo:** um círculo partido por uma linha em zigue-zague (a "rachadura"), com uma metade em lima e a outra em coral, uma cor para cada pessoa. Funciona em 16 px e como ícone maskable.
- **Tom:** direto e coloquial ("Falta pagar", "Gabriela te devolve R$ 533,68"). Nada de "Olá! 👋".

## Paleta (escuro é o padrão)

| Token | Escuro | Claro | Uso |
|---|---|---|---|
| `--bg` | `#0D0F12` | `#F4F3EE` | fundo |
| `--surface` | `#15181D` | `#FFFFFF` | cards |
| `--accent` | `#C5F05A` (lima) | `#C5F05A` | ação principal, "você", sobra |
| `--accent-ink` | `#C5F05A` | `#4D7C0F` | texto/ícone de destaque (contraste AA) |
| `--parceiro` | `#FF8C69` (coral) | `#F0714E` | a outra pessoa |
| `--info` | `#7DB4FF` | `#2F6FD6` | parte da casa |
| `--lilas` | `#B79CFF` | `#7457D9` | contas pessoais |
| `--aviso` / `--perigo` | `#FFC24B` / `#FF5D6E` | `#B7791F` / `#D92D45` | alertas |

O lima não aparece em fundo claro como cor de texto; para isso existe `--accent-ink`. As cores de membro saem do banco, e a cor do texto sobre elas é calculada pela luminância (`textoSobre()`).

## Tipografia

- **Bricolage Grotesque** (variável) para títulos e valores grandes: tem personalidade e evita o visual "Inter em tudo".
- **Manrope** (variável) para a interface.
- **JetBrains Mono** para valores em listas e tabelas: números tabulares com cara de livro-caixa.

Todas via `@fontsource`, sem depender de rede.

## Shell mobile-first

- **Até 860 px:** cabeçalho compacto (marca, mês, sino) e **barra de abas inferior**: Início, Transações, **+**, Contas, Mais. O "+" abre o **lançamento rápido**, uma folha inferior com teclado numérico grande, chips das categorias mais usadas, opção "é da casa" e botão salvar. "Mais" abre uma folha com as demais páginas, o tema, "instalar app" e sair.
- **Desktop:** mantém a sidebar.
- **Microinterações:** toasts de confirmação, vibração curta ao salvar (`navigator.vibrate`, quando existe), arrastar uma conta para a direita para marcar como paga, e transições curtas que respeitam `prefers-reduced-motion`.
- **Acessibilidade:** alvos de toque ≥ 44 px, foco visível, `aria-live` nos toasts, contraste AA nos dois temas.

## PWA

- **Service worker próprio** (`vite-plugin-pwa` em modo `injectManifest` + Workbox):
  - pré-cache do app shell e `NavigationRoute` para `index.html`;
  - GET da API com **NetworkFirst** (tempo limite de 4 s, expira em 7 dias, até 200 entradas), para abrir offline com os últimos dados;
  - mutações nunca são cacheadas.
- **Fila offline de lançamentos:** sem rede, o lançamento rápido vai para o IndexedDB com um `client_id` (UUID gerado no aparelho). A fila é enviada quando a conexão volta (evento `online`, ao abrir o app e ao voltar para a aba). O backend aceita `client_id` e é **idempotente**: repetir o envio devolve o mesmo lançamento em vez de duplicar.
  - Por que não Background Sync: o service worker não tem acesso ao token, que fica na página, e o suporte é só Chromium. A sincronização pela página funciona em todos os navegadores. Ver o ADR 0002.
- **Web Share Target:** o manifest declara `share_target` com POST multipart para `/compartilhar`. O SW guarda o arquivo recebido num cache dedicado e redireciona para `/importar?compartilhado=1`, onde a importação o consome e apaga.
- **Privacidade offline:** ao sair, o app limpa o cache da API, a fila e o arquivo compartilhado. O cache fica limitado a 7 dias. O Cache Storage não é criptografado; isso fica documentado em `SECURITY.md`.
- **Instalação:** captura `beforeinstallprompt` e oferece "Instalar app" no menu.

## Critérios de aceitação

1. O app abre no tema escuro por padrão, e os dois temas passam no contraste AA nos textos principais.
2. Em 390 px não há rolagem horizontal, as abas inferiores navegam e o "+" lança uma despesa em até 3 toques depois de digitar o valor.
3. O manifest é válido, o SW registra e o app é instalável no Chrome.
4. Com a rede desligada, a Visão geral abre com os últimos dados; um lançamento feito offline aparece como pendente e é enviado uma única vez quando a rede volta (teste de backend de idempotência + verificação no navegador).
5. O compartilhamento de um arquivo `.ofx` abre a tela de importação com o arquivo carregado (Chrome Android; em desktop, verificado pelo fluxo do SW com um POST simulado).
6. Sair limpa o cache da API.
