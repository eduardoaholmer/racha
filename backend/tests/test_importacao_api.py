"""Importação de ponta a ponta pela API, com um casal fictício."""
from pathlib import Path

from app.models import Acerto, FaturaPaga, Transacao
from tests.conftest import juntar_no_lar, nova_categoria, nova_transacao, novo_usuario

FIXTURES = Path(__file__).parent / "fixtures"


def enviar(client, usuario, nome, conteudo=None, cartao_id=None):
    conteudo = conteudo if conteudo is not None else (FIXTURES / nome).read_bytes()
    dados = {"cartao_id": str(cartao_id)} if cartao_id else {}
    return client.post("/importacoes", files={"arquivo": (nome, conteudo)}, data=dados, headers=usuario["headers"])


def itens_por_descricao(client, usuario, lote_id):
    lote = client.get(f"/importacoes/{lote_id}", headers=usuario["headers"]).json()
    return {i["descricao_original"]: i for i in lote["itens"]}


def montar_casal(client, db):
    a = novo_usuario(client, "Eduardo", "edu@imp.dev")
    b = novo_usuario(client, "Gabriela Exemplo", "gabi@imp.dev")
    juntar_no_lar(db, a["id"], b["id"])
    cat = {
        "moradia": nova_categoria(client, a, "Moradia", da_casa=True, papel="MORADIA"),
        "salario": nova_categoria(client, a, "Salário", tipo="RECEITA"),
        "delivery": nova_categoria(client, a, "Delivery"),
        "transporte": nova_categoria(client, a, "Transporte"),
        "mercado": nova_categoria(client, a, "Mercado"),
        "compras": nova_categoria(client, a, "Compras"),
    }
    fixa = {"dia_vencimento": 5, "inicio": "2026-10-01"}
    client.post("/recorrencias", json={"descricao": "Condomínio", "valor_previsto": "1580.00", "categoria_id": cat["moradia"], "da_casa": True, "pago_por": a["id"], **fixa}, headers=a["headers"])
    client.post("/recorrencias", json={"descricao": "Salário", "valor_previsto": "28000.00", "categoria_id": cat["salario"], **fixa}, headers=a["headers"])
    # Histórico que ensina o categorizador: 2 iFood e 2 Uber em novembro.
    for desc, c in (("IFOOD *PIZZARIA A", "delivery"), ("IFOOD *SUSHI B", "delivery"), ("UBER *TRIP", "transporte"), ("UBER *TRIP", "transporte")):
        nova_transacao(client, a, cat[c], descricao=desc, valor="30.00", data="2026-11-10")
    return a, b, cat


def test_ofx_concilia_conta_renda_acerto_e_aprende_categoria(client, db):
    a, _, cat = montar_casal(client, db)
    r = enviar(client, a, "banco_exemplo_dez.ofx")
    assert r.status_code == 201, r.text
    lote = r.json()
    assert (lote["linhas_lidas"], lote["invalidas"], lote["status"]) == (6, 1, "concluida_com_erros")
    itens = itens_por_descricao(client, a, lote["id"])

    salario = itens["Transferência recebida - EMPRESA FICTICIA LTDA"]
    assert (salario["status"], salario["conciliacao_tipo"]) == ("conciliado", "renda")
    condominio = itens["Pagamento de boleto - CONDOMINIO EDIFICIO EXEMPLO"]
    assert (condominio["status"], condominio["conciliacao_tipo"]) == ("conciliado", "conta_fixa")
    assert "Condomínio" in condominio["motivo"]
    pix = itens["Pix enviado - GABRIELA EXEMPLO"]
    assert (pix["status"], pix["conciliacao_tipo"]) == ("conciliado", "acerto")
    assert itens["Aplicação RDB"]["status"] == "ignorado"
    ifood = itens["Compra no débito - IFOOD *RESTAURANTE SABOR"]
    assert (ifood["status"], ifood["origem_sugestao"], ifood["categoria_sugerida"]["nome"]) == ("lancado", "memoria", "Delivery")

    contas = client.get("/contas-a-pagar?mes=2026-12", headers=a["headers"]).json()
    assert next(i for i in contas["itens"] if i["descricao"] == "Condomínio")["status"] == "pago"
    assert db.query(Acerto).count() == 1

    # Reenviar o mesmo arquivo não reprocessa.
    de_novo = enviar(client, a, "banco_exemplo_dez.ofx").json()
    assert de_novo["ja_existia"] and de_novo["id"] == lote["id"]


