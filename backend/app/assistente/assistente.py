"""Orquestra: entidades → intenção → (consulta | base de conhecimento | esclarecimento | fallback)."""
import re
from collections import Counter
from dataclasses import asdict, dataclass, field
from datetime import date

from sqlalchemy.orm import Session

from app.assistente.conhecimento import base
from app.assistente.consultas import CONSULTAS, Quem
from app.assistente.entidades import CASA, PARCEIRO, Alvo, Catalogo, Entidades, Periodo, extrair
from app.assistente.intencoes import CLASSIFICADOR, LIMIAR, Classificacao
from app.assistente.texto import normalizar, sem_acento, tokens
from app.core.tipos import obrigatorio
from app.crud.escopo import Escopo, filtro_visivel
from app.models.categoria import Categoria
from app.models.transacao import Transacao
from app.models.usuario import Usuario

ROTULOS = {
    "gasto_total": "quanto foi gasto", "gastos_por_categoria": "gastos por categoria", "maiores_gastos": "maiores gastos",
    "receita_total": "quanto entrou", "saldo_previsto": "saldo previsto", "contas_a_pagar": "contas a pagar",
    "divisao": "divisão da casa", "fatura": "fatura do cartão", "comparar_meses": "comparação com o mês anterior",
    "assinaturas": "assinaturas", "orcamento": "orçamentos", "reserva": "reserva", "ajuda": "ajuda sobre o app", "saudacao": "saudação",
}
MIN_BM25 = 3.0  # abaixo disso o artigo "parecido" costuma não responder a pergunta
SUGESTOES_INICIAIS = [
    "Quanto gastamos com mercado este mês?", "O que ainda falta pagar?", "Quem pagou mais da casa?",
    "Quanto vai sobrar?", "Quais foram os maiores gastos?", "Como importo o extrato?",
]


@dataclass
class RespostaAssistente:
    texto: str
    intencao: str | None
    confianca: float
    origem: str  # consulta | contexto | conhecimento | esclarecimento | padrao_entidade | fallback | saudacao
    entendi: str = ""
    dados: list[dict] = field(default_factory=list)
    opcoes: list[dict] = field(default_factory=list)
    sugestoes: list[str] = field(default_factory=list)
    contexto: dict | None = None


def montar_catalogo(db: Session, escopo: Escopo, nome_parceiro: str | None) -> Catalogo:
    categorias = [(c.id, c.nome, c.tipo.value) for c in db.query(Categoria).filter(filtro_visivel(Categoria, escopo))]
    freq = Counter(
        e for (e,) in db.query(Transacao.estabelecimento).filter(filtro_visivel(Transacao, escopo), Transacao.estabelecimento.isnot(None)).limit(5000)
    )
    estabs = [e for e, _ in freq.most_common(300) if len(e) >= 3]
    primeiro = sem_acento(nome_parceiro.split()[0]).lower() if nome_parceiro else None
    return Catalogo(categorias, estabs, primeiro)


# Pistas de alta precisão (palavra → intenção). Somadas ao cosseno; não decidem sozinhas.
_PISTAS_PALAVRA = {"comparar": "comparar_meses", "orcamento": "orcamento", "reserva": "reserva", "dever": "divisao",
                   "dividir": "divisao", "fatura": "fatura", "assinatura": "assinaturas", "vencer": "contas_a_pagar"}
_ONDE_MAIS = re.compile(r"\b(onde|com o que|em que|pra onde|qual categoria|que categoria)\b.*\bmais\b|\bpor categoria\b|\bdistribui")
_COMPARA = re.compile(
    r"\bmais (caro |cara )?(que|do que)\b|\bmenos (que|do que)\b|\bem relacao\b|\bcomparad"
    r"|\bque (n?o |em )?(mes )?(passado|anterior)\b|\bque em (janeiro|fevereiro|marco|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro)\b"
)
_POSSO_GASTAR = re.compile(r"\bposso gastar\b|\bainda (cabe|posso)\b|\bfalta pro (limite|teto)\b")


