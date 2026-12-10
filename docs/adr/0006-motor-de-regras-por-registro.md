# ADR 0006 — Motor de regras por registro, sem regex nem DSL

- **Status:** aceito (2026-12-11)
- **Contexto:** a pessoa precisa resolver os casos que a categorização automática erra por ambiguidade (`amazon`, `clinica`; ver ADR 0003) e automatizar o que se repete. O motor precisa ser seguro para entrada do usuário e fácil de estender.
- **Alternativas:**
  - **Regex do usuário:** poderosa, mas permite ReDoS (backtracking catastrófico) e é ilegível para o público do app.
  - **DSL ou linguagem de expressão (`eval`, jsonlogic):** flexível demais para o problema, e `eval` é fora de questão.
  - **Código por regra (if/elif):** cada regra nova exigiria um deploy.
- **Decisão:** regras como dados (JSON validado) e comportamento como **registro de funções** (`automacoes/motor.py`).
  - `OPERADORES` liga um nome a (campos aceitos, função) e `ACOES` liga um nome a (validador, aplicador).
  - Um operador novo é uma linha no registro. O schema da API (`RegraIn`) valida pelos mesmos registros, então não existe validação duplicada que possa divergir. É o princípio aberto/fechado aplicado sem cerimônia.
- **Semântica:** as condições de uma regra se combinam com E. As regras são avaliadas por prioridade, e cada *tipo* de ação é decidido pela primeira regra que o define. Isso permite compor regras ("Uber → Transporte" + "acima de R$ 100 → da casa") sem que a ordem de criação importe.
- **Onde atua:** na importação, antes da memória e do modelo (confiança 1,0, explicação com o nome da regra), e sob demanda sobre lançamentos antigos. Lançamento manual não é reescrito: ali a pessoa já decidiu.
- **Aprendizado → regra:** `sugerir_regras` só propõe com evidência forte (≥ 3 lançamentos, 100% numa categoria) e ignora parcelas. Seis parcelas de um notebook são uma compra, não um padrão; o bug apareceu na tela e virou teste.