def test_csv_dedup_sobreposicao_revisao_e_aprendizado(client, db):
    a, _, cat = montar_casal(client, db)
    lote = enviar(client, a, "nubank_conta_dez.csv").json()
    itens = client.get(f"/importacoes/{lote['id']}", headers=a["headers"]).json()["itens"]
    ubers = [i for i in itens if "UBER" in i["descricao_original"]]
    assert [u["status"] for u in ubers] == ["lancado", "lancado"]  # duas corridas iguais no mesmo dia = duas
    assert lote["invalidas"] == 1

    revisao = client.get("/importacoes/revisao", headers=a["headers"]).json()
    mercado = next(i for i in revisao if "SUPERMERCADO" in i["descricao_original"])
    netflix = next(i for i in revisao if "NETFLIX" in i["descricao_original"])
    r = client.post(f"/importacoes/itens/{mercado['id']}/confirmar", json={"categoria_id": cat["mercado"]}, headers=a["headers"])
    assert r.status_code == 200 and r.json()["status"] == "lancado"
    assert client.post(f"/importacoes/itens/{netflix['id']}/ignorar", headers=a["headers"]).json()["status"] == "descartado"
    assert client.post(f"/importacoes/itens/{netflix['id']}/ignorar", headers=a["headers"]).status_code == 409

    # Extrato sobreposto: 3 linhas antigas + 1 nova. Só a nova é processada.
    sobreposto = (
        "Data,Valor,Identificador,Descrição\n"
        "03/12/2026,-38.90,id-001,Compra no débito - UBER *TRIP\n"
        "03/12/2026,-38.90,id-002,Compra no débito - UBER *TRIP\n"
        "04/12/2026,-212.45,id-003,Compra no débito - SUPERMERCADO BOM PRECO\n"
        "09/12/2026,-199.90,id-006,Compra no débito - SUPERMERCADO BOM PRECO\n"
    ).encode()
    novo = enviar(client, a, "nubank_conta_dez_2.csv", sobreposto).json()
    assert (novo["duplicadas"], novo["lancadas"] + novo["para_revisar"]) == (3, 1)
    # A confirmação anterior ensinou: 2ª vez no mesmo supermercado ainda é memória com 1 ocorrência → modelo.
    item = next(i for i in itens_por_descricao(client, a, novo["id"]).values() if i["valor"] == "-199.90")
    assert item["categoria_sugerida"]["nome"] == "Mercado"


def test_fatura_de_cartao_concilia_parcela_e_exige_cartao(client, db):
    a, _, cat = montar_casal(client, db)
    cartao = client.post("/cartoes", json={"nome": "Principal", "limite": "10000.00", "dia_fechamento": 28, "dia_vencimento": 5}, headers=a["headers"]).json()
    nova_transacao(client, a, cat["compras"], descricao="Notebook Loja Exemplo", valor="5400.00", data="2026-11-02", cartao_id=cartao["id"], parcelas=6)
    assert enviar(client, a, "nubank_cartao_dez.csv").status_code == 400  # fatura sem escolher o cartão
    lote = enviar(client, a, "nubank_cartao_dez.csv", cartao_id=cartao["id"]).json()
    itens = itens_por_descricao(client, a, lote["id"])
    assert itens["Notebook Loja Exemplo - Parcela 2/6"]["conciliacao_tipo"] == "parcela"
    assert itens["Pagamento recebido"]["status"] == "ignorado"


def test_desfazer_reverte_tudo_e_libera_reimportacao(client, db):
    a, _, _ = montar_casal(client, db)
    client.get("/contas-a-pagar?mes=2026-12", headers=a["headers"])  # gera as contas fixas do mês antes de contar
    antes = db.query(Transacao).count()
    lote = enviar(client, a, "banco_exemplo_dez.ofx").json()
    assert db.query(Transacao).count() == antes + 1  # o iFood lançado
    assert client.delete(f"/importacoes/{lote['id']}", headers=a["headers"]).status_code == 204
    assert db.query(Transacao).count() == antes
    assert db.query(Acerto).count() == 0 and db.query(FaturaPaga).count() == 0
    contas = client.get("/contas-a-pagar?mes=2026-12", headers=a["headers"]).json()
    assert next(i for i in contas["itens"] if i["descricao"] == "Condomínio")["status"] != "pago"
    assert enviar(client, a, "banco_exemplo_dez.ofx").json()["ja_existia"] is False


def test_isolamento_e_validacao_de_arquivo(client, db):
    a, b, _ = montar_casal(client, db)
    lote = enviar(client, a, "nubank_conta_dez.csv").json()
    assert client.get(f"/importacoes/{lote['id']}", headers=b["headers"]).status_code == 404
    assert client.delete(f"/importacoes/{lote['id']}", headers=b["headers"]).status_code == 404
    assert client.get("/importacoes/revisao", headers=b["headers"]).json() == []
    assert enviar(client, a, "foto.png", b"\x89PNG").status_code == 400
    assert enviar(client, a, "grande.csv", b"a" * (2 * 1024 * 1024 + 10)).status_code == 413
