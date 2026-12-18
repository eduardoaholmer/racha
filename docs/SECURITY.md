# Segurança e privacidade

O app guarda a vida financeira de um casal. As ameaças que guiaram as decisões:

1. Uma pessoa ver dados de outra casa, ou o gasto pessoal do parceiro.
2. Roubo de sessão (XSS, token vazado).
3. Força bruta e abuso de rotas caras.
4. Arquivo de extrato malicioso ou enorme.
5. Dado financeiro vazando por log, cache do aparelho ou terceiros.

Cada controle abaixo indica onde está e como é verificado. A seção "Limites conhecidos" lista o que **não** está resolvido.

## Isolamento e controle de acesso

| Controle | Onde | Verificação |
|---|---|---|
| Toda rota autenticada resolve um `Escopo` (usuário, casa, membros) no servidor; o cliente nunca informa de quem são os dados | `api/deps.py`, `crud/escopo.py` | `test_visibilidade.py`, `test_lar.py` |
| Uma única função define "visível": item pessoal meu OU item da minha casa | `filtro_visivel` | Usada por painéis, importação, regras, assistente e exportação |
| Busca por ID sempre combina ID + escopo; ID de outra casa responde **404**, não 403 (não confirma que existe) | `get_*` em `crud/` | Testes de isolamento por recurso |
| "Quem pagou" só pode ser alguém da casa | `Escopo.pode_pagar` | Testes de transação e regras |
| Itens de importação só do dono do lote | `routes/importacao.py::_item_ou_404` | `test_importacao_api.py::test_isolamento_e_validacao_de_arquivo` |
| Assistente: o texto vira **parâmetros** de consultas fixas sobre o escopo; nunca SQL, nunca filtro livre | `assistente/consultas.py` | `test_assistente.py::test_continuacao_e_privacidade` (a parceira não enxerga categoria pessoal pelo chat) |

## Autenticação e sessão

- Senhas com **bcrypt** (custo padrão 12), de 8 a 72 caracteres (o limite do bcrypt é validado, não truncado em silêncio).
- **JWT HS256** com expiração de 30 min. O token só vale com assinatura, `exp` e `sub` presentes, e com `sub` sendo um id inteiro plausível; o resto vira 401, nunca 500 (`test_token.py`). No login, senha acima de 72 bytes, o limite do bcrypt, é sempre recusada. `SECRET_KEY` vem do ambiente; em produção o app **não sobe** com chave curta (< 32) ou de exemplo (`test_operacao.py::test_producao_recusa_segredo_fraco`).
- Login com erro genérico ("E-mail ou senha incorretos"), sem dizer qual dos dois.
- **Token no `localStorage`**: escolha consciente. O service worker e a fila offline precisam anexar o token sem a página aberta. A defesa compensatória é a CSP (abaixo). O trade-off está no ADR 0008.
- Excluir a conta exige a senha de novo (um token roubado não basta), e o token antigo deixa de valer porque o usuário não existe mais.
- Convite: 8 caracteres de um alfabeto de 32 símbolos (2^40 combinações), gerado com `secrets`, válido por 7 dias, uso único, com limite de taxa.
- Link do calendário: `secrets.token_urlsafe(32)`. O banco guarda só o **SHA-256**, e o link pode ser trocado ou revogado.

## Entrada e arquivos

- Toda entrada passa por Pydantic com limites: tamanhos de texto, `valor > 0` com 2 casas, parcelas de 1 a 48, condições e ações de regra validadas pelo mesmo registro do motor, pergunta do assistente com no máximo 300 caracteres.
- SQL sempre parametrizado pelo SQLAlchemy. O único SQL textual (`seed_demo --resetar`, `/pronto`) usa parâmetros ligados.
- **Extratos:**
  - extensão `.ofx`, `.csv` ou `.txt`;
  - leitura limitada a **2 MB** (o servidor lê no máximo `limite + 1` byte e para), com resposta 413;
  - no máximo **5.000 lançamentos** por arquivo;
  - datas inválidas viram linha inválida, não erro 500.
- O OFX é lido por **expressão regular linear**, não por parser XML: não há superfície de XXE nem de "billion laughs".
- XSS: o React escapa toda saída e o código não usa `dangerouslySetInnerHTML`, `innerHTML` nem `eval` (verificado por busca no código).

## Cabeçalhos e transporte

- Em todas as respostas (`core/middleware.py`): `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy` (câmera, microfone, localização e pagamento desligados) e `Cross-Origin-Opener-Policy: same-origin`.
- **Content-Security-Policy** no app de produção (`app/producao.py`):
  - `script-src 'self'`, sem inline nem `eval`;
  - `connect-src 'self'`, `frame-ancestors 'none'`, `object-src 'none'`, `base-uri 'self'`;
  - `style-src-attr 'unsafe-inline'`, exigido pelos `style={{}}` do React (estilo não executa código).

  Verificado no Chrome: nenhuma violação nas telas principais.
