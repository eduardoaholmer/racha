"""Base de conhecimento do app com busca BM25 (Okapi), implementada à mão."""
import math
import re
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from app.assistente.texto import normalizar, tokens

ARQUIVO = Path(__file__).with_name("base_conhecimento.md")
K1, B = 1.5, 0.75


@dataclass(frozen=True)
class Artigo:
    titulo: str
    texto: str


@dataclass(frozen=True)
class Achado:
    artigo: Artigo
    pontuacao: float


TAMANHO_RADICAL = 5


def radical(palavra: str) -> str:
    """Truncamento em 5 letras (stemming por prefixo), só na busca de artigos, onde alcance importa.

    Mais previsível que remover sufixos: "convido", "convidar" e "convite" → "convi"; "importo",
    "importar" e "importacao" → "impor". Testamos remoção de sufixos antes: "convido" virava "conv"
    e "convidar" virava "convid", e eles deixavam de casar.
    """
    return palavra[:TAMANHO_RADICAL]


def _termos(texto: str) -> list[str]:
    # Tokens canônicos + radicais das palavras cruas: "convido" encontra "Convidar", "importo" encontra "Importar".
    return tokens(texto) + [radical(w) for w in normalizar(texto).split() if len(w) > 3]


class Bm25:
    def __init__(self, artigos: list[Artigo]):
        self.artigos = artigos
        # Título pesa em dobro: "Importar extrato do banco" é a melhor descrição do artigo.
        self.docs = [Counter(_termos(a.titulo) * 2 + _termos(a.texto)) for a in artigos]
        self.tamanhos = [sum(d.values()) for d in self.docs]
        self.media = sum(self.tamanhos) / len(self.docs)
        df = Counter(t for d in self.docs for t in d)
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}

    def buscar(self, consulta: str, k: int = 2) -> list[Achado]:
        termos = set(_termos(consulta))
        notas = []
        for artigo, doc, tamanho in zip(self.artigos, self.docs, self.tamanhos, strict=True):
            nota = 0.0
            for t in termos:
                f = doc.get(t, 0)
                if f:
                    nota += self.idf[t] * f * (K1 + 1) / (f + K1 * (1 - B + B * tamanho / self.media))
            notas.append(Achado(artigo, round(nota, 3)))
        return sorted((a for a in notas if a.pontuacao > 0), key=lambda a: -a.pontuacao)[:k]


def _carregar() -> list[Artigo]:
    blocos = re.split(r"^## ", ARQUIVO.read_text(encoding="utf-8"), flags=re.MULTILINE)
    artigos = []
    for bloco in blocos:
        if not bloco.strip():
            continue
        titulo, _, texto = bloco.partition("\n")
        artigos.append(Artigo(titulo.strip(), texto.strip()))
    return artigos


@lru_cache(maxsize=1)
def base() -> Bm25:
    return Bm25(_carregar())