def _pistas(texto: str, ents: Entidades) -> dict[str, float]:
    t = normalizar(texto)
    ts = set(tokens(texto))
    pistas: dict[str, float] = {}
    for palavra, intencao in _PISTAS_PALAVRA.items():
        if palavra in ts:
            pistas[intencao] = pistas.get(intencao, 0.0) + 0.12
    if _ONDE_MAIS.search(t):
        pistas["gastos_por_categoria"] = pistas.get("gastos_por_categoria", 0.0) + 0.18
    if _COMPARA.search(t):
        pistas["comparar_meses"] = pistas.get("comparar_meses", 0.0) + 0.18
    if _POSSO_GASTAR.search(t):
        pistas["orcamento"] = pistas.get("orcamento", 0.0) + 0.18
    if ents.alvo and not pistas:
        pistas["gasto_total"] = 0.12
    if ents.tipo == "RECEITA":
        pistas["receita_total"] = pistas.get("receita_total", 0.0) + 0.2
    if ents.limite or ents.valor_min:
        pistas["maiores_gastos"] = pistas.get("maiores_gastos", 0.0) + 0.15
    return pistas


def _mascara(ents: Entidades, catalogo: Catalogo) -> frozenset[str]:
    """Palavras que já viraram entidade não votam na intenção ("streaming" é categoria, não "assinaturas")."""
    palavras_ = set()
    if ents.alvo:
        palavras_ |= set(normalizar(ents.alvo.nome).split())
    if catalogo.nome_parceiro:
        palavras_.add(catalogo.nome_parceiro)
    if ents.pessoa:  # "da casa", "ela", "meu" dizem DE QUEM, não O QUÊ
        palavras_ |= PARCEIRO | CASA | {"gente"}
    return frozenset(palavras_)


@dataclass(frozen=True)
class Decisao:
    intencao: str | None
    origem: str  # consulta | conhecimento | esclarecimento | padrao_entidade | fallback | saudacao
    confianca: float


def decidir(pergunta: str, ents: Entidades, cls: Classificacao) -> Decisao:
    """Regra única de decisão: usada pelo assistente E pela avaliação, para medir o caminho real."""
    if cls.intencao == "saudacao" and cls.confiavel:
        return Decisao("saudacao", "saudacao", cls.confianca)
    if cls.confiavel and cls.intencao != "ajuda":
        return Decisao(cls.intencao, "consulta", cls.confianca)
    if cls.ambigua and cls.intencao in CONSULTAS and cls.segunda in CONSULTAS:
        return Decisao(None, "esclarecimento", cls.confianca)
    achados = base().buscar(pergunta)
    if achados and achados[0].pontuacao >= MIN_BM25:
        return Decisao("ajuda", "conhecimento", cls.confianca)
    if cls.intencao in CONSULTAS and cls.confianca >= LIMIAR * 0.8 and (ents.alvo or ents.periodo.explicito):
        return Decisao(cls.intencao, "consulta", cls.confianca)
    if ents.alvo:
        # Só a entidade e nenhuma outra pista ("quanto foi de uber em outubro"): o pedido mais comum é o total gasto.
        return Decisao("gasto_total", "padrao_entidade", 0.5)
    return Decisao(None, "fallback", cls.confianca)


def _descrever(intencao: str, ents: Entidades) -> str:
    partes = [ROTULOS.get(intencao, intencao)]
    if ents.alvo:
        partes.append(f"{ {'categoria': 'categoria', 'papel': 'tudo marcado como', 'estabelecimento': 'estabelecimento'}[ents.alvo.tipo]} {ents.alvo.nome}")
    if ents.pessoa and intencao not in ("divisao", "saldo_previsto"):
        partes.append({"eu": "só o que você pagou", "parceiro": "o que a outra pessoa pagou", "casa": "só a casa"}[ents.pessoa])
    if intencao not in ("assinaturas", "reserva"):
        partes.append(ents.periodo.rotulo + ("" if ents.periodo.explicito else " (assumi o mês atual)"))
    if ents.valor_min:
        partes.append(f"acima de R$ {ents.valor_min}")
    return " · ".join(partes)


def _contexto(intencao: str, ents: Entidades) -> dict:
    return {
        "intencao": intencao,
        "alvo": asdict(ents.alvo) if ents.alvo else None,
        "pessoa": ents.pessoa,
        "periodo": {"inicio": ents.periodo.inicio.isoformat(), "fim": ents.periodo.fim.isoformat(), "rotulo": ents.periodo.rotulo},
    }


