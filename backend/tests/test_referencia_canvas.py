"""Monta pela API o mês do canvas e confere os números que a Visão geral mostra."""
from tests.conftest import juntar_no_lar, nova_categoria, nova_transacao, novo_usuario

MES = "2026-12"


def _montar_mes_do_canvas(client, db):
    a = novo_usuario(client, "Eduardo", "edu@canvas.dev")
    b = novo_usuario(client, "Pessoa 2", "p2@canvas.dev")
    juntar_no_lar(db, a["id"], b["id"])
    moradia = nova_categoria(client, a, "Moradia", da_casa=True, papel="MORADIA", icone="home")
    reserva_casa = nova_categoria(client, a, "Reserva da casa", da_casa=True, papel="RESERVA", icone="piggy-bank")
    salario = nova_categoria(client, a, "Salário", tipo="RECEITA")
    pessoais = nova_categoria(client, a, "Pessoais")

    def casa(descricao, valor, quem, categoria=moradia):
        nova_transacao(client, a, categoria, valor=valor, descricao=descricao, data="2026-12-05",
                       vencimento="2026-12-05", da_casa=True, pago_por=quem["id"])

    casa("Aluguel", "4800.00", b)
    casa("Reserva", "4000.00", a, reserva_casa)
    casa("Apartamento", "2332.54", b)
    casa("Cartão da casa", "2150.00", a)
    casa("Condomínio", "1580.00", a)
    casa("Luz", "340.00", a)
    casa("Internet", "129.90", a)

    nova_transacao(client, a, salario, valor="28000.00", descricao="Salário", data="2026-12-05")
    for descricao, valor in (("Guardar na reserva", "4000.00"), ("Ajuda pra família", "3000.00"), ("Escola", "7529.50")):
        nova_transacao(client, a, pessoais, valor=valor, descricao=descricao, data="2026-12-05", vencimento="2026-12-05")
    client.put("/auth/me", json={"nome": "Eduardo", "orcamento_dia_a_dia": "500.00"}, headers=a["headers"])
    return a, b


def test_numeros_da_visao_geral(client, db):
    a, b = _montar_mes_do_canvas(client, db)

    saldo = client.get(f"/saldo-previsto?mes={MES}", headers=a["headers"]).json()
    assert (saldo["salario"], saldo["casa"], saldo["pessoais"], saldo["dia_a_dia"], saldo["sobra"]) == (
        "28000.00", "7666.22", "14529.50", "500.00", "5304.28",
    )

    divisao = client.get(f"/divisao?mes={MES}", headers=a["headers"]).json()
    assert divisao["total"] == "15332.44"
    eu, parceiro = divisao["membros"]
    assert (eu["eu"], eu["pago"], eu["pct_pago"], parceiro["pago"]) == (True, "8199.90", "53.5", "7132.54")
    assert divisao["pendente"] == {"de_usuario": b["id"], "para_usuario": a["id"], "valor": "533.68"}

    moradia = client.get(f"/moradia?mes={MES}&base=pessoal", headers=a["headers"]).json()
    assert (moradia["valor"], moradia["pct"], moradia["faixa"]) == ("5666.22", "20.2", "boa")
    assert [i["descricao"] for i in moradia["itens"]] == [
        "Aluguel", "Apartamento", "Cartão da casa", "Condomínio", "Luz", "Internet",
    ]
    assert moradia["itens"][0]["valor"] == "2400.00"
    casal = client.get(f"/moradia?mes={MES}&base=casal", headers=a["headers"]).json()
    assert casal["valor"] == "11332.44"

    r = client.post(f"/acertos?mes={MES}", headers=b["headers"])
    assert r.status_code == 200 and r.json()["pendente"] is None


def test_reserva_e_destaques(client, db):
    a, _ = _montar_mes_do_canvas(client, db)
    reserva = client.get("/reserva", headers=a["headers"]).json()
    assert reserva["casa"] == "0.00"  # aporte da casa ainda não foi pago
    contas = client.get(f"/contas-a-pagar?mes={MES}", headers=a["headers"]).json()
    aporte = next(i for i in contas["itens"] if i["descricao"] == "Reserva")
    client.post(f"/transacoes/{aporte['id']}/pagar", headers=a["headers"])
    reserva = client.get("/reserva", headers=a["headers"]).json()
    assert (reserva["casa"], reserva["total"]) == ("4000.00", "4000.00")
    assert reserva["serie"] == [{"competencia": "2026-12-01", "acumulado": "4000.00"}]

    obra = nova_categoria(client, a, "Obra", icone="hard-hat")
    r = client.post("/recorrencias", json={
        "descricao": "Juros de obra", "valor_previsto": "2332.54", "categoria_id": obra, "dia_vencimento": 1,
        "inicio": "2026-12-01", "estimado": True, "destaque": True,
    }, headers=a["headers"])
    assert r.status_code == 201
    destaques = client.get(f"/destaques?mes={MES}", headers=a["headers"]).json()
    assert [(d["descricao"], d["valor"], d["estimado"], d["icone"]) for d in destaques] == [
        ("Juros de obra", "2332.54", True, "hard-hat"),
    ]
