"""Motor de regras (puro) e automações pela API: importação, sugestões, orçamentos, fechamento, assinaturas."""
from datetime import UTC, date, datetime
from decimal import Decimal as D
from pathlib import Path

import pytest

from app.automacoes.motor import Acao, Condicao, Fato, Regra, aplicar, validar_acao, validar_condicao
from app.automacoes.servico import verificar_orcamentos
from app.models import ExecucaoAutomacao, Lembrete, Transacao
from tests.conftest import juntar_no_lar, nova_categoria, nova_transacao, novo_usuario

FIXTURES = Path(__file__).parent / "fixtures"


def regra(id_, condicoes, acoes, prioridade=0):
    return Regra(id_, f"r{id_}", prioridade, tuple(Condicao(*c) for c in condicoes), tuple(Acao(*a) for a in acoes))


# ---------- motor ----------

def test_regras_compativeis_se_somam_e_prioridade_decide_conflito():
    fato = Fato("UBER *TRIP", "uber", D("120.00"), "DESPESA")
    regras = [
        regra(1, [("estabelecimento", "igual", "uber")], [("definir_categoria", 10)]),
        regra(2, [("valor", "maior_que", "100")], [("marcar_casa", True), ("definir_categoria", 99)]),
        regra(3, [("descricao", "contem", "trip")], [("definir_categoria", 20)], prioridade=5),
    ]
    r = aplicar(regras, fato)
    assert (r.categoria_id, r.da_casa) == (20, True)  # prioridade 5 vence a categoria; a regra 2 soma o "da casa"
    assert [nome for _, nome in r.regras] == ["r3", "r2"]  # a regra 1 não contribuiu com nada novo


def test_condicoes_sem_acento_e_faixa_de_valor():
    fato = Fato("Farmácia São João", "farmacia sao", D("50"), "DESPESA")
    assert aplicar([regra(1, [("descricao", "comeca_com", "FARMACIA")], [("ignorar", None)])], fato).ignorar
    entre = regra(2, [("valor", "entre", ["40", "60"]), ("tipo", "igual", "despesa")], [("renomear", "Remédios")])
    assert aplicar([entre], fato).descricao == "Remédios"
    assert not aplicar([entre], Fato("x", "x", D("70"), "DESPESA")).algo


@pytest.mark.parametrize("condicao", [
    Condicao("descricao", "regex", ".*"), Condicao("valor", "contem", "10"), Condicao("valor", "maior_que", "dez"),
    Condicao("valor", "entre", ["1"]), Condicao("descricao", "contem", "  "),
])
def test_condicoes_invalidas(condicao):
    with pytest.raises(ValueError):
        validar_condicao(condicao)


def test_acoes_invalidas():
    for acao in (Acao("apagar_tudo"), Acao("definir_categoria", "abc"), Acao("renomear", "x")):
        with pytest.raises(ValueError):
            validar_acao(acao)


# ---------- API ----------

def test_regra_na_importacao_categoriza_marca_casa_e_ignora(client, db):
    a = novo_usuario(client, "Ana", "ana@au.dev")
    b = novo_usuario(client, "Bia", "bia@au.dev")
    juntar_no_lar(db, a["id"], b["id"])
    transporte = nova_categoria(client, a, "Transporte")
    mercado = nova_categoria(client, a, "Mercado", da_casa=True)
    regras = [
        {"nome": "Uber é transporte", "condicoes": [{"campo": "estabelecimento", "operador": "igual", "valor": "uber"}], "acoes": [{"tipo": "definir_categoria", "valor": transporte}]},
        {"nome": "Supermercado é da casa", "condicoes": [{"campo": "descricao", "operador": "contem", "valor": "supermercado"}],
         "acoes": [{"tipo": "definir_categoria", "valor": mercado}, {"tipo": "marcar_casa", "valor": True}, {"tipo": "definir_pago_por", "valor": b["id"]}]},
        {"nome": "Netflix não importa", "condicoes": [{"campo": "estabelecimento", "operador": "igual", "valor": "netflix"}], "acoes": [{"tipo": "ignorar"}]},
    ]
    for corpo in regras:
        assert client.post("/regras", json=corpo, headers=a["headers"]).status_code == 201
    lote = client.post("/importacoes", files={"arquivo": ("n.csv", (FIXTURES / "nubank_conta_dez.csv").read_bytes())}, headers=a["headers"]).json()
    itens = client.get(f"/importacoes/{lote['id']}", headers=a["headers"]).json()["itens"]
    por_desc = {}
    for i in itens:
        por_desc.setdefault(i["descricao_original"], []).append(i)
    ubers = por_desc["Compra no débito - UBER *TRIP"]
    assert [(u["status"], u["origem_sugestao"]) for u in ubers] == [("lancado", "regra")] * 2
    assert "Uber é transporte" in ubers[0]["motivo"]
    netflix = por_desc["Compra no débito - NETFLIX.COM"][0]
    assert netflix["status"] == "ignorado" and "Netflix não importa" in netflix["motivo"]
    mercado_t = db.get(Transacao, por_desc["Compra no débito - SUPERMERCADO BOM PRECO"][0]["transacao_id"])
    assert mercado_t.lar_id is not None and mercado_t.pago_por == b["id"]
    contagem = {r["nome"]: r["execucoes"] for r in client.get("/regras", headers=a["headers"]).json()}
    assert contagem == {"Uber é transporte": 2, "Supermercado é da casa": 1, "Netflix não importa": 1}


