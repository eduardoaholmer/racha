from tests.conftest import novo_usuario


def test_fluxo_basico_de_transacao(client):
    a = novo_usuario(client, "Ana", "ana@teste.dev")
    cat = client.post("/categorias/", json={"nome": "Mercado", "tipo": "DESPESA"}, headers=a["headers"]).json()
    r = client.post(
        "/transacoes/",
        json={"descricao": "Compra", "valor": "120.50", "data": "2026-12-03", "categoria_id": cat["id"]},
        headers=a["headers"],
    )
    assert r.status_code == 201
    lista = client.get("/transacoes/", headers=a["headers"]).json()
    assert len(lista) == 1
