# ADR 0003 — Categorização em cascata, sem LLM, com calibração medida

- **Status:** aceito (2026-12-10)
- **Contexto:** categorizar linhas de extrato é o que transforma importação em economia de tempo. Restrições: nenhum serviço pago e nenhum LLM; os dados de treino são poucos e pertencem a cada casal; decidir errado sozinho custa mais que pedir revisão, porque o erro fica escondido nos relatórios.
- **Alternativas consideradas:**
  - **LLM via API:** excluído pelas restrições, e também pela privacidade (o extrato iria para terceiros).
  - **scikit-learn:** resolveria, mas traz cerca de 30 MB de dependência para um modelo de dezenas de linhas. Escrever o Naive Bayes à mão o deixa explicável numa entrevista.
  - **Modelo global treinado em dados de muitos usuários:** não há dados reais, e misturar dados de casais diferentes viola o isolamento.
- **Decisão:** uma cascata, da evidência mais forte para a mais fraca (`app/importacao/classificador.py`):
  1. Regra do usuário (1,0).
  2. Memória de estabelecimento: ≥ 2 ocorrências e ≥ 80% numa categoria.
  3. Naive Bayes multinomial com Laplace, usando tokens, bigramas, prefixos de 4 letras e a chave do estabelecimento.
  4. Revisão.

  O modelo é treinado na hora sobre o histórico do casal (até 3.000 lançamentos), então não há artefato para versionar nem para ficar velho.
- **Calibração, decidida por medição** (`scripts/avaliar_categorizacao.py`, base fictícia de 888 linhas, semente 42):
  - Primeira versão, com estabelecimentos nunca vistos: **57%** de precisão nas decisões automáticas (o modelo confiava demais num termo em comum, como "clinica").
  - Com o modelo proibido de decidir sozinho para estabelecimento novo, prefixos de 4 letras e chaves de dois termos para palavras de ramo: **79,5%**. Os erros restantes são ambiguidades reais (`amazon` = Prime ou loja; `clinica` = médica ou veterinária), resolvidas por regra do usuário (Frente 3).
  - Com estabelecimentos já vistos: 100% de acurácia e 98% resolvidos sem revisão. A base sintética é limpa; com extratos reais o número será menor.
- **Consequências:** a primeira importação de um casal novo manda quase tudo para revisão. Isso é deliberado: as confirmações viram treino e a cobertura automática cresce a cada extrato.
