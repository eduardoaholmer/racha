from datetime import datetime, timedelta, timezone

from app.models import Convite
from tests.conftest import novo_usuario


def _convite(client, usuario) -> str:
    r = client.post("/lar/convites", headers=usuario["headers"])
    assert r.status_code == 201, r.text
    return r.json()["codigo"]


def test_convite_cria_lar_e_parceiro_entra(client):
    a = novo_usuario(client, "Ana", "ana@l.dev")
    b = novo_usuario(client, "Bruno", "bruno@l.dev")
    assert client.get("/lar", headers=a["headers"]).status_code == 404

    codigo = _convite(client, a)
    assert len(codigo) == 8
    lar = client.get("/lar", headers=a["headers"]).json()
    assert [m["nome"] for m in lar["membros"]] == ["Ana"]
    assert lar["regra_divisao"] == "METADE"

    info = client.get(f"/lar/convites/{codigo}", headers=b["headers"]).json()
    assert info == {"lar_nome": "Nossa casa", "convidado_por": "Ana", "valido": True, "motivo": None}

    r = client.post(f"/lar/convites/{codigo}/aceitar", headers=b["headers"])
    assert r.status_code == 200, r.text
    membros = r.json()["membros"]
    assert [(m["nome"], m["cor"]) for m in membros] == [("Ana", "#c5f05a"), ("Bruno", "#ff8c69")]
    assert [m["eu"] for m in membros] == [False, True]
    assert client.get("/auth/me", headers=b["headers"]).json()["lar_id"] == lar["id"]


def test_convite_usado_expirado_e_lar_cheio(client, db):
    a = novo_usuario(client, "Ana", "ana2@l.dev")
    b = novo_usuario(client, "Bruno", "bruno2@l.dev")
    c = novo_usuario(client, "Caio", "caio2@l.dev")
    codigo = _convite(client, a)
    outro = _convite(client, a)
    client.post(f"/lar/convites/{codigo}/aceitar", headers=b["headers"])
    r = client.post(f"/lar/convites/{codigo}/aceitar", headers=c["headers"])
    assert r.status_code == 400 and "já foi usado" in r.json()["detail"]

    r = client.post(f"/lar/convites/{outro}/aceitar", headers=c["headers"])
    assert r.status_code == 400 and "completa" in r.json()["detail"]
    r = client.post("/lar/convites", headers=a["headers"])
    assert r.status_code == 400 and "completa" in r.json()["detail"]

    d = novo_usuario(client, "Duda", "duda2@l.dev")
    e = novo_usuario(client, "Edu", "edu2@l.dev")
    velho = _convite(client, d)
    db.query(Convite).filter(Convite.codigo == velho).update(
        {"expira_em": datetime.now(timezone.utc) - timedelta(minutes=1)}
    )
    r = client.post(f"/lar/convites/{velho}/aceitar", headers=e["headers"])
    assert r.status_code == 400 and "expirou" in r.json()["detail"]


def test_quem_ja_tem_lar_nao_entra_em_outro(client):
    a = novo_usuario(client, "Ana", "ana3@l.dev")
    b = novo_usuario(client, "Bruno", "bruno3@l.dev")
    _convite(client, b)
    codigo = _convite(client, a)
    r = client.post(f"/lar/convites/{codigo}/aceitar", headers=b["headers"])
    assert r.status_code == 400 and "já faz parte" in r.json()["detail"]


def test_editar_lar_cor_e_orcamento(client):
    a = novo_usuario(client, "Ana", "ana4@l.dev")
    _convite(client, a)
    r = client.put("/lar", json={"nome": "Apê", "regra_divisao": "PROPORCIONAL_RENDA", "meta_reserva": "30000.00"}, headers=a["headers"])
    assert r.status_code == 200 and r.json()["regra_divisao"] == "PROPORCIONAL_RENDA"
    r = client.put("/lar/membros/eu", json={"cor": "#0f766e"}, headers=a["headers"])
    assert r.json()["membros"][0]["cor"] == "#0f766e"
    r = client.put("/auth/me", json={"nome": "Ana Paula", "orcamento_dia_a_dia": "500.00"}, headers=a["headers"])
    assert r.status_code == 200 and r.json()["orcamento_dia_a_dia"] == "500.00"
