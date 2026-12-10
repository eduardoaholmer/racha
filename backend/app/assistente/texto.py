"""Normalização de texto em português para o assistente."""
import re
import unicodedata

NUMEROS = {
    "um": 1, "uma": 1, "dois": 2, "duas": 2, "tres": 3, "quatro": 4, "cinco": 5, "seis": 6, "sete": 7, "oito": 8,
    "nove": 9, "onze": 11,  # "dez" fica de fora: aqui é muito mais "dezembro" do que 10 "doze": 12, "quinze": 15, "vinte": 20,
}

# Forma canônica ← variações. Explícito e testável; um stemmer genérico (RSLP) cortaria demais aqui.
SINONIMOS = {
    "gastar": ["gastei", "gastamos", "gastou", "gastaram", "gasto", "gastos", "gasta", "gastando", "gastar", "despesa",
               "despesas", "torrei", "torramos", "saiu", "sairam", "saida", "saidas", "consumi", "custou", "paguei"],
    "receber": ["recebi", "recebemos", "recebeu", "receber", "receita", "receitas", "entrou", "entrada", "entradas",
                "ganhei", "ganhamos", "ganhou", "ganharam", "ganho", "renda", "salario", "faturei", "caiu"],
    "sobrar": ["sobra", "sobrou", "sobrar", "sobrando", "restar", "resta", "sobre", "livre", "saldo", "azul", "vermelho", "positivo", "negativo"],
    "vencer": ["vence", "vencem", "vencendo", "vencimento", "vencimentos", "vencer", "boleto", "boletos"],
    "pagar": ["pagar", "pago", "paga", "pagas", "pagos", "pagamento", "pagamentos", "falta", "faltam", "pendente", "pendentes", "aberto", "aberta"],
    "conta": ["conta", "contas"],
    "dever": ["devo", "deve", "devemos", "devendo", "dever", "divida", "acerto", "acertar", "pix", "devolver", "devolve"],
    "dividir": ["divisao", "dividir", "dividimos", "dividido", "metade", "racha", "rachar", "proporcional"],
    "fatura": ["fatura", "faturas", "cartao", "cartoes", "credito"],
    "assinatura": ["assinatura", "assinaturas", "streaming", "mensalidade", "mensalidades", "recorrente", "recorrentes"],
    "orcamento": ["orcamento", "orcamentos", "limite", "limites", "teto", "meta"],
    "reserva": ["reserva", "guardado", "guardamos", "guardei", "guardar", "poupanca", "economia", "economizei", "economizamos", "juntamos", "investido", "emergencia"],
    "maior": ["maior", "maiores", "top", "principais", "caro", "cara", "caros", "caras", "carissimo", "alto", "altos", "alta", "altas"],
    "comparar": ["comparar", "comparado", "comparacao", "comparando", "versus", "vs", "diferenca", "aumentou", "diminuiu", "subiu", "baixou"],
    "categoria": ["categoria", "categorias", "onde", "distribuicao", "distribuidas", "distribuidos", "dividiram", "fatia"],
    "como": ["como", "posso", "consigo", "faco", "funciona", "ajuda", "tutorial", "explica", "explicar", "significa"],
    "oi": ["oi", "ola", "bom", "boa", "eae", "opa", "salve", "hey"],
}
_CANONICO = {variante: base for base, variantes in SINONIMOS.items() for variante in variantes}

PARADAS = {
    "a", "o", "as", "os", "de", "da", "do", "das", "dos", "em", "no", "na", "nos", "nas", "e", "que", "qual", "quais",
    "quanto", "quantos", "quanta", "quantas", "eu", "me", "meu", "minha", "meus", "minhas", "nosso", "nossa", "para",
    "pra", "pro", "por", "um", "uma", "foi", "foram", "esta", "estao", "ta", "to", "ja", "ai", "la", "aqui", "isso",
    "esse", "essa", "este", "nesse", "nessa", "neste", "nesta", "agora", "ate", "se", "ao", "aos", "ser", "tem", "temos",
    "tenho", "the", "voce", "vc", "dinheiro", "reais", "real", "r",
}


def sem_acento(texto: str) -> str:
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")


def normalizar(texto: str) -> str:
    """Minúsculas, sem acento, sem pontuação (mantém dígitos, vírgula decimal, / e $)."""
    t = sem_acento(texto).lower()
    t = re.sub(r"[^a-z0-9$/,.\s-]", " ", t)
    t = re.sub(r"(?<!\d)[.,]|[.,](?!\d)", " ", t)  # pontuação que não está entre dígitos
    return re.sub(r"\s+", " ", t).strip()


def palavras(texto_normalizado: str) -> list[str | int]:  # números por extenso viram int
    return [NUMEROS.get(p, p) if p in NUMEROS else p for p in texto_normalizado.split()]


# Palavras de tempo viram entidade (período); para a INTENÇÃO são ruído ("mes passado" não é "comparar").
TEMPO = {
    "janeiro", "fevereiro", "marco", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro",
    "dezembro", "mes", "meses", "semana", "semanas", "ano", "anos", "dia", "dias", "hoje", "ontem", "amanha", "passado",
    "passada", "proximo", "proxima", "ultimos", "ultimas", "vem", "atual",
}


def tokens(texto: str, remover: frozenset[str] = frozenset()) -> list[str]:
    """Tokens canônicos para classificar: sinônimos reduzidos, sem palavras vazias, números nem `remover`."""
    saida = []
    for p in normalizar(texto).split():
        if p in remover:
            continue
        p = _CANONICO.get(p, p)
        if p in PARADAS or p.isdigit() or len(p) < 2:
            continue
        saida.append(p)
    return saida


def levenshtein(a: str, b: str, limite: int = 2) -> int:
    """Distância de edição com parada antecipada (só precisamos saber se é ≤ 1)."""
    if abs(len(a) - len(b)) > limite:
        return limite + 1
    anterior = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        atual = [i]
        for j, cb in enumerate(b, 1):
            atual.append(min(anterior[j] + 1, atual[j - 1] + 1, anterior[j - 1] + (ca != cb)))
        if min(atual) > limite:
            return limite + 1
        anterior = atual
    return anterior[-1]
