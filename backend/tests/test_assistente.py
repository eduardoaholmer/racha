"""Assistente em português: entidades e decisão (puros), base de conhecimento, API e piso de acurácia."""
from datetime import date

import pytest

from app.assistente.conhecimento import base
from app.assistente.consultas import CONSULTAS
from app.assistente.entidades import Catalogo, extrair, extrair_alvo, extrair_periodo, extrair_pessoa
from app.assistente.texto import levenshtein, tokens
from scripts.avaliar_assistente import avaliar
from tests.conftest import juntar_no_lar, nova_categoria, nova_transacao, novo_usuario

HOJE = date(2026, 12, 10)  # quinta-feira
CAT = Catalogo([(1, "Mercado", "DESPESA"), (2, "Reserva da casa", "DESPESA"), (3, "Farmácia", "DESPESA")], ["uber", "posto shell"], "gabriela")


@pytest.mark.parametrize("texto,rotulo,inicio,fim", [
    ("quanto gastei em novembro", "novembro de 2026", date(2026, 11, 1), date(2026, 11, 30)),
    ("e em fevereiro?", "fevereiro de 2026", date(2026, 2, 1), date(2026, 2, 28)),  # sem ano: o mais recente que já começou
    ("gastos de março a maio", "março a maio", date(2026, 3, 1), date(2026, 5, 31)),
    ("nos últimos 3 meses", "últimos 3 meses", date(2026, 10, 1), date(2026, 12, 31)),
    ("últimos dois meses", "últimos 2 meses", date(2026, 11, 1), date(2026, 12, 31)),
    ("semana passada", "semana passada", date(2026, 11, 30), date(2026, 12, 6)),
    ("o que vence amanhã", "amanhã", date(2026, 12, 11), date(2026, 12, 11)),
    ("gastos de 05/11", "05/11/2026", date(2026, 11, 5), date(2026, 11, 5)),
    ("mês que vem", "janeiro de 2027", date(2027, 1, 1), date(2027, 1, 31)),
    ("gastos em dez de 2025", "dezembro de 2025", date(2025, 12, 1), date(2025, 12, 31)),
])
def test_periodos(texto, rotulo, inicio, fim):
    p = extrair_periodo(texto, HOJE)
    assert (p.rotulo, p.inicio, p.fim) == (rotulo, inicio, fim)


def test_palavras_ambiguas_nao_viram_mes():
    assert extrair_periodo("quanto foi o mais caro", HOJE) is None  # "mar" dentro de frase comum
    assert extrair_periodo("quero saber o total", HOJE) is None
    assert extrair("quanto gastei", CAT, HOJE).periodo.explicito is False  # assume o mês atual, e avisa


def test_alvo_com_erro_de_digitacao_plural_e_estabelecimento():
    assert extrair_alvo("quanto foi o mercdo", CAT).nome == "Mercado"
    assert extrair_alvo("gastei na farmacia", CAT).nome == "Farmácia"
    assert extrair_alvo("quanto pus na reserva da casa", CAT).nome == "Reserva da casa"  # nome composto vence
    assert extrair_alvo("abasteci no posto shell", CAT).nome == "posto shell"
    assert extrair_alvo("quanto gastei", CAT) is None
    papel = extrair_alvo("quanto gastamos com moradia", CAT)  # não há categoria "Moradia" no catálogo
    assert (papel.tipo, papel.nome) == ("papel", "moradia")
    assert levenshtein("mercdo", "mercado") == 1 and levenshtein("abc", "xyzw", 1) > 1


def test_pessoa():
    assert extrair_pessoa("quanto a gabriela gastou", CAT) == "parceiro"
    assert extrair_pessoa("quanto minha esposa pagou", CAT) == "parceiro"  # "minha" não vira "eu"
    assert extrair_pessoa("gastos da casa", CAT) == "casa"
    assert extrair_pessoa("quanto eu gastei", CAT) == "eu"


def test_normalizacao_reduz_variacoes():
    assert tokens("Quanto GASTAMOS com mercado?") == tokens("quanto gastei com mercado") == ["gastar", "com", "mercado"]


def test_base_de_conhecimento_bm25():
    [primeiro, *_] = base().buscar("como importo o arquivo do banco")
    assert primeiro.artigo.titulo == "Importar extrato do banco"
    assert base().buscar("xyzzy") == []


