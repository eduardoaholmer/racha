"""Extração de entidades: período, categoria/estabelecimento, pessoa, valores e limite."""
import re
from calendar import monthrange
from dataclasses import dataclass, field, replace
from datetime import date, timedelta
from decimal import Decimal

from app.assistente.texto import levenshtein, normalizar, palavras

MESES = {
    "janeiro": 1, "jan": 1, "fevereiro": 2, "fev": 2, "marco": 3, "mar": 3, "abril": 4, "abr": 4, "maio": 5, "mai": 5,
    "junho": 6, "jun": 6, "julho": 7, "jul": 7, "agosto": 8, "ago": 8, "setembro": 9, "set": 9, "outubro": 10,
    "out": 10, "novembro": 11, "nov": 11, "dezembro": 12, "dez": 12,
}
NOMES_MES = ["", "janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
_MES_RE = "|".join(sorted(MESES, key=len, reverse=True))
PARCEIRO = {"ela", "ele", "esposa", "marido", "mulher", "namorada", "namorado", "parceira", "parceiro", "companheira", "companheiro", "noiva", "noivo"}
CASA = {"casa", "casal", "juntos", "nossa", "nosso", "nossas", "nossos"}
EU = {"eu", "meu", "meus", "minha", "minhas"}


@dataclass(frozen=True)
class Periodo:
    inicio: date
    fim: date
    rotulo: str
    explicito: bool = True

    @property
    def competencias(self) -> list[date]:
        meses, atual = [], self.inicio.replace(day=1)
        while atual <= self.fim:
            meses.append(atual)
            atual = (atual.replace(day=28) + timedelta(days=4)).replace(day=1)
        return meses

    @property
    def mes_inteiro(self) -> bool:
        return self.inicio.day == 1 and self.fim == _ultimo(self.fim) and len(self.competencias) == 1


@dataclass(frozen=True)
class Alvo:
    tipo: str  # categoria | estabelecimento | papel
    id: int | None
    nome: str


@dataclass(frozen=True)
class Entidades:
    periodo: Periodo
    alvo: Alvo | None = None
    pessoa: str | None = None  # eu | parceiro | casa
    valor_min: Decimal | None = None
    valor_max: Decimal | None = None
    limite: int | None = None
    tipo: str | None = None  # DESPESA | RECEITA
    extras: dict = field(default_factory=dict)

    def com(self, **mudancas) -> "Entidades":
        return replace(self, **mudancas)


def _ultimo(d: date) -> date:
    return d.replace(day=monthrange(d.year, d.month)[1])


def _mes(ano: int, mes: int, explicito: bool = True) -> Periodo:
    inicio = date(ano, mes, 1)
    return Periodo(inicio, _ultimo(inicio), f"{NOMES_MES[mes]} de {ano}", explicito)


def _somar_meses(d: date, n: int) -> date:
    total = d.year * 12 + d.month - 1 + n
    return date(total // 12, total % 12 + 1, 1)


def extrair_periodo(texto: str, hoje: date) -> Periodo | None:
    t = normalizar(texto)
    ws = [str(w) for w in palavras(t)]
    t = " ".join(ws)

    m = re.search(rf"\bde ({_MES_RE}) (?:a|ate) ({_MES_RE})(?: de (\d{{4}}))?\b", t)
    if m:
        ano = int(m.group(3)) if m.group(3) else hoje.year
        ini, fim = MESES[m.group(1)], MESES[m.group(2)]
        inicio = date(ano if ini <= fim else ano - 1, ini, 1)
        return Periodo(inicio, _ultimo(date(ano, fim, 1)), f"{NOMES_MES[ini]} a {NOMES_MES[fim]}")
    m = re.search(r"\bultim[oa]s? (\d+) (dias|semanas|meses)\b", t)
    if m:
        n, unidade = int(m.group(1)), m.group(2)
        if unidade == "meses":
            inicio = _somar_meses(hoje.replace(day=1), -(n - 1))
            return Periodo(inicio, _ultimo(hoje), f"últimos {n} meses")
        dias = n * (7 if unidade == "semanas" else 1)
        return Periodo(hoje - timedelta(days=dias - 1), hoje, f"últimos {n} {unidade}")
    m = re.search(r"\b(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?\b", t)
    if m:
        ano = int(m.group(3)) if m.group(3) else hoje.year
        ano += 2000 if ano < 100 else 0
        try:
            d = date(ano, int(m.group(2)), int(m.group(1)))
            return Periodo(d, d, f"{d:%d/%m/%Y}")
        except ValueError:
            pass
    if re.search(r"\bmes (passado|anterior)\b", t):
        return _mes(*_somar_meses(hoje.replace(day=1), -1).timetuple()[:2])
    if re.search(r"\b(proximo mes|mes que vem)\b", t):
        return _mes(*_somar_meses(hoje.replace(day=1), 1).timetuple()[:2])
    if re.search(r"\b(este|esse|neste|nesse|deste|desse|no|do) mes\b|\bmes atual\b", t):
        return _mes(hoje.year, hoje.month)
    if re.search(r"\bsemana passada\b", t):
        inicio = hoje - timedelta(days=hoje.weekday() + 7)
        return Periodo(inicio, inicio + timedelta(days=6), "semana passada")
    if re.search(r"\b(proxima semana|semana que vem)\b", t):
        inicio = hoje + timedelta(days=7 - hoje.weekday())
        return Periodo(inicio, inicio + timedelta(days=6), "próxima semana")
    if re.search(r"\b(essa|esta|nessa|nesta) semana\b|\bsemana\b", t):
        inicio = hoje - timedelta(days=hoje.weekday())
        return Periodo(inicio, inicio + timedelta(days=6), "esta semana")
    if re.search(r"\bhoje\b", t):
        return Periodo(hoje, hoje, "hoje")
    if re.search(r"\bontem\b", t):
        d = hoje - timedelta(days=1)
        return Periodo(d, d, "ontem")
    if re.search(r"\bamanha\b", t):
        d = hoje + timedelta(days=1)
        return Periodo(d, d, "amanhã")
    if re.search(r"\bano passado\b", t):
        return Periodo(date(hoje.year - 1, 1, 1), date(hoje.year - 1, 12, 31), f"{hoje.year - 1}")
    if re.search(r"\b(este|esse|neste|nesse) ano\b", t):
        return Periodo(date(hoje.year, 1, 1), date(hoje.year, 12, 31), f"{hoje.year}")
    m = re.search(rf"\b({_MES_RE})(?: (?:de )?(\d{{4}}))?\b", t)
    if m and not (m.group(1) in ("mar", "set", "out", "dez", "mai") and not m.group(2) and not re.search(rf"\b(em|de|no|do|desde) {m.group(1)}\b", t)):
        mes = MESES[m.group(1)]
        if m.group(2):
            return _mes(int(m.group(2)), mes)
        ano = hoje.year if mes <= hoje.month else hoje.year - 1  # sem ano: o mais recente que já começou
        return _mes(ano, mes)
    m = re.search(r"\b(?:em|de|no ano de) (20\d{2})\b", t)
    if m:
        ano = int(m.group(1))
        return Periodo(date(ano, 1, 1), date(ano, 12, 31), str(ano))
    return None


@dataclass(frozen=True)
class Catalogo:
    """O que o casal tem cadastrado, para reconhecer na pergunta."""

    categorias: list[tuple[int, str, str]]  # (id, nome, tipo)
    estabelecimentos: list[str]
    nome_parceiro: str | None = None


def _tokens_nome(nome: str) -> list[str]:
    return [w for w in normalizar(nome).split() if w not in {"de", "da", "do", "e", "a", "o"}]


def extrair_alvo(texto: str, catalogo: Catalogo) -> Alvo | None:
    ws = [str(w) for w in palavras(normalizar(texto))]
    conjunto = set(ws)
    melhor = None
    for cid, nome, _ in catalogo.categorias:
        alvo_ws = _tokens_nome(nome)
        if not alvo_ws:
            continue
        exato = all(w in conjunto for w in alvo_ws)
        aproximado = len(alvo_ws) == 1 and len(alvo_ws[0]) >= 5 and any(
            len(w) >= 4 and levenshtein(w, alvo_ws[0], 1) <= 1 for w in ws
        )
        plural = len(alvo_ws) == 1 and (alvo_ws[0] + "s") in conjunto
        if exato or aproximado or plural:
            pontos = len(alvo_ws) * 10 + (5 if exato else 0)
            if melhor is None or pontos > melhor[0]:
                melhor = (pontos, Alvo("categoria", cid, nome))
    if melhor:
        return melhor[1]
    if conjunto & {"moradia", "morar", "habitacao"}:
        # Sem categoria chamada "Moradia": vale o papel MORADIA (aluguel, condomínio, luz…).
        return Alvo("papel", None, "moradia")
    for estab in catalogo.estabelecimentos:
        partes = estab.split()
        if partes and all(p in conjunto for p in partes):
            return Alvo("estabelecimento", None, estab)
    return None


def extrair_pessoa(texto: str, catalogo: Catalogo) -> str | None:
    ws = set(str(w) for w in palavras(normalizar(texto)))
    if catalogo.nome_parceiro and catalogo.nome_parceiro in ws or ws & PARCEIRO:
        return "parceiro"
    if ws & CASA or "a gente" in normalizar(texto):
        return "casa"
    if ws & EU:
        return "eu"
    return None


def _valor(texto: str) -> Decimal:
    t = texto.replace(".", "").replace(",", ".") if "," in texto else texto
    return Decimal(t)


def extrair_valores(texto: str) -> tuple[Decimal | None, Decimal | None]:
    t = normalizar(texto)
    minimo = maximo = None
    m = re.search(r"\b(?:acima de|mais de|maior(?:es)? que|maior(?:es)? de|superior a)\s*r?\$?\s*(\d[\d.,]*)", t)
    if m:
        minimo = _valor(m.group(1))
    m = re.search(r"\b(?:abaixo de|menos de|menor(?:es)? que|ate)\s*r?\$?\s*(\d[\d.,]*)", t)
    if m:
        maximo = _valor(m.group(1))
    return minimo, maximo


def extrair_limite(texto: str) -> int | None:
    t = " ".join(str(w) for w in palavras(normalizar(texto)))
    m = re.search(r"\btop\s*(\d+)\b|\b(\d+)\s+(?:maiores|principais|mais caros|mais caras|primeiros)\b", t)
    if m:
        return min(int(m.group(1) or m.group(2)), 20)
    return None


def extrair(texto: str, catalogo: Catalogo, hoje: date) -> Entidades:
    periodo = extrair_periodo(texto, hoje) or Periodo(hoje.replace(day=1), _ultimo(hoje), f"{NOMES_MES[hoje.month]} de {hoje.year}", explicito=False)
    minimo, maximo = extrair_valores(texto)
    t = normalizar(texto)
    tipo = "RECEITA" if re.search(r"\b(recebi|recebemos|entrou|entradas|receita|receitas|renda|ganhei|salario)\b", t) else None
    return Entidades(
        periodo=periodo, alvo=extrair_alvo(texto, catalogo), pessoa=extrair_pessoa(texto, catalogo),
        valor_min=minimo, valor_max=maximo, limite=extrair_limite(texto), tipo=tipo,
    )
