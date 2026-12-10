# Preparação para entrevista

Perguntas prováveis sobre o Racha, com respostas baseadas no código. Leia em voz alta e reescreva com suas palavras. Uma resposta decorada soa decorada. Os caminhos são relativos a `backend/app/` ou `frontend/src/`.

**Formato de toda resposta:** o problema → o que foi feito → por quê (alternativa descartada) → como sei que funciona.

---

## Básico

**1. Me fala do projeto em 30 segundos.**
É um app de finanças para casais. Cada pessoa tem login, as contas da casa são divididas meio a meio ou pela renda, o extrato do banco é importado e conciliado sozinho, e um assistente responde perguntas em português sem usar LLM. Backend em FastAPI e Postgres, front em React como PWA que funciona offline, imagem Docker única e CI. São 141 testes de backend.

**2. Por que FastAPI?**
Validação com Pydantic na fronteira (limites de tamanho, `valor > 0`, duas casas decimais), injeção de dependência para sessão de banco, usuário e escopo (`api/deps.py`) e OpenAPI de graça. O app é síncrono com SQLAlchemy: nesta carga, assíncrono não traria ganho e complicaria as transações.

**3. Como o dinheiro é representado?**
`Decimal` no Python e `NUMERIC(12,2)` no banco, nunca float. Os arredondamentos usam `ROUND_HALF_UP` num lugar só (`services/dinheiro.py`). A API devolve string ("1180.40") e o front só formata. Float não representa 0,10 exatamente, e somas de centavos derivam.

**4. Como funciona a autenticação?**
- Senha com bcrypt (`core/security.py`).
- Login devolve um JWT HS256 que expira em 30 min.
- Toda rota protegida depende de `get_current_usuario`.
- Em produção, o app não sobe com `SECRET_KEY` curta ou de exemplo (`core/config.py`).

**5. O que é a "competência" de uma transação?**
O mês a que ela pertence para o orçamento, que pode ser diferente da data. Uma compra no cartão depois do fechamento cai na fatura do mês seguinte. Toda transação guarda `competencia` (dia 1 do mês), e os painéis filtram por ela (`services/datas.py::competencia_da_compra`).

**6. Como você testa?**
- pytest contra Postgres real, não SQLite, porque uso restrições e recursos do Postgres;
- cada teste roda dentro de uma transação desfeita no fim (`tests/conftest.py`, `join_transaction_mode="create_savepoint"`), então os testes não dependem de ordem;
- funções puras de cálculo têm testes próprios;
- vitest no front para formatação, fila offline e contraste de cores.

**7. O que é um PWA e o que o seu faz offline?**
É um site instalável com service worker. O do Racha (`sw.js`) guarda o app em cache, serve as leituras da API do cache quando não há rede, guarda lançamentos numa fila no IndexedDB para enviar depois, recebe arquivos compartilhados do app do banco (share target) e mostra notificações push.

**8. Como roda o projeto?**
Docker Compose com db, backend, worker e frontend. Para produção há uma imagem multi-stage: o Node compila o front e o Python serve a API em `/api` e o app em `/`. As migrações rodam na inicialização.

---

## Intermediário

**9. Como você garante que uma pessoa não veja os dados de outra?**
- O escopo é calculado no servidor a partir do token, nunca vem do cliente.
- Uma única função, `filtro_visivel` (`crud/escopo.py`), monta a condição "pessoal meu OU da minha casa", e todas as consultas passam por ela, inclusive as do assistente e da exportação.
- Busca por ID sempre combina ID e escopo; de outra casa, responde 404.
- Há testes específicos (`test_visibilidade.py`).
- Evolução possível: Row-Level Security no Postgres como segunda barreira.

**10. Como a divisão da casa evita perder centavo?**
A parte do primeiro membro é arredondada, e o segundo fica com `total − parte` (`services/divisao.py::partes_justas`). Arredondar as duas partes separadamente pode somar R$ 0,01 a mais ou a menos. Depois, o pendente é `pago − parte justa − acertos já registrados`.

**11. Explique a idempotência da fila offline.**
Cada lançamento offline ganha um UUID (`client_id`) no aparelho. A coluna é `UNIQUE` no banco: se o app reenviar (rede instável, duas abas), a segunda inserção bate na restrição e a API devolve o registro existente. Checar "já existe?" no código teria condição de corrida; a restrição do banco não tem. ADR 0002, `test_idempotencia.py`.

