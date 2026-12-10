# ADR 0007 — Assistente em PT-BR sem LLM: TF-IDF + regras + BM25, medido em três bases

- **Status:** aceito (2026-12-11)
- **Contexto:** perguntas sobre os dados e sobre o app, em português coloquial, sem API paga e sem mandar dados financeiros para terceiros. O comportamento precisa ser explicável numa entrevista, linha por linha.
- **Alternativas:**
  - **LLM local** (llama.cpp): GBs de imagem e de RAM, latência alta em CPU e resposta não determinística sobre dinheiro.
  - **Embeddings locais** (sentence-transformers): ~400 MB, cobertura maior, mas difícil de depurar ("por que caiu nessa intenção?").
  - **Só regex:** frágil, e cada frase nova exige uma regra.
- **Decisão:**
  - **Pipeline:** normalização + léxico de sinônimos → entidades → intenção → decisão → consulta.
  - **Intenção:** TF-IDF com cosseno ao centróide de cada intenção (exemplos escritos à mão), mais pistas de alta precisão.
  - **Mascaramento de entidades:** as palavras que já viraram entidade (categoria, nome do parceiro, tempo, pessoa) não votam na intenção. Foi a maior melhora isolada: "quanto paguei de streaming" é gasto numa categoria, não "assinaturas".
  - **Decisão** numa função pura (`decidir`), usada tanto pelo endpoint quanto pela avaliação:
    1. confiante → consulta;
    2. 1ª e 2ª intenções próximas → pergunta qual era;
    3. base de conhecimento (BM25, truncamento em 5 letras) acima do limiar;
    4. só entidade de gasto → gasto total;
    5. fallback com perguntas que funcionam.
  - **Segurança:** o texto nunca vira SQL. Entidades são parâmetros de consultas fixas sobre o escopo do usuário.
- **Avaliação honesta** (`scripts/avaliar_assistente.py`, "hoje" fixo):

  | Base | Como foi usada | Intenção |
  |---|---|---|
  | Desenvolvimento (88) | análise de erros nas duas rodadas | 83,0% → 89,8% → **92,0%** |
  | Reservada (31) | escrita antes da 1ª rodada; erros vistos depois dela | 87,1% → **93,5%** |
  | Cega (25) | escrita antes da 2ª rodada | **84,0% medida cega**; 88,0% depois de uma correção na busca de artigos que um teste unitário apontou (a base não estava mais cega para essa mudança) |

  Categoria/estabelecimento e período ficaram entre 93% e 100% nas três bases. Commits separados registram que as bases reservada e cega existiam antes de cada rodada de ajustes.
- **Limitações:**
  - vocabulário fechado ("quais serviços eu assino" cai no fallback);
  - sem raciocínio de várias etapas;
  - negação não tratada;
  - "mais caro que em outubro" às vezes vira "maiores gastos".

  Esses são os próximos casos para a base de exemplos.
