# Frente 2 — Importação inteligente de extratos

## Problema

Lançar tudo à mão é o motivo número 1 de abandono de app financeiro. O extrato do banco já tem os dados; falta **entendê-los**: o que já foi lançado, o que é conta fixa sendo paga, o que é a fatura, o que é o Pix para o parceiro, e em que categoria cada gasto entra.

## Pipeline

```
arquivo ──► validação do arquivo ──► parser (OFX | perfil CSV) ──► linhas brutas
        ──► validação por linha ──► normalização ──► deduplicação
        ──► conciliação ──► categorização ──► decisão (lançar | revisar | ignorar)
        ──► persistência atômica do lote + métricas
```

Cada etapa é uma função pura em `backend/app/importacao/`; `pipeline.py` orquestra e é o único que toca o banco.

### 1. Validação do arquivo
- No máximo 2 MB e 5.000 linhas. Sem bytes nulos. Precisa decodificar como UTF-8, ou cair para cp1252, como fazem alguns bancos.
- OFX precisa conter `<OFX>`. CSV precisa ter um cabeçalho que algum perfil reconheça (ou o genérico).
- **Idempotência no nível do arquivo:** o SHA-256 dos bytes identifica o arquivo. Reenviar o mesmo arquivo devolve o lote já existente, sem reprocessar.

### 2. Parsers (registro extensível)
- `OfxParser`: aceita OFX 1.x (SGML, sem tags de fechamento) e 2.x (XML). Lê `STMTTRN` (DTPOSTED, TRNAMT, FITID, MEMO/NAME), detecta extrato de cartão (`CREDITCARDMSGSRSV1`) e o banco (`ORG` / `BANKID`).
- `PerfilCsv`: um perfil por instituição declara a assinatura do cabeçalho, o separador, o formato de data, as colunas e a **convenção de sinal**. No CSV do cartão Nubank, por exemplo, o valor positivo é gasto. Perfis iniciais: Nubank conta, Nubank cartão, Inter conta e genérico (`data;descrição;valor`).
- **Adicionar um banco = adicionar um perfil de dados**, sem mexer no pipeline. O registro escolhe o perfil cuja assinatura casa com mais colunas.

### 3. Validação por linha e falhas parciais
- Data ou valor que não se lê, ou descrição vazia, viram item `invalido` com motivo. **O resto do arquivo continua.**
- Erro inesperado no meio do pipeline: rollback da transação inteira, sem nenhum efeito gravado. O erro vai para o log sem conteúdo do extrato, e a pessoa pode reenviar o arquivo. Nunca sobra meio lote no banco.

### 4. Normalização
- Descrição sem acento, minúscula e sem ruído: prefixos (`compra cartao`, `pix enviado`, `pag*`), datas, sequências numéricas longas e o marcador de parcela.
- **Chave do estabelecimento:** os 1 a 2 primeiros termos significativos (`IFOOD *RESTAURANTE SABOR` → `ifood`; `UBER *TRIP` → `uber`). É essa chave que liga transações de meses diferentes.
- **Parcela:** `PARC 03/10`, `03/10`, `PARCELA 3 DE 10` → (3, 10), quando 1 ≤ n ≤ total ≤ 48.

### 5. Deduplicação
- **Hash de deduplicação:** usuário + conta + data + valor + descrição normalizada + **número da ocorrência**. Duas compras iguais no mesmo dia continuam sendo duas, e reimportar um extrato que se sobrepõe ao anterior não duplica nada.
- Usa o `FITID` do OFX quando existe, porque é o identificador do próprio banco.
- **Duplicata de lançamento manual:** a mesma quantia, a até 2 dias de distância, com o mesmo estabelecimento ou descrição parecida (Jaccard ≥ 0,5) vira item `duplicado`, apontando para o lançamento existente.

### 6. Conciliação
Cada regra é uma função que recebe o item e os candidatos já carregados, e devolve `(alvo, pontuação, explicação)`. Vence a maior pontuação acima do limiar. A explicação aparece na tela, por exemplo: *"Débito de R$ 4.800,00 em 05/12 = conta fixa Aluguel (vence 05/12)"*.

