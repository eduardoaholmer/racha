import uuid

from tests.conftest import nova_categoria, novo_usuario


def test_reenvio_com_mesmo_client_id_nao_duplica(client):
    a = novo_usuario(client, "Ana", "ana@i.dev")
    cat = nova_categoria(client, a)
    chave = str(uuid.uuid4())
    corpo = {"descricao": "Mercado", "valor": "50.00", "data": "2026-12-03", "categoria_id": cat, "client_id": chave}
    primeiro = client.post("/transacoes/", json=corpo, headers=a["headers"])
    segundo = client.post("/transacoes/", json=corpo, headers=a["headers"])
    assert primeiro.status_code == 201
    assert segundo.status_code == 200
    assert segundo.json()["id"] == primeiro.json()["id"]
    assert len(client.get("/transacoes/?mes=2026-12", headers=a["headers"]).json()) == 1


def test_client_id_de_outro_usuario_nao_vaza(client):
    a = novo_usuario(client, "Ana", "ana2@i.dev")
    b = novo_usuario(client, "Bia", "bia2@i.dev")
    chave = str(uuid.uuid4())
    corpo = {"descricao": "Mercado", "valor": "50.00", "data": "2026-12-03", "client_id": chave}
    client.post("/transacoes/", json={**corpo, "categoria_id": nova_categoria(client, a)}, headers=a["headers"])
    r = client.post("/transacoes/", json={**corpo, "categoria_id": nova_categoria(client, b)}, headers=b["headers"])
    assert r.status_code == 409
