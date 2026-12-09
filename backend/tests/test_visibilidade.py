from tests.conftest import juntar_no_lar, nova_categoria, nova_transacao, novo_usuario


def _casal(client, db):
    a = novo_usuario(client, "Ana", "ana@v.dev")
    b = novo_usuario(client, "Bruno", "bruno@v.dev")
    juntar_no_lar(db, a["id"], b["id"])
    return a, b


def test_parceiro_ve_so_o_que_e_da_casa(client, db):
    a, b = _casal(client, db)
    c = novo_usuario(client, "Caio", "caio@v.dev")
    cat_casa = nova_categoria(client, a, "Contas", da_casa=True)
    cat_pessoal = nova_categoria(client, a, "Lazer")
    casa = nova_transacao(client, a, cat_casa, descricao="Luz", da_casa=True)
    pessoal = nova_transacao(client, a, cat_pessoal, descricao="Cinema")

    vistas_b = client.get("/transacoes/", headers=b["headers"]).json()
    assert [t["id"] for t in vistas_b] == [casa["id"]]
    assert {c["nome"] for c in client.get("/categorias/", headers=b["headers"]).json()} == {"Contas"}

    assert client.get(f"/transacoes/{pessoal['id']}", headers=b["headers"]).status_code == 404
    editar = {"descricao": "Luz dez", "valor": "120.00", "data": "2026-12-03", "categoria_id": cat_casa, "da_casa": True}
    assert client.put(f"/transacoes/{casa['id']}", json=editar, headers=b["headers"]).status_code == 200

    assert client.get("/transacoes/", headers=c["headers"]).json() == []


def test_casa_sem_lar_e_rejeitada(client):
    a = novo_usuario(client, "Ana", "ana2@v.dev")
    r = client.post("/categorias/", json={"nome": "Contas", "tipo": "DESPESA", "da_casa": True}, headers=a["headers"])
    assert r.status_code == 400


def test_pago_por_precisa_ser_membro(client, db):
    a, b = _casal(client, db)
    c = novo_usuario(client, "Caio", "caio2@v.dev")
    cat = nova_categoria(client, a, "Contas", da_casa=True)
    t = nova_transacao(client, a, cat, da_casa=True, pago_por=b["id"])
    assert t["pago_por"] == b["id"]
    corpo = {"descricao": "Luz", "valor": "10.00", "data": "2026-12-03", "categoria_id": cat, "da_casa": True, "pago_por": c["id"]}
    assert client.post("/transacoes/", json=corpo, headers=a["headers"]).status_code == 400


def test_conta_com_vencimento_fica_em_aberto(client):
    a = novo_usuario(client, "Ana", "ana3@v.dev")
    cat = nova_categoria(client, a)
    conta = nova_transacao(client, a, cat, data="2026-12-01", vencimento="2099-12-10")
    assert conta["pago_em"] is None and conta["status"] == "aberto"
    comum = nova_transacao(client, a, cat, data="2026-12-02")
    assert comum["pago_em"] == "2026-12-02" and comum["status"] == "pago"
    assert comum["competencia"] == "2026-12-01"


def test_filtro_por_mes_usa_competencia(client):
    a = novo_usuario(client, "Ana", "ana4@v.dev")
    cat = nova_categoria(client, a)
    nova_transacao(client, a, cat, data="2026-11-30")
    dez = nova_transacao(client, a, cat, data="2026-12-01")
    lista = client.get("/transacoes/?mes=2026-12", headers=a["headers"]).json()
    assert [t["id"] for t in lista] == [dez["id"]]
    assert client.get("/transacoes/?mes=2026-13", headers=a["headers"]).status_code == 422
