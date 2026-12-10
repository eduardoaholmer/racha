# Racha: mergulho técnico

Material para explicar o projeto em profundidade numa entrevista. Cada afirmação aponta para o arquivo onde ela pode ser conferida.

> **Sobre a autoria.** O histórico do git mostra duas fases: o controle financeiro individual (julho de 2026) e a evolução para o Racha (dezembro de 2026, 40+ commits num dia), feita em programação em par com IA (Claude Code), com você definindo o produto, as prioridades e as restrições. Numa entrevista, descreva com precisão o que **você** fez em cada fase, e só apresente como seu o que conseguir explicar e modificar sem ajuda. O `STUDY_GUIDE.md` existe para isso. Recrutadores técnicos leem o histórico de commits: ser claro sobre o uso de IA protege sua credibilidade.

## 1. O problema

Casais misturam dois tipos de dinheiro: o pessoal e o da casa. As contas da casa precisam ser divididas com justiça (meio a meio ou pela renda), e quem paga o aluguel num mês não é quem paga o mercado. Além disso, ninguém quer digitar lançamento: o dado está no extrato do banco, só que bagunçado ("COMPRA CARTAO 12/11 SUPERMERC BOM PRECO LJ 0042 POA").

**Restrições escolhidas:** nada pago, nada de LLM, funcionar no celular e sem internet, dado financeiro não sai do servidor.

## 2. Arquitetura em uma frase

Monólito modular em FastAPI sobre PostgreSQL, um worker de lembretes e um PWA React com service worker próprio, entregues numa imagem única em que a API fica em `/api` e o app em `/` (`docs/ARCHITECTURE.md`, ADR 0008).

**Por que monólito:** um desenvolvedor, um domínio, dezenas de usuários. Microsserviços trariam rede, deploy e consistência distribuída sem resolver nenhum problema real. Os módulos têm fronteira clara (`importacao/`, `automacoes/`, `assistente/`, `notificacoes/`), então separar depois seria possível.

## 3. Os seis problemas difíceis

### 3.1 Visibilidade: "meu", "dela" e "nosso"

- **Problema:** cada consulta precisa devolver só o que a pessoa pode ver. Um filtro esquecido vira vazamento.
- **Solução:**
  - `Escopo(usuario_id, lar_id, membros)` é resolvido no servidor a cada requisição (`api/deps.py`);
  - uma única função decide o que é visível: `filtro_visivel(model, escopo)` = "pessoal meu OU da minha casa" (`crud/escopo.py`);
  - ID de outra casa responde 404, para não revelar que o recurso existe.
- **Prova:** `tests/test_visibilidade.py`, `test_lar.py`. O assistente e a exportação usam o mesmo filtro (`test_assistente.py::test_continuacao_e_privacidade`, `test_operacao.py::test_exportar_...`).
- **Trade-off:** Row-Level Security no Postgres daria defesa em profundidade, mas exigiria definir o usuário na sessão do banco a cada requisição. Fica como evolução.

### 3.2 Dinheiro e divisão justa

- **Dinheiro:** `Decimal` e `NUMERIC(12,2)`, arredondamento `ROUND_HALF_UP` centralizado (`services/dinheiro.py`). A API devolve strings, e o front nunca soma.
- **Divisão** (`services/divisao.py`):
  - a parte do primeiro membro é `centavos(total × fração)`, e **o segundo fica com o resto**, para as partes sempre fecharem no total (sem centavo perdido);
  - com divisão proporcional, a fração é a renda da pessoa sobre a renda do casal no mês;
  - o pendente é `pago − parte justa − acertos já feitos`.
- **Competência:** uma compra no cartão em 29/11 com fechamento dia 28 pertence a dezembro. Toda transação guarda `competencia`, e os painéis filtram por ela.
- **Prova:** `test_calculos.py`, `test_datas_dinheiro.py`, `test_referencia_canvas.py` (monta pela API o mês do design de referência e confere cada número da tela).

### 3.3 Importação: do extrato bagunçado ao lançamento certo

Pipeline em `importacao/pipeline.py`, com funções puras ao redor:

