"""Frases de treino por intenção (escritas à mão). A base de avaliação usa frases DIFERENTES destas."""

EXEMPLOS: dict[str, list[str]] = {
    "gasto_total": [
        "quanto gastei esse mês", "quanto gastamos em novembro", "qual foi o total de despesas", "quanto saiu da conta",
        "quanto eu gastei com mercado", "total gasto com uber", "quanto torramos com delivery", "gastos com farmácia em outubro",
        "quanto a gente gastou no mês passado", "despesa total do mês", "quanto foi de gasto com transporte",
        "quanto custou o mercado", "soma das despesas", "quanto paguei de luz",
    ],
    "gastos_por_categoria": [
        "onde gastei mais", "com o que mais gastamos", "gastos por categoria", "pra onde foi o dinheiro",
        "em que categoria gastei mais", "divisão dos gastos por categoria", "como foram distribuídas as despesas",
        "quais categorias pesaram mais", "resumo dos gastos por tipo", "categoria com mais despesa",
    ],
    "maiores_gastos": [
        "quais foram os maiores gastos", "top 5 despesas do mês", "as compras mais caras", "maiores despesas de novembro",
        "o que foi mais caro esse mês", "lista dos gastos mais altos", "principais gastos", "gastos acima de 500 reais",
        "despesas maiores que 100", "qual foi a maior compra",
    ],
    "receita_total": [
        "quanto recebi esse mês", "quanto entrou de dinheiro", "qual foi minha renda", "quanto ganhamos em novembro",
        "total de receitas", "quanto caiu de salário", "entradas do mês", "quanto eu ganhei mês passado",
        "renda do casal", "quanto entrou na conta",
    ],
    "saldo_previsto": [
        "quanto vai sobrar", "qual meu saldo previsto", "vai sobrar dinheiro esse mês", "quanto fica livre depois das contas",
        "sobra do mês", "quanto eu tenho livre", "vou fechar o mês no positivo", "quanto resta do salário",
        "previsão de saldo", "quanto sobra depois de pagar tudo",
    ],
    "contas_a_pagar": [
        "o que vence essa semana", "quais contas faltam pagar", "contas a pagar do mês", "tem boleto vencendo",
        "o que está em aberto", "próximos vencimentos", "quais contas vencem amanhã", "falta pagar alguma conta",
        "contas pendentes", "o que eu preciso pagar ainda", "vencimentos da semana que vem", "tem conta atrasada",
    ],
    "divisao": [
        "quem pagou mais esse mês", "quanto ela me deve", "quanto eu devo pra ele", "como está a divisão da casa",
        "acerto do mês", "quanto tenho que passar no pix", "quem deve quem", "a divisão está equilibrada",
        "quanto cada um pagou da casa", "preciso devolver alguma coisa", "quanto falta acertar",
    ],
    "fatura": [
        "quanto está a fatura", "valor da fatura do cartão", "fatura de dezembro", "quanto vem no cartão",
        "quanto devo no cartão de crédito", "fatura do próximo mês", "limite livre do cartão", "quando vence a fatura",
        "quanto já gastei no cartão", "parcelas do cartão",
    ],
    "comparar_meses": [
        "gastei mais que mês passado", "comparar com outubro", "meus gastos aumentaram", "diferença entre novembro e outubro",
        "gastamos menos esse mês", "comparação com o mês anterior", "subiu o gasto com mercado", "como foi em relação ao mês passado",
        "o gasto caiu", "esse mês versus mês passado",
    ],
    "assinaturas": [
        "quais assinaturas eu tenho", "quanto gasto com streaming", "minhas mensalidades", "cobranças recorrentes",
        "quanto pago de assinatura por mês", "tem alguma assinatura esquecida", "lista de assinaturas", "serviços que cobram todo mês",
    ],
    "orcamento": [
        "como está o orçamento", "estourei o orçamento", "quanto falta pro limite de lazer", "orçamento de mercado",
        "já passei do limite", "situação dos orçamentos", "quanto ainda posso gastar com delivery", "meta de gastos do mês",
    ],
    "reserva": [
        "quanto temos guardado", "quanto tem na reserva", "nossa reserva de emergência", "quanto economizamos",
        "quanto falta pra meta da reserva", "quanto guardei esse ano", "valor da poupança", "evolução da reserva",
    ],
    "ajuda": [
        "como importo o extrato", "como funciona a conciliação", "como convido minha esposa", "como criar uma regra",
        "o que é a divisão proporcional", "como ativar as notificações", "como colocar na agenda", "funciona sem internet",
        "como apagar meus dados", "como marcar uma conta como paga", "o que significa conta fixa", "como faço para dividir uma conta",
        "como instalar o app", "meus dados estão seguros",
    ],
    "saudacao": ["oi", "olá", "bom dia", "boa tarde", "boa noite", "e aí", "oi tudo bem", "olá assistente", "opa"],
}