def test_validacao_de_regra(client):
    a = novo_usuario(client, "Ana", "ana2@au.dev")
    b = novo_usuario(client, "Bia", "bia2@au.dev")
    alheia = nova_categoria(client, b, "Dela")
    base = {"nome": "x1", "condicoes": [{"campo": "descricao", "operador": "contem", "valor": "a"}]}
    assert client.post("/regras", json={**base, "acoes": [{"tipo": "apagar"}]}, headers=a["headers"]).status_code == 422
    assert client.post("/regras", json={**base, "condicoes": [{"campo": "valor", "operador": "regex", "valor": "1"}], "acoes": [{"tipo": "ignorar"}]}, headers=a["headers"]).status_code == 422
    assert client.post("/regras", json={**base, "acoes": [{"tipo": "definir_categoria", "valor": alheia}]}, headers=a["headers"]).status_code == 400


def test_sugestao_aceitar_aplicar_e_dispensar(client):
    a = novo_usuario(client, "Ana", "ana3@au.dev")
    padaria = nova_categoria(client, a, "Padaria")
    outra = nova_categoria(client, a, "Outros")
    for dia in (1, 2, 3):
        nova_transacao(client, a, padaria, descricao="PAG*PadariaCentral", data=f"2026-12-0{dia}")
    for dia in (1, 2, 3):
        nova_transacao(client, a, outra, descricao="LOJA ALEATORIA", data=f"2026-11-0{dia}")
    sugestoes = client.get("/regras/sugestoes", headers=a["headers"]).json()
    assert {(s["estabelecimento"], s["ocorrencias"]) for s in sugestoes} == {("padariacentral", 3), ("aleatoria", 3)}
    alvo = next(s for s in sugestoes if s["estabelecimento"] == "padariacentral")
    r = client.post("/regras/sugestoes/aceitar", json={"estabelecimento": alvo["estabelecimento"], "categoria_id": padaria}, headers=a["headers"])
    assert r.status_code == 201 and r.json()["criada_por"] == "sugestao"
    restante = client.get("/regras/sugestoes", headers=a["headers"]).json()
    assert "padariacentral" not in {s["estabelecimento"] for s in restante}
    for s in restante:
        client.post("/regras/sugestoes/dispensar", json={"estabelecimento": s["estabelecimento"]}, headers=a["headers"])
    assert client.get("/regras/sugestoes", headers=a["headers"]).json() == []
    # Aplicar uma regra nova às transações antigas
    nova = client.post("/regras", json={"nome": "Loja é padaria", "condicoes": [{"campo": "descricao", "operador": "contem", "valor": "loja"}],
                                        "acoes": [{"tipo": "definir_categoria", "valor": padaria}]}, headers=a["headers"]).json()
    assert client.post(f"/regras/{nova['id']}/aplicar", headers=a["headers"]).json() == {"alteradas": 3}