1. **Parser por perfil** (`parsers.py`). O OFX é lido por regex linear, não por parser XML, o que elimina XXE. Os CSV de Nubank e Inter são detectados pelo cabeçalho.
2. **Normalização** (`normalizacao.py`): tira prefixos ("compra no débito"), datas, números de loja e acentos; chega a uma **chave de estabelecimento** e detecta parcelas ("3/6").
3. **Deduplicação em três níveis:** SHA-256 do arquivo (mesmo arquivo), hash da linha com contador de ocorrências (duas corridas de Uber iguais no mesmo dia são duas compras) e FITID do OFX.
4. **Conciliação** (`conciliacao.py`), em ordem de especificidade:
   - transferência interna;
   - Pix do parceiro (vira acerto);
   - pagamento de fatura (tolerância de R$ 1);
   - conta fixa (janela de ±5 dias; tolerância de 10% se o valor for estimado, como a conta de luz);
   - salário;
   - parcela já lançada ou duplicado (±2 dias).
5. **Categorização** (`classificador.py`), em cascata:
   - regra do usuário (confiança 1,0);
   - memória: o mesmo estabelecimento categorizado igual em ≥ 2 vezes e ≥ 80% dos casos;
   - Naive Bayes multinomial escrito à mão (tokens, bigramas, prefixos de 4 letras e o estabelecimento), com suavização de Laplace;
   - lança sozinho só com confiança ≥ 0,80 e histórico mínimo; o resto vai para a **fila de revisão**.
6. **Efeitos registrados:** cada item guarda o que fez (`transacao_criada`, `marcou_pago`, `fatura_paga`, `acerto`). **Desfazer** reverte exatamente isso.

**Números** (base fictícia, `TESTING.md`):

| Cenário | Resultado |
|---|---|
| Estabelecimentos conhecidos | 98,1% automático, 100% de precisão |
| Estabelecimentos novos | 13,4% automático, 79,5% de precisão |
| Desempenho, 5.000 linhas | 3,4 s |

A precisão automática com estabelecimento novo era 57%. A calibração (o estabelecimento nunca visto tem o teto abaixo de 0,80) levou a 79,5%. **Decisão de produto:** errar sozinho custa mais caro que pedir confirmação.

**A otimização** (ADR 0004): 5.000 linhas levavam 38 s, e o tempo por linha crescia. O cProfile mostrou três causas:

- a conciliação comparava cada linha com todos os lançamentos (O(n·m));
- havia um `flush` por linha;
- o autoflush disparava em cada consulta.

As correções:

- índice das candidatas por valor;
- um único `flush` no fim do lote;
- `no_autoflush` durante o processamento.

Resultado: 3,4 s, com custo por linha constante.

### 3.4 Offline sem duplicar dinheiro

- **Problema:** o lançamento feito sem rede precisa ser enviado depois, e reenviar pode criar duplicatas (rede instável, dois eventos `online`, duas abas).
- **Solução:** o app gera um `client_id` (UUID) e guarda na fila do IndexedDB (`lib/fila.js`). O servidor tem `UNIQUE(client_id)`: o reenvio devolve o registro existente (ADR 0002).
- **Por que no banco:** checar no código ("já existe?") perde para duas requisições simultâneas. A restrição `UNIQUE` não perde.
- **Prova:** `test_idempotencia.py` e a verificação no Chrome registrada em `TESTING.md` (dois eventos `online` geram um registro).
- Sair com lançamentos pendentes pede confirmação, porque sair apaga a fila. Esse bug foi encontrado na revisão de segurança.

### 3.5 Lembretes confiáveis sem fila de mensagens

- **Padrão outbox** no Postgres (ADR 0005):
  - o worker **planeja** a cada minuto, inserindo lembretes com chave única e `ON CONFLICT DO NOTHING` (idempotente);
  - **despacha** os pendentes com `FOR UPDATE SKIP LOCKED` (dois workers não pegam o mesmo);
  - faz retentativa com espera de 1, 5 e 30 min, até 4 tentativas;
  - remove a inscrição se o serviço de push responder 404 ou 410.
- **Web Push:** implementado com VAPID (RFC 8292) e criptografia `aes128gcm` (RFC 8291) via pywebpush. O teste decifra a mensagem e valida o JWT, verificando o protocolo sem navegador.
- **iCal:** feed gerado à mão (RFC 5545: escape e dobra de linha em 75 octetos sem cortar UTF-8). O token fica no banco só como SHA-256.
- **Por que não Celery/Redis:** nesta escala, o Postgres já dá atomicidade e travas. Trocar mudaria quem chama, não a lógica.