**12. Como a importação evita lançar a mesma coisa duas vezes?**
Em três níveis:
- SHA-256 do arquivo, único por usuário;
- hash por linha com um contador de ocorrências, porque duas corridas de Uber iguais no mesmo dia são duas compras e não podem ser deduplicadas entre si;
- o FITID, quando o OFX traz.

O hash da linha tem índice único parcial, então a mesma linha vinda de outro arquivo também é detectada.

**13. O que é conciliação e em que ordem ela acontece?**
É reconhecer que uma linha do extrato corresponde a algo já previsto, em vez de criar um lançamento novo. A ordem vai do mais específico ao mais genérico (`importacao/conciliacao.py`):
1. transferência entre contas próprias (ignora);
2. Pix entre o casal (vira acerto);
3. pagamento de fatura (tolerância de R$ 1);
4. conta fixa (±5 dias; 10% de tolerância se o valor era estimado);
5. salário;
6. parcela já lançada ou duplicado.

A ordem importa: um Pix para a parceira com o valor do aluguel não pode virar "aluguel pago".

**14. Por que não usar um LLM para categorizar?**
Custo por chamada, dado financeiro saindo para terceiros, resultado não determinístico e difícil de testar. A cascata (`importacao/classificador.py`) é:
- regra do usuário;
- memória do estabelecimento (≥ 2 vezes, ≥ 80% iguais);
- Naive Bayes escrito à mão.

Só lança sozinho com confiança ≥ 0,80; o resto vai para revisão. Com estabelecimento conhecido: 98,1% automático e 100% de precisão. Com estabelecimento novo, a precisão automática passou de 57% para 79,5% depois da calibração. ADR 0003.

**15. Como funciona o desfazer da importação?**
Cada item registra o efeito que aplicou (`transacao_criada`, `marcou_pago`, `fatura_paga`, `acerto`) e a referência. Desfazer percorre os itens e reverte exatamente aqueles efeitos: apaga o que criou e desmarca o que marcou. Não é "apagar tudo do período", que destruiria lançamentos manuais. ADR 0004.

**16. Como o worker de lembretes evita mandar duas vezes?**
- Planejar insere com chave única (`conta:42:2026-12-05`) e `ON CONFLICT DO NOTHING`;
- despachar pega os pendentes com `FOR UPDATE SKIP LOCKED`, então dois workers nunca pegam o mesmo; a trava e a mudança de status ficam na mesma transação (`notificacoes/despachante.py`);
- antes de enviar, `ainda_valido` confere se o motivo continua existindo: conta paga depois do planejamento vira `cancelado`, não um aviso inútil.

Falha de rede gera retentativa em 1, 5 e 30 min. Resposta 410 do serviço de push remove a inscrição. ADR 0005.

**17. Como é o motor de regras?**
Condições e ações são dados (JSON). Os operadores (`contem`, `maior_que`, `entre`…) e as ações (`definir_categoria`, `marcar_casa`…) ficam num dicionário (`automacoes/motor.py`). A mesma tabela valida a regra na API e a executa: um operador novo é uma linha no registro. Com conflito, vale a regra de maior prioridade por tipo de ação. ADR 0006.

**18. O que você mediu de performance e o que melhorou?**
- **Backend:** importação de 5.000 linhas, de 38 s para 3,4 s. O cProfile mostrou comparação O(n·m) na conciliação, `flush` por linha e autoflush; as correções foram índice por valor, um `flush` no fim e `no_autoflush`.
- **Front:** Lighthouse no login de 64 para 97 (bundle de ~760 KB sem compressão; resolvido com code splitting e gzip) e CLS da visão geral de 0,598 para 0,058 (altura reservada nos cards enquanto carregam).

---

## Avançado

**19. Como o assistente entende "e no mês passado?"**
A resposta anterior devolve um `contexto` (intenção, alvo, período, pessoa) que o cliente reenvia. Se a nova frase é curta ou começa com "e ", traz uma entidade e não tem intenção confiante própria, o assistente reaproveita a intenção anterior e mescla as entidades (`assistente/assistente.py::_eh_continuacao`, `_mesclar`). O servidor não guarda conversa: escala sem estado e não há histórico de perguntas para vazar.

