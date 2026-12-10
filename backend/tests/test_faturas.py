from datetime import date
from decimal import Decimal

from app.services.faturas import Compra, limite_livre, status_fatura, totais_por_competencia
from tests.conftest import nova_categoria, nova_transacao, novo_usuario

DEZ, JAN, FEV = date(2026, 12, 1), date(2027, 1, 1), date(2027, 2, 1)


def test_totais_e_limite_livre():
    compras = [Compra(1, DEZ, Decimal("100")), Compra(1, DEZ, Decimal("50")), Compra(1, JAN, Decimal("30"))]
    assert totais_por_competencia(compras) == {DEZ: Decimal("150"), JAN: Decimal("30")}
    assert limite_livre(Decimal("1000"), compras, set()) == Decimal("820")
    assert limite_livre(Decimal("1000"), compras, {DEZ}) == Decimal("970")


def test_status_fatura():
    assert status_fatura(date(2026, 12, 25), DEZ, 25, paga=False) == "aberta"
    assert status_fatura(date(2026, 12, 26), DEZ, 25, paga=False) == "fechada"
    assert status_fatura(date(2026, 12, 1), DEZ, 25, paga=True) == "paga"


def _cartao(client, usuario, **extra):
    corpo = {"nome": "Principal", "limite": "10000.00", "dia_fechamento": 25, "dia_vencimento": 5, **extra}
    r = client.post("/cartoes", json=corpo, headers=usuario["headers"])
    assert r.status_code == 201, r.text
    return r.json()


def test_resumo_com_parcelas_e_pagamento(client):
    a = novo_usuario(client, "Ana", "ana@f.dev")
    cat = nova_categoria(client, a)
    cartao = _cartao(client, a)
    nova_transacao(client, a, cat, valor="300.00", data="2026-12-10", cartao_id=cartao["id"], parcelas=3)
    compra_pos_fechamento = nova_transacao(client, a, cat, valor="50.00", data="2026-12-26", cartao_id=cartao["id"])
    assert compra_pos_fechamento["competencia"] == "2027-01-01"
    assert compra_pos_fechamento["status"] == "pago" and compra_pos_fechamento["vencimento"] is None

    resumo = client.get("/cartoes/resumo?mes=2026-12", headers=a["headers"]).json()
    c = resumo["cartoes"][0]
    assert resumo["total_mes"] == "100.00"
    assert [(f["competencia"], f["valor"]) for f in c["proximas"]] == [
        ("2026-12-01", "100.00"), ("2027-01-01", "150.00"), ("2027-02-01", "100.00"),
    ]
    assert c["fatura"]["vencimento"] == "2027-01-05"
    assert c["limite_livre"] == "9650.00"
    assert c["titular"] == "Ana"

    r = client.post(f"/faturas/{cartao['id']}/2026-12/pagar", headers=a["headers"])
    assert r.status_code == 200 and r.json()["status"] == "paga"
    c = client.get("/cartoes/resumo?mes=2026-12", headers=a["headers"]).json()["cartoes"][0]
    assert c["fatura"]["status"] == "paga" and c["limite_livre"] == "9750.00"

    compras = client.get(f"/faturas/{cartao['id']}/2027-01", headers=a["headers"]).json()
    assert sorted(t["valor"] for t in compras) == ["100.00", "50.00"]

    assert client.delete(f"/faturas/{cartao['id']}/2026-12/pagar", headers=a["headers"]).json()["status"] != "paga"


def test_parcelas_exigem_cartao_e_cartao_alheio_e_invisivel(client):
    a = novo_usuario(client, "Ana", "ana2@f.dev")
    b = novo_usuario(client, "Bruno", "bruno2@f.dev")
    cat = nova_categoria(client, a)
    corpo = {"descricao": "TV", "valor": "900.00", "data": "2026-12-10", "categoria_id": cat, "parcelas": 3}
    assert client.post("/transacoes/", json=corpo, headers=a["headers"]).status_code == 400
    cartao_b = _cartao(client, b)
    corpo = {"descricao": "TV", "valor": "900.00", "data": "2026-12-10", "categoria_id": cat, "cartao_id": cartao_b["id"]}
    assert client.post("/transacoes/", json=corpo, headers=a["headers"]).status_code == 400
    assert client.get(f"/faturas/{cartao_b['id']}/2026-12", headers=a["headers"]).status_code == 404


def test_compra_da_casa_em_cartao_pessoal_aparece_na_fatura(client, db):
    from tests.conftest import juntar_no_lar

    a = novo_usuario(client, "Ana", "ana3@f.dev")
    b = novo_usuario(client, "Bruno", "bruno3@f.dev")
    juntar_no_lar(db, a["id"], b["id"])
    cat = nova_categoria(client, a, "Mercado", da_casa=True)
    cartao = _cartao(client, a)
    t = nova_transacao(client, a, cat, valor="80.00", data="2026-12-10", cartao_id=cartao["id"], da_casa=True)
    assert t["pago_por"] == a["id"]
    compras = client.get(f"/faturas/{cartao['id']}/2026-12", headers=a["headers"]).json()
    assert [c["id"] for c in compras] == [t["id"]]
