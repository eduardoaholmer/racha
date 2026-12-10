"""Categorização sem IA paga: regras → memória de estabelecimento → Naive Bayes → revisão.

Tudo é treinado na hora, a partir do histórico do próprio casal (transações já categorizadas).
Não há modelo salvo para ficar desatualizado: cada correção feita na revisão vira transação
e entra no treino do próximo import.
"""
import math
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass

from app.importacao.normalizacao import tokens

LIMIAR_AUTOMATICO = 0.80
MIN_EXEMPLOS_MODELO = 8  # com menos histórico que isso, o modelo só sugere (nunca decide sozinho)


@dataclass(frozen=True)
class Exemplo:
    descricao: str  # normalizada
    estabelecimento: str
    categoria_id: int


@dataclass(frozen=True)
class Sugestao:
    categoria_id: int | None
    confianca: float
    origem: str  # "regra" | "memoria" | "modelo" | "nenhuma"
    explicacao: str
    alternativas: tuple[int, ...] = ()  # próximas categorias mais prováveis, para a revisão

    @property
    def automatica(self) -> bool:
        return self.categoria_id is not None and self.confianca >= LIMIAR_AUTOMATICO


def caracteristicas(descricao: str, estabelecimento: str) -> list[str]:
    """Tokens, bigramas, prefixos de 4 letras e a chave do estabelecimento.

    O prefixo generaliza entre grafias parecidas ("drogasil" e "drogaria" → "~drog").
    """
    ts = tokens(descricao)
    prefixos = [f"~{t[:4]}" for t in ts if len(t) >= 5]
    return ts + [f"{a}_{b}" for a, b in zip(ts, ts[1:], strict=False)] + prefixos + [f"@{estabelecimento}"]


class NaiveBayes:
    """Naive Bayes multinomial com suavização de Laplace, em log-probabilidades.

    P(c | x) ∝ P(c) · Π P(t | c)^n(t), com P(t | c) = (n(t, c) + α) / (N(c) + α·|V|).
    """

    def __init__(self, alfa: float = 1.0):
        self.alfa = alfa
        self.docs_por_classe: Counter[int] = Counter()
        self.termos_por_classe: dict[int, Counter[str]] = defaultdict(Counter)
        self.total_termos: Counter[int] = Counter()
        self.vocabulario: set[str] = set()

    def treinar(self, exemplos: Iterable[Exemplo]) -> "NaiveBayes":
        for e in exemplos:
            feats = caracteristicas(e.descricao, e.estabelecimento)
            self.docs_por_classe[e.categoria_id] += 1
            self.termos_por_classe[e.categoria_id].update(feats)
            self.total_termos[e.categoria_id] += len(feats)
            self.vocabulario.update(feats)
        return self

    @property
    def n_exemplos(self) -> int:
        return sum(self.docs_por_classe.values())

    def prever(self, descricao: str, estabelecimento: str, classes: set[int] | None = None) -> list[tuple[int, float]]:
        """Classes ordenadas pela probabilidade a posteriori (soma 1 entre as classes consideradas)."""
        candidatas = [c for c in self.docs_por_classe if classes is None or c in classes]
        if not candidatas:
            return []
        feats = [f for f in caracteristicas(descricao, estabelecimento) if f in self.vocabulario]
        v = len(self.vocabulario)
        total_docs = sum(self.docs_por_classe[c] for c in candidatas)
        logs = {}
        for c in candidatas:
            lp = math.log(self.docs_por_classe[c] / total_docs)
            denom = self.total_termos[c] + self.alfa * v
            for f in feats:
                lp += math.log((self.termos_por_classe[c][f] + self.alfa) / denom)
            logs[c] = lp
        maximo = max(logs.values())  # log-sum-exp estável
        exp = {c: math.exp(lp - maximo) for c, lp in logs.items()}
        soma = sum(exp.values())
        return sorted(((c, p / soma) for c, p in exp.items()), key=lambda x: -x[1])


class MemoriaEstabelecimentos:
    """O casal sempre põe "ifood" em Delivery? Então o próximo "ifood" também vai."""

    def __init__(self, exemplos: Iterable[Exemplo]):
        self.contagem: dict[str, Counter[int]] = defaultdict(Counter)
        for e in exemplos:
            self.contagem[e.estabelecimento][e.categoria_id] += 1

    def sugerir(self, estabelecimento: str, classes: set[int] | None = None) -> tuple[int, float, int] | None:
        votos = {c: n for c, n in self.contagem.get(estabelecimento, {}).items() if classes is None or c in classes}
        total = sum(votos.values())
        if total < 2:
            return None
        categoria, n = max(votos.items(), key=lambda x: x[1])
        proporcao = n / total
        if proporcao < 0.8:
            return None
        suporte = min(1.0, 0.85 + 0.05 * (total - 2))  # 2 vezes → 0,85; 5+ vezes → 1,0
        return categoria, round(min(0.99, proporcao * suporte), 4), total


Regra = Callable[[str, str], tuple[int, str] | None]  # (descrição, estabelecimento) → (categoria, nome da regra)


class Categorizador:
    def __init__(self, exemplos: list[Exemplo], nomes: dict[int, str], regras: Regra | None = None):
        self.nomes = nomes
        self.regras = regras
        self.memoria = MemoriaEstabelecimentos(exemplos)
        self.modelo = NaiveBayes().treinar(exemplos)

    def sugerir(self, descricao: str, estabelecimento: str, classes: set[int]) -> Sugestao:
        if self.regras:
            achou = self.regras(descricao, estabelecimento)
            if achou and achou[0] in classes:
                return Sugestao(achou[0], 1.0, "regra", f"Regra “{achou[1]}”")
        lembrado = self.memoria.sugerir(estabelecimento, classes)
        if lembrado:
            categoria, conf, vezes = lembrado
            return Sugestao(categoria, conf, "memoria", f"“{estabelecimento}” já foi {self.nomes.get(categoria, '?')} {vezes} vezes")
        previsto = self.modelo.prever(descricao, estabelecimento, classes)
        if previsto and self.modelo.n_exemplos > 0:
            categoria, prob = previsto[0]
            alternativas = tuple(c for c, _ in previsto[1:3])
            conhecido = f"@{estabelecimento}" in self.modelo.vocabulario
            # Calibração (medida em scripts/avaliar_categorizacao.py): para estabelecimento nunca visto o
            # modelo só sugere. Termos em comum ("clinica") enganam; errar sozinho é pior que pedir revisão.
            if not conhecido or self.modelo.n_exemplos < MIN_EXEMPLOS_MODELO:
                prob = min(prob, LIMIAR_AUTOMATICO - 0.01)
            motivo = "Parecido com" if conhecido else "Estabelecimento novo; parecido com"
            return Sugestao(categoria, round(prob, 4), "modelo", f"{motivo} lançamentos de {self.nomes.get(categoria, '?')}", alternativas)
        return Sugestao(None, 0.0, "nenhuma", "Sem histórico parecido")