def test_orcamento_alerta_uma_vez_por_limiar(client, db):
    a = novo_usuario(client, "Ana", "ana4@au.dev")
    lazer = nova_categoria(client, a, "Lazer")
    hoje = date.today()
    assert client.post("/orcamentos", json={"categoria_id": lazer, "valor_mensal": "100.00"}, headers=a["headers"]).status_code == 201
    assert client.post("/orcamentos", json={"categoria_id": lazer, "valor_mensal": "50.00"}, headers=a["headers"]).status_code == 409
    nova_transacao(client, a, lazer, valor="85.00", data=hoje.isoformat())
    [orc] = client.get(f"/orcamentos?mes={hoje:%Y-%m}", headers=a["headers"]).json()
    assert (orc["gasto"], orc["pct"], orc["estado"]) == ("85.00", "85.0", "atencao")
    agora = datetime.now(UTC)
    assert verificar_orcamentos(db, agora) == 1
    assert verificar_orcamentos(db, agora) == 0  # mesmo limiar no mesmo mês: nada novo
    nova_transacao(client, a, lazer, valor="20.00", data=hoje.isoformat())
    assert verificar_orcamentos(db, agora) == 1  # cruzou 100%
    assert db.query(Lembrete).filter(Lembrete.ref_tipo == "orcamento").count() == 2


def test_fechamento_idempotente_move_sobra_uma_vez(client, db):
    a = novo_usuario(client, "Ana", "ana5@au.dev")
    salario = nova_categoria(client, a, "Salário", tipo="RECEITA")
    reserva = nova_categoria(client, a, "Reserva", papel="RESERVA")
    nova_transacao(client, a, salario, valor="1000.00", data="2026-11-05")
    check = client.get("/fechamentos/2026-11", headers=a["headers"]).json()
    assert check["sobra"] == "1000.00" and check["fechado_em"] is None
    assert client.post("/fechamentos/2026-11", json={"valor_reserva": "5000.00", "categoria_id": reserva}, headers=a["headers"]).status_code == 400
    r = client.post("/fechamentos/2026-11", json={"valor_reserva": "300.00", "categoria_id": reserva}, headers=a["headers"])
    assert r.status_code == 201 and r.json()["valor_reserva"] == "300.00"
    de_novo = client.post("/fechamentos/2026-11", json={"valor_reserva": "300.00", "categoria_id": reserva}, headers=a["headers"])
    assert de_novo.status_code == 200
    assert db.query(Transacao).filter(Transacao.descricao == "Reserva do fechamento de 11/2026").count() == 1
    assert client.get("/reserva", headers=a["headers"]).json()["pessoal"] == "300.00"
    assert any(e["tipo"] == "fechamento" for e in client.get("/automacoes/historico", headers=a["headers"]).json())


def test_assinatura_vira_conta_fixa(client, db):
    a = novo_usuario(client, "Ana", "ana6@au.dev")
    streaming = nova_categoria(client, a, "Streaming")
    hoje = date.today()
    for meses_atras in (3, 2, 1, 0):
        m = (hoje.month - meses_atras - 1) % 12 + 1
        ano = hoje.year + ((hoje.month - meses_atras - 1) // 12)
        nova_transacao(client, a, streaming, descricao="NETFLIX.COM", valor="55.90", data=date(ano, m, min(hoje.day, 28)).isoformat())
    r = client.post("/assinaturas/netflix/conta-fixa", headers=a["headers"])
    assert r.status_code == 201, r.text
    assert client.post("/assinaturas/netflix/conta-fixa", headers=a["headers"]).status_code == 400
    [rec] = client.get("/recorrencias", headers=a["headers"]).json()
    assert (rec["descricao"], rec["valor_previsto"], rec["categoria"]["id"]) == ("NETFLIX.COM", "55.90", streaming)
    assert db.query(ExecucaoAutomacao).filter_by(tipo="assinatura").count() == 1


def test_parcelas_nao_viram_sugestao_nem_assinatura(client):
    a = novo_usuario(client, "Ana", "ana7@au.dev")
    compras = nova_categoria(client, a, "Compras")
    cartao = client.post("/cartoes", json={"nome": "Cartão", "limite": "9000.00", "dia_fechamento": 28, "dia_vencimento": 5}, headers=a["headers"]).json()
    hoje = date.today()
    inicio = date(hoje.year - 1 if hoje.month <= 6 else hoje.year, (hoje.month - 6 - 1) % 12 + 1, 10)
    nova_transacao(client, a, compras, descricao="Notebook Loja", valor="5400.00", data=inicio.isoformat(), cartao_id=cartao["id"], parcelas=6)
    assert client.get("/regras/sugestoes", headers=a["headers"]).json() == []
    assert client.get("/assinaturas", headers=a["headers"]).json()["ativas"] == 0