| Caso | Regra | Efeito |
|---|---|---|
| Conta fixa sendo paga | débito com o mesmo valor (ou até ±10% se a conta é *estimada*), a até 5 dias do vencimento, conta em aberto que eu pago | marca a conta como paga na data do extrato |
| Fatura do cartão | débito com "fatura"/"pagamento cartão"/nome do cartão e valor = total da fatura (±R$ 1) | registra a fatura como paga |
| Pix entre o casal | "pix"/"transf" + primeiro nome do parceiro na descrição | vira **acerto** do mês (ou abate o pendente); não é despesa |
| Transferência entre contas próprias | "aplicação", "resgate", "mesma titularidade", "transf. entre contas" | ignorado, com motivo |
| Parcela já conhecida | mesma chave de estabelecimento e valor de uma parcela já gerada no mês | concilia com a parcela existente |
| Renda esperada | crédito = salário fixo do mês em aberto | marca a renda como recebida |

### 7. Categorização (sem IA paga)
Cascata, da evidência mais forte para a mais fraca. A primeira que decide vence:
1. **Regra do usuário** (motor da Frente 3): confiança 1,0.
2. **Memória de estabelecimento:** a mesma chave já foi categorizada pelo casal, com no mínimo 2 ocorrências e ≥ 80% numa mesma categoria. Confiança = proporção × fator de suporte.
3. **Naive Bayes multinomial**, implementado à mão (cerca de 60 linhas em `classificador.py`), treinado no **histórico do próprio casal** com tokens + bigramas da descrição normalizada e suavização de Laplace. Confiança = probabilidade a posteriori normalizada.
4. Sem evidência: vai para revisão sem sugestão.

**Decisão:** confiança ≥ 0,80 lança automaticamente; abaixo disso, vai para a **fila de revisão**.

**Aprendizado:** cada confirmação ou correção vira uma transação com `estabelecimento` gravado. O próximo import já treina com ela, então não existe "modelo" persistido para ficar velho. Corrigir 2 vezes o mesmo estabelecimento para a mesma categoria gera uma **sugestão de regra** (Frente 3).

### 8. Rastreabilidade
- `importacoes` (o lote: arquivo, hash, perfil, contagens por status, duração em ms, quem importou) e `importacao_itens` (cada linha: dado bruto, normalizado, status, motivo, sugestão, confiança, origem da sugestão, conciliação, transação gerada).
- **Desfazer importação:** apaga as transações criadas e reverte as conciliações (despaga a conta, remove a fatura paga e o acerto criados). Tudo isso porque cada efeito ficou registrado no item.

### 9. Assinaturas
Agrupa o histórico por chave de estabelecimento. Uma **assinatura** tem pelo menos 3 meses distintos, intervalo médio entre 25 e 35 dias e variação de valor ≤ 15%. Vale para gastos no cartão e na conta. Mostra o total mensal e a última cobrança.

## API

- `POST /importacoes` (multipart: `arquivo`; opcional `cartao_id`, para fatura de cartão) → resumo do lote.
- `GET /importacoes` → histórico. `GET /importacoes/{id}` → lote com itens.
- `POST /importacoes/itens/{id}/confirmar` (`categoria_id`, `da_casa`) e `POST /importacoes/itens/{id}/ignorar`.
- `GET /importacoes/revisao` → itens pendentes de todos os lotes.
- `DELETE /importacoes/{id}` → desfaz.
- `GET /assinaturas`.

## Critérios de aceitação

1. Os arquivos de exemplo (OFX SGML, CSV Nubank, CSV Inter) importam sem erro, e cada caso de conciliação da tabela é coberto por teste.
2. Reimportar o mesmo arquivo não cria nada. Importar um extrato sobreposto cria só as linhas novas.
3. Uma linha inválida no meio do arquivo não impede as outras, e o motivo aparece no item.
4. A acurácia da categorização numa base de avaliação fictícia é **medida** por script (`scripts/avaliar_categorizacao.py`) e registrada com o método usado.
5. O tempo de importação de 5.000 linhas é medido e registrado.
6. Desfazer uma importação deixa o banco como estava antes (teste).
7. Na tela, o usuário vê o resumo, a explicação de cada conciliação e consegue revisar o que ficou pendente com um toque.
