"""Classificação de intenção: TF-IDF + cosseno com o centróide de cada intenção, mais pistas.

Por que centróide e não k-NN: com ~12 exemplos por intenção, a média suaviza frases atípicas
e a previsão é O(nº de intenções). Por que TF-IDF: palavras que aparecem em todas as
intenções ("gastar", "mes") pesam pouco; as que distinguem ("fatura", "dever") pesam muito.
"""
import math
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass

from app.assistente.exemplos import EXEMPLOS
from app.assistente.texto import TEMPO, tokens

LIMIAR = 0.30  # abaixo disso, não confiamos na intenção
MARGEM_AMBIGUA = 0.04  # 1ª e 2ª mais próximas que isso: perguntamos qual era


def caracteristicas(texto: str, remover: frozenset[str] = frozenset()) -> list[str]:
    """Mesma função no treino e na consulta: palavras de tempo e entidades já extraídas não votam na intenção."""
    ts = tokens(texto, frozenset(TEMPO) | remover)
    return ts + [f"{a}_{b}" for a, b in zip(ts, ts[1:], strict=False)]


@dataclass(frozen=True)
class Classificacao:
    intencao: str
    confianca: float
    segunda: str | None
    margem: float
    pontuacoes: dict[str, float]

    @property
    def ambigua(self) -> bool:
        return self.segunda is not None and self.margem < MARGEM_AMBIGUA and self.confianca >= LIMIAR

    @property
    def confiavel(self) -> bool:
        return self.confianca >= LIMIAR and not self.ambigua


class ClassificadorIntencoes:
    def __init__(self, exemplos: dict[str, list[str]]):
        docs = [(intencao, Counter(caracteristicas(frase))) for intencao, frases in exemplos.items() for frase in frases]
        n = len(docs)
        df = Counter(t for _, doc in docs for t in doc)
        self.idf = {t: math.log((1 + n) / (1 + c)) + 1 for t, c in df.items()}
        somas: dict[str, Counter[str]] = {}
        for intencao, doc in docs:
            somas.setdefault(intencao, Counter()).update(self._vetor(doc))
        self.centroides = {i: self._normalizar(v) for i, v in somas.items()}

    def _vetor(self, contagem: Counter) -> dict[str, float]:
        return {t: (1 + math.log(c)) * self.idf.get(t, 0.0) for t, c in contagem.items() if t in self.idf}

    @staticmethod
    def _normalizar(v: Mapping[str, float]) -> dict[str, float]:
        norma = math.sqrt(sum(x * x for x in v.values())) or 1.0
        return {t: x / norma for t, x in v.items()}

    def classificar(self, texto: str, pistas: dict[str, float] | None = None, remover: frozenset[str] = frozenset()) -> Classificacao:
        consulta = self._normalizar(self._vetor(Counter(caracteristicas(texto, remover))))
        pontos = {i: sum(x * c.get(t, 0.0) for t, x in consulta.items()) for i, c in self.centroides.items()}
        for intencao, bonus in (pistas or {}).items():
            pontos[intencao] = pontos.get(intencao, 0.0) + bonus
        ordem = sorted(pontos.items(), key=lambda x: -x[1])
        (primeira, p1), (segunda, p2) = ordem[0], ordem[1]
        return Classificacao(primeira, round(p1, 4), segunda, round(p1 - p2, 4), {k: round(v, 4) for k, v in ordem[:4]})


CLASSIFICADOR = ClassificadorIntencoes(EXEMPLOS)
