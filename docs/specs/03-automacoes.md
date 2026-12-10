# Frente 3 — Motor de automações

## Objetivo

Tirar da pessoa o trabalho repetitivo: categorizar o que sempre cai na mesma categoria, avisar quando um orçamento estoura, fechar o mês com um clique, transformar uma assinatura descoberta em conta fixa.

## Motor de regras (`app/automacoes/motor.py`)

- **Regra = condições (todas precisam valer) + ações, com prioridade.** Fica guardada como JSON validado por schema, com escopo pessoal ou da casa (mesma visibilidade do resto).
- **Condições:**

  | Campo | Operadores |
  |---|---|
  | `descricao` | `contem`, `comeca_com`, `igual` (sem acento e sem caixa) |
  | `estabelecimento` | `igual` |
  | `valor` | `maior_que`, `menor_que`, `entre` |
  | `tipo` | `igual` (DESPESA/RECEITA) |

  Sem regex, de propósito: regex do usuário abre espaço para ReDoS, e `contem` cobre os casos reais.
- **Ações:** `definir_categoria`, `marcar_casa`, `definir_pago_por`, `renomear`, `ignorar` (a linha do extrato não vira lançamento).
- **Resolução:** as regras são avaliadas em ordem de prioridade. Cada *tipo* de ação é decidido pela primeira regra que o define, então duas regras compatíveis se somam ("Uber → Transporte" + "acima de R$ 100 → da casa").
- **Extensível sem reescrever:** operadores e ações ficam em dicionários (`OPERADORES`, `ACOES`). Uma condição ou ação nova é uma função registrada; o motor, o pipeline e a API não mudam. A validação de entrada lê os mesmos registros.
- **Onde roda:**
  - Na importação, antes do categorizador. Regra vence memória e modelo, com confiança 1,0, e a explicação cita o nome da regra.
  - Sob demanda: "aplicar às transações existentes", com relatório do que mudou.

## Sugestões de regras

`GET /regras/sugestoes` analisa o histórico. Um estabelecimento com pelo menos 3 lançamentos, **100% na mesma categoria** e nenhuma regra que já o cubra vira a sugestão "Quando o estabelecimento for X → categoria Y", com o número de ocorrências como evidência. Aceitar cria a regra (`criada_por = sugestao`). Dispensar grava a dispensa, para a mesma sugestão não voltar.

## Orçamentos

- `orcamentos`: categoria (pessoal ou da casa), valor mensal, percentual de alerta (padrão 80%).
- `GET /orcamentos?mes=`: gasto do mês (pela competência; categoria da casa soma a casa inteira), percentual e estado (`ok` / `atencao` / `estourado`).
- **Alertas:** o worker verifica a cada ciclo. Ao cruzar o limiar e ao cruzar 100%, cria um lembrete de push. A chave `orcamento:{id}:{AAAA-MM}:{80|100}` garante **um aviso por limiar por mês**, mesmo rodando a cada minuto.

## Fechamento do mês

- `GET /fechamentos/{mes}` traz um checklist calculado: contas ainda em aberto, itens de importação para conferir, acerto pendente, sobra prevista e se o mês já foi fechado.
- `POST /fechamentos/{mes}` registra o fechamento e, opcionalmente, **move parte da sobra para a reserva**: cria uma despesa paga numa categoria com papel RESERVA, que a página Nossa reserva já soma. `UNIQUE (usuario_id, competencia)` torna o fechamento idempotente: clicar duas vezes não move dinheiro duas vezes.

## Assinatura → conta fixa

`POST /assinaturas/{estabelecimento}/conta-fixa` transforma uma assinatura detectada (Frente 2) numa recorrência, com valor e dia da última cobrança, a categoria mais usada e o cartão mais usado. Daí em diante ela aparece na previsão e nos avisos.

## Histórico e rastreabilidade

`execucoes_automacao` registra cada efeito: regra aplicada em lote, alerta de orçamento, fechamento. Cada registro tem `chave` única quando a ação não pode se repetir. As regras também guardam o contador `execucoes` e a `ultima_execucao`.

## Critérios de aceitação

1. Uma regra criada pela API categoriza (ou ignora) linhas na importação seguinte, e a explicação cita a regra.
2. Duas regras compatíveis se somam; a de maior prioridade vence o conflito.
3. Condição inválida (campo ou operador desconhecido, categoria de outro usuário) é recusada com 422/400.
4. O alerta de orçamento dispara uma vez por limiar por mês.
5. Fechar o mês duas vezes não move a sobra duas vezes.
6. Uma assinatura detectada vira conta fixa e passa a aparecer em contas a pagar.