### 3.6 Assistente em português sem LLM

Pipeline em `assistente/` (ADR 0007):

1. **Normalização** (`texto.py`): minúsculas, sem acento, números por extenso e um léxico explícito de sinônimos ("gastamos", "gastei" → `gastar`).
2. **Entidades** (`entidades.py`):
   - períodos relativos e absolutos ("mês passado", "de março a maio", "últimos 3 meses", "05/11"), em que "fevereiro" sem ano significa o mais recente que já começou;
   - categoria ou estabelecimento, com Levenshtein ≤ 1 para "mercdo";
   - pessoa, valores e top-N.
3. **Intenção** (`intencoes.py`):
   - TF-IDF com cosseno ao centróide dos exemplos de cada intenção, mais "pistas" de alta precisão (regex);
   - as palavras que viraram entidade são **mascaradas**, para "streaming" (categoria) não votar em "assinaturas" (intenção). Foi a maior melhora isolada.
4. **`decidir()`**, uma função pura usada pelo endpoint **e** pela avaliação:
   - confiante → consulta;
   - duas intenções próximas (< 0,04) → pergunta qual;
   - artigo da ajuda com BM25 ≥ 3,0;
   - só a entidade → gasto total;
   - senão, fallback com sugestões.
5. **Consulta fixa** sobre o escopo: o texto vira parâmetro, nunca SQL. A resposta traz "Entendi: …" para a pessoa conferir a interpretação.
6. **Continuação** ("e no mês passado?"): o contexto volta para o cliente e é reenviado. O servidor não guarda estado.

**Avaliação honesta:**

| Base | Como foi usada | Intenção |
|---|---|---|
| Desenvolvimento (88) | análise de erros | 92,0% |
| Reservada (31) | escrita antes da 1ª rodada | 93,5% |
| Cega (25) | escrita e commitada **antes** da 2ª rodada | **84,0%** medida cega |

A base cega chegou a 88,0% depois de uma correção motivada por um teste unitário, e isso está declarado.

## 4. Engenharia de produção

| Item | Detalhe |
|---|---|
| CI | ruff, mypy, migrações do zero + `alembic check`, pytest com Postgres, seed, avaliação, pip-audit; oxlint, vitest, build, npm audit; build da imagem |
| O que o CI pegou antes de rodar no GitHub | `alembic check` achou 12 colunas divergentes; pip-audit achou CVEs em starlette, pyjwt e python-multipart; mypy achou `Optional` sem checagem |
| Observabilidade | logs JSON com lista de campos permitidos, `X-Request-ID`, 500 sem vazamento, `/saude` e `/pronto` |
| Segurança | limite de taxa, CSP estrita, cabeçalhos, segredo forte obrigatório em produção, exportação e exclusão de conta (`SECURITY.md`) |
| Performance | Lighthouse antes e depois. Login: 64 → 97, LCP 6,0 → 2,3 s (code splitting e gzip). Visão geral: CLS 0,598 → 0,058 (altura reservada nos cards) |

## 5. O que eu faria diferente

- Sessão em cookie `HttpOnly` com CSRF desde o começo, em vez de token no `localStorage`.
- Testes de ponta a ponta (Playwright) para importação e offline; hoje essa parte foi verificada à mão no navegador e registrada.
- Rodar o CI desde o primeiro commit: os problemas que ele achou no fim teriam aparecido cedo.
- Para o assistente, registrar (anonimamente) as perguntas que caem no fallback. Esse seria o dado real para crescer a base de exemplos.

## 6. Números para citar (todos conferíveis)

| Item | Valor |
|---|---|
| Testes de backend | 204 |
| Testes de frontend | 13 |
| Tabelas | 20 |
| Migrações | 9 |
| ADRs | 8 |
| Importação de 5.000 linhas | 3,4 s |
| Categorização, conhecidos | 98,1% automático com 100% de precisão |
| Categorização, novos | 79,5% de precisão no automático |
| Assistente, intenção | 84–93,5% conforme a base (cega: 84%) |
| Lighthouse | performance 96–100 nas telas medidas; acessibilidade 100 |

**Não cite:** número de usuários (não há usuários reais), tempo em produção (não está publicado) nem disponibilidade.