def _eh_continuacao(texto: str, ents: Entidades) -> bool:
    t = normalizar(texto)
    curta = len(tokens(texto)) <= 3
    return (t.startswith("e ") or curta) and bool(ents.periodo.explicito or ents.alvo or ents.pessoa)


def _mesclar(ents: Entidades, ctx: dict) -> Entidades:
    p = ctx.get("periodo")
    periodo = ents.periodo if ents.periodo.explicito or not p else Periodo(date.fromisoformat(p["inicio"]), date.fromisoformat(p["fim"]), p["rotulo"])
    alvo = ents.alvo or (Alvo(**ctx["alvo"]) if ctx.get("alvo") else None)
    return ents.com(periodo=periodo, alvo=alvo, pessoa=ents.pessoa or ctx.get("pessoa"))


def _executar(db, quem: Quem, intencao: str, ents: Entidades, confianca: float, origem: str) -> RespostaAssistente:
    r = CONSULTAS[intencao](db, quem, ents)
    return RespostaAssistente(r.texto, intencao, confianca, origem, _descrever(intencao, ents), r.dados, [], r.sugestoes, _contexto(intencao, ents))


def _conhecimento(pergunta: str, confianca: float) -> RespostaAssistente:
    achados = base().buscar(pergunta)
    artigo = achados[0].artigo
    extras = [a.artigo.titulo for a in achados[1:]]
    return RespostaAssistente(artigo.texto.replace("**", ""), "ajuda", confianca, "conhecimento", f"ajuda sobre o app · {artigo.titulo}", sugestoes=extras)


def responder(
    db: Session, usuario: Usuario, escopo: Escopo, pergunta: str, contexto: dict | None = None,
    forcar_intencao: str | None = None, hoje: date | None = None,
) -> RespostaAssistente:
    hoje = hoje or date.today()
    parceiro = obrigatorio(db.get(Usuario, escopo.parceiro_id), "parceiro").nome if escopo.parceiro_id else None
    quem = Quem(usuario, escopo, parceiro.split()[0] if parceiro else None)
    catalogo = montar_catalogo(db, escopo, parceiro)
    ents = extrair(pergunta, catalogo, hoje)

    if forcar_intencao in CONSULTAS:  # a pessoa escolheu uma das opções do esclarecimento
        return _executar(db, quem, forcar_intencao, ents, 1.0, "consulta")

    cls = CLASSIFICADOR.classificar(pergunta, _pistas(pergunta, ents), _mascara(ents, catalogo))

    if contexto and contexto.get("intencao") in CONSULTAS and _eh_continuacao(pergunta, ents) and (not cls.confiavel or cls.confianca < 0.45):
        return _executar(db, quem, contexto["intencao"], _mesclar(ents, contexto), 0.8, "contexto")

    decisao = decidir(pergunta, ents, cls)
    if decisao.origem == "saudacao":
        nome = usuario.nome.split()[0]
        return RespostaAssistente(f"Oi, {nome}! Pergunte sobre os gastos de vocês ou sobre como usar o Racha.", "saudacao",
                                  cls.confianca, "saudacao", sugestoes=SUGESTOES_INICIAIS)
    if decisao.origem == "esclarecimento":
        opcoes = [{"intencao": i, "rotulo": ROTULOS[i].capitalize()} for i in (cls.intencao, cls.segunda) if i]
        return RespostaAssistente("Fiquei em dúvida entre duas coisas. Qual delas você quer saber?", None, cls.confianca, "esclarecimento",
                                  opcoes=opcoes, contexto=_contexto(cls.intencao, ents))
    if decisao.origem == "conhecimento":
        return _conhecimento(pergunta, cls.confianca)
    if decisao.origem == "fallback":
        return RespostaAssistente(
            "Não entendi essa. Eu respondo sobre gastos, contas a pagar, divisão da casa, fatura, orçamentos, reserva e como usar o app. Tente uma destas:",
            None, cls.confianca, "fallback", sugestoes=SUGESTOES_INICIAIS,
        )
    return _executar(db, quem, obrigatorio(decisao.intencao, "intenção"), ents, decisao.confianca, decisao.origem)
