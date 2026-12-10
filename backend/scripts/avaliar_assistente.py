"""Mede o assistente numa base de perguntas escritas à mão, diferentes das frases de treino.

Uso: docker compose exec backend python -m scripts.avaliar_assistente [--erros]

Avalia sem banco: intenção (classificador + pistas + regra de "ajuda" via base de conhecimento),
alvo (categoria/estabelecimento) e período, com um catálogo fixo e "hoje" = 10/12/2026.
"""
import csv
import sys
from datetime import date
from pathlib import Path

from app.assistente.assistente import _mascara, _pistas, decidir
from app.assistente.entidades import Catalogo, extrair
from app.assistente.intencoes import CLASSIFICADOR

FIXTURES = Path(__file__).resolve().parent.parent / "tests" / "fixtures"
BASES = {
    "desenvolvimento": FIXTURES / "assistente_avaliacao.csv",  # usada na análise de erros
    "reservada": FIXTURES / "assistente_reservada.csv",  # escrita antes da 1ª rodada; erros vistos depois dela
    "cega": FIXTURES / "assistente_cega.csv",  # escrita antes da 2ª rodada; só medida, nunca analisada
}
HOJE = date(2026, 12, 10)
CATALOGO = Catalogo(
    categorias=[(1, "Mercado", "DESPESA"), (2, "Delivery", "DESPESA"), (3, "Transporte", "DESPESA"), (4, "Moradia", "DESPESA"),
                (5, "Lazer", "DESPESA"), (6, "Farmácia", "DESPESA"), (7, "Streaming", "DESPESA"), (8, "Salário", "RECEITA")],
    estabelecimentos=["uber", "ifood", "netflix", "spotify"],
    nome_parceiro="gabriela",
)


def prever(pergunta: str):
    ents = extrair(pergunta, CATALOGO, HOJE)
    cls = CLASSIFICADOR.classificar(pergunta, _pistas(pergunta, ents), _mascara(ents, CATALOGO))
    decisao = decidir(pergunta, ents, cls)  # o mesmo caminho que o assistente usa em produção
    return decisao, ents, cls


def avaliar(mostrar_erros: bool = False, base_nome: str = "desenvolvimento") -> dict:
    linhas = list(csv.DictReader(BASES[base_nome].open(encoding="utf-8"), delimiter=";"))
    acertos_int = acertos_alvo = acertos_periodo = com_alvo = com_periodo = esclarecimentos = 0
    erros = []
    for linha in linhas:
        decisao, ents, cls = prever(linha["pergunta"])
        if decisao.intencao == linha["intencao"]:
            acertos_int += 1
        elif decisao.origem == "esclarecimento":
            esclarecimentos += 1  # não chutou: perguntou. Conta como não-acerto, reportado à parte.
            erros.append((linha["pergunta"], linha["intencao"], "(pediu esclarecimento)", cls.confianca))
        else:
            erros.append((linha["pergunta"], linha["intencao"], decisao.intencao or decisao.origem, cls.confianca))
        if linha["alvo"]:
            com_alvo += 1
            acertos_alvo += bool(ents.alvo) and ents.alvo.nome == linha["alvo"]
        if linha["periodo"]:
            com_periodo += 1
            acertos_periodo += ents.periodo.rotulo == linha["periodo"]
    resultado = {
        "perguntas": len(linhas),
        "acuracia_intencao": acertos_int / len(linhas),
        "acuracia_alvo": acertos_alvo / com_alvo if com_alvo else 1.0,
        "acuracia_periodo": acertos_periodo / com_periodo if com_periodo else 1.0,
        "com_alvo": com_alvo, "com_periodo": com_periodo, "erros": erros, "esclarecimentos": esclarecimentos,
        "erradas": len(linhas) - acertos_int - esclarecimentos,
    }
    if mostrar_erros:
        for p, esperado, obtido, conf in erros:
            print(f"  ✗ {p!r}: esperado {esperado}, obtido {obtido} ({conf:.2f})")
    return resultado


def main() -> None:
    for nome in BASES:
        print(f"\nBase {nome}:")
        imprimir(avaliar("--erros" in sys.argv, nome))


def imprimir(r: dict) -> None:
    print(f"Perguntas: {r['perguntas']} (hoje fixo em {HOJE:%d/%m/%Y})")
    print(f"  intenção correta:   {r['acuracia_intencao']:.1%}  (erradas: {r['erradas']}, pediu esclarecimento: {r['esclarecimentos']})")
    print(f"  categoria/estab.:   {r['acuracia_alvo']:.1%}  ({r['com_alvo']} perguntas com alvo)")
    print(f"  período:            {r['acuracia_periodo']:.1%}  ({r['com_periodo']} perguntas com período)")


if __name__ == "__main__":
    main()