def test_piso_de_acuracia():
    """Pega regressões: os números completos ficam em docs/TESTING.md."""
    assert avaliar(base_nome="desenvolvimento")["acuracia_intencao"] >= 0.88
    assert avaliar(base_nome="cega")["acuracia_intencao"] >= 0.80
    assert avaliar(base_nome="reservada")["acuracia_alvo"] == 1.0


# ---------- API com dados ----------

def _casal(client, db):
    a = novo_usuario(client, "Eduardo", "edu@as.dev")
    b = novo_usuario(client, "Gabriela Exemplo", "gabi@as.dev")
    juntar_no_lar(db, a["id"], b["id"])
    mercado = nova_categoria(client, a, "Mercado", da_casa=True)
    lazer = nova_categoria(client, a, "Lazer")
    hoje = date.today()
    nova_transacao(client, a, mercado, descricao="Supermercado", valor="300.00", data=hoje.isoformat(), da_casa=True)
    nova_transacao(client, b, mercado, descricao="Feira", valor="100.00", data=hoje.isoformat(), da_casa=True, pago_por=b["id"])
    nova_transacao(client, a, lazer, descricao="Cinema", valor="80.00", data=hoje.isoformat())
    return a, b


def perguntar(client, u, texto, **extra):
    r = client.post("/assistente", json={"pergunta": texto, **extra}, headers=u["headers"])
    assert r.status_code == 200, r.text
    return r.json()


def test_responde_com_dados_reais_e_explica_o_que_entendeu(client, db):
    a, _ = _casal(client, db)
    r = perguntar(client, a, "quanto gastamos com mercado este mês?")
    assert r["intencao"] == "gasto_total" and "R$ 400,00" in r["texto"]
    assert "categoria Mercado" in r["entendi"]
    r = perguntar(client, a, "quem pagou mais da casa?")
    assert r["intencao"] == "divisao" and "Gabriela te devolve R$ 100,00" in r["texto"]
    r = perguntar(client, a, "com o que mais gastamos esse mês")
    assert r["intencao"] == "gastos_por_categoria" and r["dados"][0]["rotulo"] == "Mercado"


def test_continuacao_e_privacidade(client, db):
    a, b = _casal(client, db)
    primeira = perguntar(client, a, "quanto gastei com lazer este mês")
    seguinte = perguntar(client, a, "e no mês passado?", contexto=primeira["contexto"])
    assert seguinte["origem"] == "contexto" and seguinte["intencao"] == "gasto_total"
    assert "Lazer" in seguinte["entendi"] and "R$" not in seguinte["texto"].split("gastos")[0] or "Não encontrei" in seguinte["texto"]
    # Lazer é categoria pessoal do Eduardo: a Gabriela não a enxerga nem pelo assistente.
    dela = perguntar(client, b, "quanto gastamos com lazer este mês")
    assert "Lazer" not in dela["entendi"] and "80,00" not in dela["texto"]


@pytest.mark.parametrize("intencao", sorted(CONSULTAS))
@pytest.mark.parametrize("pergunta", ["este mês", "nos últimos 3 meses", "mercado em novembro", "top 3 da gabriela"])
def test_toda_intencao_responde_sem_erro(client, db, intencao, pergunta):
    """Cada consulta roda com dados reais e entidades variadas (período longo, alvo, pessoa, limite)."""
    a, _ = _casal(client, db)
    r = perguntar(client, a, pergunta, intencao=intencao)
    assert r["intencao"] == intencao and r["texto"]
    assert all({"rotulo", "valor"} <= d.keys() for d in r["dados"])


def test_ajuda_fallback_e_escolha_de_esclarecimento(client, db):
    a, _ = _casal(client, db)
    ajuda = perguntar(client, a, "como convido minha esposa?")
    assert ajuda["origem"] == "conhecimento" and "convite" in ajuda["texto"].lower()
    nada = perguntar(client, a, "qual a capital da frança")
    assert nada["origem"] == "fallback" and nada["sugestoes"]
    escolhida = perguntar(client, a, "e aí, como tá?", intencao="saldo_previsto")
    assert escolhida["intencao"] == "saldo_previsto"
    assert client.post("/assistente", json={"pergunta": "x" * 301}, headers=a["headers"]).status_code == 422
