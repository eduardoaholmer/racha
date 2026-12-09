from tests.conftest import juntar_no_lar, nova_categoria, nova_transacao, novo_usuario


def test_lista_so_o_que_eu_pago_mais_minhas_faturas(client, db):
    a = novo_usuario(client, "Ana", "ana@c.dev")
    b = novo_usuario(client, "Bruno", "bruno@c.dev")
    juntar_no_lar(db, a["id"], b["id"])
    casa = nova_categoria(client, a, "Casa", da_casa=True)
    pessoal = nova_categoria(client, a, "Pessoal")

    nova_transacao(client, a, casa, valor="1580.00", descricao="Condomínio", data="2026-12-05", vencimento="2026-12-05", da_casa=True)
    nova_transacao(client, a, casa, valor="4800.00", descricao="Aluguel", data="2026-12-05", vencimento="2026-12-05", da_casa=True, pago_por=b["id"])
    familia = nova_transacao(client, a, pessoal, valor="3000.00", descricao="Ajuda pra família", data="2026-12-10", vencimento="2026-12-10")
    nova_transacao(client, a, pessoal, valor="40.00", descricao="Padaria", data="2026-12-03")

    cartao = client.post(
        "/cartoes", json={"nome": "Principal", "limite": "10000.00", "dia_fechamento": 25, "dia_vencimento": 30},
        headers=a["headers"],
    ).json()
    nova_transacao(client, a, pessoal, valor="250.00", descricao="Tênis", data="2026-12-02", cartao_id=cartao["id"])

    r = client.get("/contas-a-pagar?mes=2026-12", headers=a["headers"])
    assert r.status_code == 200, r.text
    contas = r.json()
    assert [(i["descricao"], i["valor"], i["tipo"]) for i in contas["itens"]] == [
        ("Condomínio", "1580.00", "transacao"),
        ("Ajuda pra família", "3000.00", "transacao"),
        ("Fatura Principal", "250.00", "fatura"),
    ]
    assert contas["total"] == "4830.00" and contas["em_aberto"] == "4830.00"
    assert (contas["pagas"], contas["quantidade"]) == (0, 3)
    assert contas["dias"] == [
        {"dia": 5, "quantidade": 1, "total": "1580.00"},
        {"dia": 10, "quantidade": 1, "total": "3000.00"},
        {"dia": 30, "quantidade": 1, "total": "250.00"},
    ]

    client.post(f"/transacoes/{familia['id']}/pagar", headers=a["headers"])
    client.post(f"/faturas/{cartao['id']}/2026-12/pagar", headers=a["headers"])
    contas = client.get("/contas-a-pagar?mes=2026-12", headers=a["headers"]).json()
    assert (contas["pagas"], contas["em_aberto"]) == (2, "1580.00")
    assert [i["status"] for i in contas["itens"]][1:] == ["pago", "pago"]

    do_bruno = client.get("/contas-a-pagar?mes=2026-12", headers=b["headers"]).json()
    assert [i["descricao"] for i in do_bruno["itens"]] == ["Aluguel"]


def test_alertas_trazem_contas_vencendo(client):
    from datetime import date, timedelta

    a = novo_usuario(client, "Ana", "ana2@c.dev")
    cat = nova_categoria(client, a)
    hoje = date.today()
    nova_transacao(client, a, cat, descricao="Luz", data=hoje.isoformat(), vencimento=(hoje + timedelta(days=2)).isoformat())
    nova_transacao(client, a, cat, descricao="Escola", data=hoje.isoformat(), vencimento=(hoje + timedelta(days=20)).isoformat())
    alertas = client.get("/contas-a-pagar/alertas", headers=a["headers"]).json()
    assert [i["descricao"] for i in alertas] == ["Luz"]
