from datetime import date

from app.crud.escopo import escopo_de
from app.models import Transacao
from app.services.recorrencias import gerar_mes, vigente
from tests.conftest import juntar_no_lar, nova_categoria, novo_usuario


def _recorrencia(client, usuario, categoria_id, **extra):
    corpo = {
        "descricao": "Aluguel", "valor_previsto": "4800.00", "categoria_id": categoria_id,
        "dia_vencimento": 5, "inicio": "2026-01-01", **extra,
    }
    r = client.post("/recorrencias", json=corpo, headers=usuario["headers"])
    assert r.status_code == 201, r.text
    return r.json()


def _do_mes(db, comp):
    return db.query(Transacao).filter(Transacao.competencia == comp, Transacao.recorrencia_id.isnot(None)).all()


def test_vigente():
    assert vigente(date(2026, 3, 15), None, date(2026, 3, 1))
    assert not vigente(date(2026, 3, 1), None, date(2026, 2, 1))
    assert not vigente(date(2026, 1, 1), date(2026, 5, 31), date(2026, 6, 1))


def test_gerar_mes_e_idempotente(client, db):
    a = novo_usuario(client, "Ana", "ana@r.dev")
    cat = nova_categoria(client, a, "Moradia")
    _recorrencia(client, a, cat)
    esc = escopo_de(db, a["id"])
    gerar_mes(db, esc, date(2026, 12, 1))
    gerar_mes(db, esc, date(2026, 12, 1))
    geradas = _do_mes(db, date(2026, 12, 1))
    assert len(geradas) == 1
    t = geradas[0]
    assert (t.vencimento, t.pago_em, t.valor) == (date(2026, 12, 5), None, 4800)


def test_dia_31_em_fevereiro_e_inicio_futuro(client, db):
    a = novo_usuario(client, "Ana", "ana2@r.dev")
    cat = nova_categoria(client, a, "Moradia")
    _recorrencia(client, a, cat, dia_vencimento=31)
    _recorrencia(client, a, cat, descricao="Curso", inicio="2027-03-01")
    gerar_mes(db, escopo_de(db, a["id"]), date(2027, 2, 1))
    geradas = _do_mes(db, date(2027, 2, 1))
    assert [(t.descricao, t.vencimento) for t in geradas] == [("Aluguel", date(2027, 2, 28))]


def test_excluir_lancamento_gerado_pula_o_mes(client, db):
    a = novo_usuario(client, "Ana", "ana3@r.dev")
    cat = nova_categoria(client, a, "Moradia")
    _recorrencia(client, a, cat)
    lista = client.get("/transacoes/?mes=2026-12", headers=a["headers"]).json()
    assert len(lista) == 1
    assert client.delete(f"/transacoes/{lista[0]['id']}", headers=a["headers"]).status_code == 204
    assert client.get("/transacoes/?mes=2026-12", headers=a["headers"]).json() == []


def test_parceiro_gera_contas_da_casa(client, db):
    a = novo_usuario(client, "Ana", "ana4@r.dev")
    b = novo_usuario(client, "Bruno", "bruno4@r.dev")
    juntar_no_lar(db, a["id"], b["id"])
    cat = nova_categoria(client, a, "Moradia", da_casa=True)
    rec = _recorrencia(client, a, cat, da_casa=True, pago_por=b["id"])
    assert rec["da_casa"] is True and rec["pago_por"] == b["id"]
    lista = client.get("/transacoes/?mes=2026-12", headers=b["headers"]).json()
    assert [(t["descricao"], t["pago_por"]) for t in lista] == [("Aluguel", b["id"])]
    assert [r["id"] for r in client.get("/recorrencias", headers=b["headers"]).json()] == [rec["id"]]


def test_editar_valor_atualiza_meses_em_aberto_nao_editados(client, db):
    a = novo_usuario(client, "Ana", "ana5@r.dev")
    cat = nova_categoria(client, a, "Moradia")
    rec = _recorrencia(client, a, cat, inicio="2026-12-01")
    dez, jan = date(2026, 12, 1), date(2027, 1, 1)
    esc = escopo_de(db, a["id"])
    gerar_mes(db, esc, dez)
    gerar_mes(db, esc, jan)
    t_jan = _do_mes(db, jan)[0]
    t_jan.valor = 5000  # ajuste manual em janeiro
    db.flush()
    corpo = {k: rec[k] for k in ("descricao", "dia_vencimento", "inicio")} | {"categoria_id": cat}
    r = client.put(f"/recorrencias/{rec['id']}", json={**corpo, "valor_previsto": "4900.00"}, headers=a["headers"])
    assert r.status_code == 200, r.text
    db.expire_all()
    assert _do_mes(db, dez)[0].valor == 4900
    assert _do_mes(db, jan)[0].valor == 5000


def test_recorrencia_no_cartao(client, db):
    a = novo_usuario(client, "Ana", "ana6@r.dev")
    cat = nova_categoria(client, a, "Assinaturas")
    cartao = client.post(
        "/cartoes", json={"nome": "Principal", "limite": "5000.00", "dia_fechamento": 25, "dia_vencimento": 5},
        headers=a["headers"],
    ).json()
    _recorrencia(client, a, cat, descricao="Streaming", valor_previsto="39.90", dia_vencimento=10, cartao_id=cartao["id"])
    gerar_mes(db, escopo_de(db, a["id"]), date(2026, 12, 1))
    t = _do_mes(db, date(2026, 12, 1))[0]
    assert (t.cartao_id, t.vencimento, t.pago_em) == (cartao["id"], None, date(2026, 12, 10))