**20. Como você mediu a acurácia do assistente sem se enganar?**
Três bases de perguntas escritas à mão, diferentes das frases de treino:
- desenvolvimento: usada para analisar erros;
- reservada: commitada antes da 1ª rodada de ajustes;
- cega: commitada antes da 2ª, e não analisada.

A avaliação chama a mesma função `decidir()` do endpoint, para medir o caminho real e não uma aproximação. A cega deu 84,0%. Depois uma correção na busca de artigos, motivada por um teste unitário, levou a 88%, e declarei as duas medidas. Um teste mantém um piso para pegar regressões.

**21. Por que mascarar entidades antes de classificar a intenção?**
Em "quanto paguei de streaming", "streaming" é o nome de uma categoria, mas também é uma palavra forte dos exemplos de "assinaturas". Sem máscara, a categoria puxava a intenção errada. Removendo do vetor as palavras que já viraram entidade (e as de tempo, que viram período), a intenção é decidida pelo resto da frase. Foi a maior melhora isolada da 1ª rodada.

**22. Quais os riscos de segurança que você aceitou?**
- Token no `localStorage`: o service worker e a fila precisam dele. A compensação é a CSP estrita (`script-src 'self'`, sem inline nem `eval`, verificada sem violações), o código sem `innerHTML` e a expiração de 30 min.
- Não há revogação de JWT.
- O limite de taxa fica em memória (um processo).

Tudo está em `SECURITY.md`, "Limites conhecidos", com o caminho de correção (cookie HttpOnly + CSRF, Redis). ADR 0008.

**23. O que acontece ao apagar a conta de uma pessoa da casa?**
- Exige a senha de novo.
- Antes de apagar, os itens **da casa** que ela criou passam para quem fica, porque são histórico do casal e apagá-los mudaria a divisão da outra pessoa.
- Os dados pessoais saem por `ON DELETE CASCADE`.
- Se ninguém mais mora na casa, ela também é apagada.

Testado em `test_operacao.py`.

**24. Como você garante que models e migrações não divergem?**
`alembic check` no CI compara o esquema gerado pelos models com o banco migrado. Ao ligar, ele achou 12 colunas de timestamp anuláveis no banco e obrigatórias no model, além de dois índices que só existiam na migração. Uma migração nova corrigiu, testada com `upgrade`, `downgrade` e `upgrade`.

**25. Se o app tivesse 100 mil casais, o que mudaria primeiro?**
- Limite de taxa e cache em Redis.
- Worker com mais réplicas (o `SKIP LOCKED` já permite).
- Importação assíncrona (fila + status de processamento) para arquivos grandes.
- Particionar `transacoes` por competência, se as consultas por mês ficassem lentas.
- Cache dos painéis por mês fechado.
- Medir antes: o benchmark de importação e os logs com `duracao_ms` já mostram onde está o tempo.

**26. Por que um monólito?**
Um desenvolvedor, um domínio e um banco. Os módulos têm fronteiras claras (`importacao`, `automacoes`, `assistente`, `notificacoes`) e se comunicam por funções, não por rede. Microsserviços trariam deploy múltiplo, consistência distribuída e observabilidade cara sem resolver nenhum problema que o projeto tem.

---

## Perguntas difíceis (e respostas honestas)

**"Você escreveu isso sozinho?"**
Diga como foi: a evolução foi feita em par com IA (Claude Code). Você definiu o produto e as restrições e conduziu as decisões. Mostre que entende o código explicando uma parte no detalhe, sem ler. Não negue o uso de IA: o histórico de commits mostra.

**"Tem usuários?"**
Não. É um projeto de portfólio com dados fictícios, e não está publicado. As métricas são de testes e benchmarks locais.

**"O que está faltando?"**
Testes de ponta a ponta automatizados (hoje são verificações manuais registradas), CI ainda não executado no GitHub, push testado só no protocolo, sessão em cookie e extrato em PDF.

**"O que você aprendeu?"**
Escolha uma das três e conte a história completa:
- restrição de banco vence verificação no código para idempotência;
- medir antes de otimizar (o cProfile mostrou o O(n·m) que eu não teria adivinhado);
- separar base de avaliação cega, porque é fácil se enganar ajustando para a base que você está olhando.
