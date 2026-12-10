# Frente 5 — Assistente em português, sem LLM

## Objetivo

Responder em linguagem natural perguntas sobre **os dados** ("quanto gastamos com mercado em novembro?", "quem pagou mais esse mês?") e **sobre o app** ("como importo o extrato?"). Precisa ser funcional, sem API paga, transparente sobre o que entendeu e honesto quando não entende.

## Pipeline (`backend/app/assistente/`)

```
pergunta → normalização → entidades → intenção (+ confiança) → decisão
         → consulta estruturada | base de conhecimento | pedido de esclarecimento | fallback
         → resposta (texto + dados + "entendi assim:" + sugestões) + contexto para a próxima pergunta
```

### 1. Normalização (`texto.py`)
Minúsculas, sem acento, sem pontuação (preservando valores como `r$ 50,90`), números por extenso até vinte ("dois meses"), e um **léxico de sinônimos** que reduz variações a uma forma canônica (`gastei`, `gastamos`, `gastos`, `despesas` → `gastar`; `recebi`, `entrou`, `ganhei` → `receber`). Não usamos stemmer genérico: em português o RSLP corta demais nesse vocabulário curto, e o léxico é explícito e testável.

### 2. Entidades (`entidades.py`)
- **Período:**
  - relativos: hoje, ontem, esta semana, semana passada, este mês, mês passado, próximo mês, este ano, ano passado, últimos N dias/meses;
  - absolutos: nome do mês (com ou sem ano; sem ano, o mês mais recente que não está no futuro), `dd/mm`, `dd/mm/aaaa`, "de março a maio", "em 2025".

  Sem período, o padrão é o mês atual, e a resposta diz que assumiu isso.
- **Categoria e estabelecimento:** casamento exato com as categorias do casal; tolerância a erro de digitação (distância de Levenshtein ≤ 1 em palavras com 5 letras ou mais: "mercdo" → Mercado); e a chave de estabelecimento do histórico ("uber", "ifood").
- **Pessoa:** "eu"/"meu" → quem pergunta; nome do parceiro, "ela", "ele", "minha esposa"... → parceiro; "nós", "a casa", "casal" → casa.
- **Valor e limites:** "acima de R$ 100", "menos de 50 reais"; "top 5", "maiores".

### 3. Intenção (`intencoes.py`)
**TF-IDF + similaridade do cosseno com o centróide de cada intenção**, treinado em frases de exemplo (cerca de 10 a 15 por intenção, em `exemplos.py`). Implementado à mão. Sobre isso, **pistas** com peso fixo: a presença de uma entidade de categoria favorece "gasto em categoria"; "deve" e "acerto" favorecem "divisão".

- **Confiança:** a similaridade da 1ª intenção e a **margem** para a 2ª.
  - ≥ limiar e margem boa: responde.
  - Duas intenções próximas: **pergunta qual era** (ambiguidade explícita, com dois botões).
  - Baixa: tenta a base de conhecimento. Se nada servir, fallback com sugestões de perguntas.

Intenções: `gasto_total`, `gastos_por_categoria`, `maiores_gastos`, `receita_total`, `saldo_previsto`, `contas_a_pagar`, `divisao`, `fatura`, `comparar_meses`, `assinaturas`, `orcamento`, `reserva`, `ajuda`, `saudacao`.

### 4. Consultas (`consultas.py`)
Cada intenção é uma função que recebe as entidades e o escopo do usuário e consulta o banco pelas mesmas funções do painel (visibilidade, competência, divisão). **Nenhum SQL é montado a partir do texto do usuário:** entidades viram parâmetros de consultas fixas. A resposta traz texto, dados (lista ou tabela) e a explicação do que foi entendido.

### 5. Base de conhecimento (`conhecimento.py` + `base_conhecimento.md`)
Artigos curtos sobre o app (importar, conciliação, divisão, convite, regras, avisos, offline, privacidade), recuperados por **BM25** sobre os mesmos tokens normalizados.

### 6. Contexto de conversa
O servidor não guarda estado: o cliente devolve o `contexto` da resposta anterior (intenção e entidades). "E em outubro?" reaproveita a intenção e troca só o período. "E com uber?" troca a categoria ou o estabelecimento.

## Avaliação

`tests/fixtures/assistente_avaliacao.csv` traz perguntas em português escritas à mão, com variações de grafia, gíria e erro de digitação, rotuladas com a intenção e as entidades esperadas. `scripts/avaliar_assistente.py` mede a acurácia de intenção e de entidades. O teste de CI exige um piso de acurácia, para pegar regressões.

## Limitações (documentadas, não escondidas)

- Vocabulário fechado: frases muito diferentes dos exemplos caem no fallback, que oferece perguntas que funcionam.
- Sem raciocínio de várias etapas ("quanto sobraria se eu cortasse metade do iFood?").
- Negação ("tirando o aluguel") só é tratada nos casos de exclusão de categoria.
- Alternativa considerada: um modelo de embeddings local (sentence-transformers). Daria mais cobertura, mas custa cerca de 400 MB de imagem e é uma caixa-preta para explicar numa entrevista. O TF-IDF + regras é suficiente para um domínio fechado e auditável linha a linha.

## Critérios de aceitação

1. Acurácia de intenção medida e registrada (meta ≥ 85% na base de avaliação), com acurácia de período e categoria reportadas separadamente.
2. Toda resposta mostra "entendi: …".
3. Ambiguidade gera pergunta de esclarecimento, não chute.
4. Uma pergunta de continuação ("e em outubro?") funciona.
5. Perguntas sobre o app respondem pela base de conhecimento.
6. Nenhuma pergunta consegue ler dados de outro casal (as consultas usam o escopo do token).
