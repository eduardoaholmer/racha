import pytest


def criar_categoria(client, headers, nome="Salário", tipo="RECEITA"):
    resposta = client.post("/categorias/", json={"nome": nome, "tipo": tipo}, headers=headers)
    assert resposta.status_code == 201, resposta.text
    return resposta.json()["id"]


def criar_transacao(client, headers, categoria_id, valor="123.45"):
    resposta = client.post(
        "/transacoes/",
        json={
            "descricao": "Movimentação teste",
            "valor": valor,
            "data": "2026-02-05",
            "categoria_id": categoria_id,
        },
        headers=headers,
    )
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


def test_crud_e_conflitos_de_categoria(client, autenticar):
    headers = autenticar()
    categoria_id = criar_categoria(client, headers)
    repetida = client.post(
        "/categorias/", json={"nome": "Salário", "tipo": "RECEITA"}, headers=headers,
    )
    assert repetida.status_code == 409
    assert client.get("/categorias/?tipo=DESPESA", headers=headers).json() == []
    alterada = client.put(
        f"/categorias/{categoria_id}", json={"nome": "Remuneração"}, headers=headers,
    )
    assert alterada.status_code == 200
    assert alterada.json()["tipo"] == "RECEITA"
    assert client.get(f"/categorias/{categoria_id}", headers=headers).json()["nome"] == "Remuneração"
    assert client.delete(f"/categorias/{categoria_id}", headers=headers).status_code == 204
    assert client.get(f"/categorias/{categoria_id}", headers=headers).status_code == 404


def test_crud_de_transacao_e_categoria_vinculada(client, autenticar):
    headers = autenticar()
    categoria_id = criar_categoria(client, headers)
    dados = criar_transacao(client, headers, categoria_id)
    endpoint = f"/transacoes/{dados['id']}"
    assert dados["tipo"] == "RECEITA"
    assert client.get(endpoint, headers=headers).json()["valor"] == "123.45"
    assert client.delete(f"/categorias/{categoria_id}", headers=headers).status_code == 409

    despesa_id = criar_categoria(client, headers, nome="Mercado", tipo="DESPESA")
    alterada = client.put(
        endpoint,
        json={"descricao": "Compra", "valor": "10.05", "data": "2026-02-08", "categoria_id": despesa_id},
        headers=headers,
    )
    assert alterada.status_code == 200
    assert alterada.json()["tipo"] == "DESPESA"
    assert client.get("/transacoes/?ano=2026&mes=2", headers=headers).json()[0]["valor"] == "10.05"
    assert client.delete(endpoint, headers=headers).status_code == 204
    assert client.get(endpoint, headers=headers).status_code == 404


def test_isolamento_entre_contas(client, autenticar):
    primeira = autenticar(email="primeira@example.com")
    segunda = autenticar(email="segunda@example.com")
    categoria_id = criar_categoria(client, primeira)
    dados = criar_transacao(client, primeira, categoria_id)

    assert client.get("/categorias/", headers=segunda).json() == []
    assert client.get("/transacoes/", headers=segunda).json() == []
    assert client.get(f"/categorias/{categoria_id}", headers=segunda).status_code == 404
    assert client.delete(f"/transacoes/{dados['id']}", headers=segunda).status_code == 404
    tentativa = client.post(
        "/transacoes/",
        json={
            "descricao": "Outra conta",
            "valor": "10.00",
            "data": "2026-02-05",
            "categoria_id": categoria_id,
        },
        headers=segunda,
    )
    assert tentativa.status_code == 400


def test_dashboard_filtra_mes_e_calcula_saldo(client, autenticar):
    headers = autenticar()
    receita = criar_categoria(client, headers)
    despesa = criar_categoria(client, headers, nome="Mercado", tipo="DESPESA")
    criar_transacao(client, headers, receita)
    criar_transacao(client, headers, despesa, valor="23.45")

    assert client.get("/dashboard/resumo?ano=2026&mes=2", headers=headers).json() == {
        "total_receitas": "123.45",
        "total_despesas": "23.45",
        "saldo": "100.00",
    }
    assert client.get("/dashboard/gastos-por-categoria?ano=2026&mes=2", headers=headers).json() == [
        {"categoria": "Mercado", "total": "23.45"},
    ]
    assert client.get("/dashboard/ultimas-movimentacoes?ano=2026&mes=3", headers=headers).json() == []


@pytest.mark.parametrize(
    "endpoint",
    [
        "/transacoes/?ano=2026&mes=13",
        "/transacoes/?mes=2",
        "/dashboard/resumo?ano=0&mes=2",
        "/dashboard/resumo?ano=2026",
        "/dashboard/ultimas-movimentacoes?limite=-1",
    ],
)
def test_parametros_invalidos_retornam_422(client, autenticar, endpoint):
    resposta = client.get(endpoint, headers=autenticar())
    assert resposta.status_code == 422
    assert resposta.json()["error"]["code"] == "validation_error"