- Em desenvolvimento, o Compose publica as portas só no loopback (`127.0.0.1`): nada fica exposto na rede local.
- Mesma origem em produção: sem CORS aberto. Em desenvolvimento, CORS só para as origens de `CORS_ORIGINS`.
- HTTPS e HSTS ficam a cargo do proxy na frente do container (Caddy, Traefik ou da plataforma). Ver `DEPLOYMENT.md`.
- Documentação interativa da API desligada em produção, exceto com `DEMO=true`.

## Limite de taxa

Janela deslizante em memória, por IP e rota (`core/middleware.py`). Responde 429 com `Retry-After`.

| Rota | Limite |
|---|---|
| `POST /auth/login` | 10/min |
| `POST /auth/register` | 5/min |
| `POST /lar/convites` | 10/min |
| `POST /importacoes` | 20/min |
| `POST /assistente` | 60/min |
| `GET /calendario/*` | 60/min |

Por estar em memória, vale por processo. Com mais de uma réplica, o estado precisa ir para um armazenamento compartilhado (ver limites).

## Logs e erros

- Logs JSON com **lista de campos permitidos**: descrição, valor, e-mail e conteúdo de extrato não entram, mesmo passados em `extra` (`test_log_so_tem_campos_permitidos`).
- O acesso é logado com o **molde** da rota (`/transacoes/{transacao_id}`), sem IDs nem query string. O logger do `httpx`, que registra URLs completas, fica em `WARNING`.
- Erro inesperado: o cliente recebe só `{"detail": "Erro interno…", "codigo": "<request id>"}`; a pilha fica no log (`test_erro_inesperado_nao_vaza_detalhes`).

## Privacidade (LGPD: acesso, portabilidade, eliminação)

- `GET /conta/exportar`: JSON com tudo o que a pessoa vê, sem hash de senha, sem hash de token e sem chaves de push.
- `DELETE /conta` (exige a senha):
  - apaga os dados pessoais;
  - transfere à outra pessoa os itens **da casa** que a conta criou, porque são histórico do casal;
  - apaga a casa se ninguém mais mora nela;
  - na demo pública, as contas `@demo.dev` não podem ser apagadas.
- **No aparelho:** sair apaga os caches de dados da API do service worker, o perfil em cache e a fila offline (`lib/pwa.js::limparDadosLocais`). Lançamentos ainda não enviados são perdidos ao sair; o app avisa quando há pendentes.
- **Sem terceiros:** categorização e assistente rodam no servidor, sem API de IA. As fontes são servidas pelo próprio app (sem Google Fonts).
- **Minimização:** o cadastro pede só nome, e-mail e senha. O app não guarda o arquivo do extrato, só as linhas extraídas, e o `arquivo_hash` serve para deduplicar.

## Dependências

`pip-audit` e `npm audit --omit=dev --audit-level=high` rodam no CI. A primeira execução, em 2026-12-10, encontrou CVEs em `starlette` 0.38 (via FastAPI 0.115), `python-multipart` 0.0.9, `pyjwt` 2.9 e `pytest` 8.3. Todas foram atualizadas, e `pip-audit` passou a não reportar vulnerabilidades conhecidas.

## Limites conhecidos (não resolvidos)

| Limite | Risco | Caminho |
|---|---|---|
| Sem refresh token nem revogação de JWT | Token roubado vale até 30 min; trocar a senha não derruba sessões | Lista de revogação por `jti` ou sessão no servidor com cookie `HttpOnly` |
| Token em `localStorage` | Um XSS que passe pela CSP leria o token | Cookie `HttpOnly` + `SameSite=Strict` e token CSRF, com o SW usando `credentials: 'include'` |
| Limite de taxa em memória | Várias réplicas multiplicam o limite | Redis (`INCR` + `EXPIRE`) atrás da mesma interface `permitir` |
| Sem bloqueio progressivo por conta | Força bruta distribuída em muitos IPs | Atraso exponencial por e-mail |
| Sem verificação de e-mail nem recuperação de senha | Conta com e-mail de outra pessoa | Fluxo com token de uso único por e-mail |
| Dados offline no IndexedDB e Cache Storage sem criptografia | Quem tem o aparelho desbloqueado vê o cache | O sistema operacional protege em repouso; o app limpa tudo ao sair |
| Sem trilha de auditoria de acessos | Investigação de incidente limitada | Tabela de eventos de segurança (login, exportação, exclusão) |

## Como reportar

Projeto pessoal de portfólio: abra uma issue privada (security advisory) no GitHub do repositório.
