"""Operação e privacidade: saúde, cabeçalhos, erros sem vazamento, limite de taxa, logs, exportar e apagar conta."""
import json
import logging
from datetime import date

import pytest
from fastapi import APIRouter

from app.core.config import Settings
from app.core.logs import FormatoJson
from app.main import app
from app.models import Lar, Usuario
from app.models.transacao import Transacao
from tests.conftest import juntar_no_lar, nova_categoria, nova_transacao, novo_usuario


def test_saude_e_prontidao(client):
    assert client.get("/saude").json() == {"status": "ok"}
    r = client.get("/pronto")
    assert r.status_code == 200 and r.json()["banco"] == "ok"


def test_cabecalhos_de_seguranca_e_id_de_requisicao(client):
    r = client.get("/saude", headers={"X-Request-ID": "abc123"})
    assert r.headers["X-Request-ID"] == "abc123"
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["X-Frame-Options"] == "DENY"
    assert len(client.get("/saude").headers["X-Request-ID"]) == 16  # gerado quando o cliente não manda


def test_erro_inesperado_nao_vaza_detalhes(client, caplog):
    rota = APIRouter()

    @rota.get("/_teste_explode")
    def explode():
        raise RuntimeError("segredo interno: saldo 1234,56")

    app.include_router(rota)
    try:
        with caplog.at_level(logging.ERROR, logger="racha.http"):
            r = client.get("/_teste_explode")
    finally:
        app.router.routes = [x for x in app.router.routes if getattr(x, "path", "") != "/_teste_explode"]
    assert r.status_code == 500
    assert "segredo" not in r.text and r.json()["codigo"] == r.headers["X-Request-ID"]
    assert any(rec.getMessage() == "erro nao tratado" for rec in caplog.records)


def test_limite_de_taxa_no_login(client):
    novo_usuario(client, "Ana", "ana@op.dev")
    for _ in range(9):  # novo_usuario já fez 1 login
        assert client.post("/auth/login", data={"username": "ana@op.dev", "password": "errada"}).status_code == 401
    r = client.post("/auth/login", data={"username": "ana@op.dev", "password": "errada"})
    assert r.status_code == 429 and int(r.headers["Retry-After"]) > 0


def test_log_so_tem_campos_permitidos():
    registro = logging.LogRecord("racha.http", logging.INFO, __file__, 1, "requisicao", None, None)
    registro.rota, registro.codigo = "/transacoes/{transacao_id}", 200
    registro.descricao, registro.valor, registro.email = "Farmácia", "86.30", "ana@op.dev"  # nunca devem sair
    linha = json.loads(FormatoJson().format(registro))
    assert linha["rota"] == "/transacoes/{transacao_id}" and linha["codigo"] == 200
    assert not {"descricao", "valor", "email"} & linha.keys()


def test_producao_recusa_segredo_fraco():
    with pytest.raises(ValueError, match="SECRET_KEY"):
        Settings(database_url="postgresql://x", secret_key="curta", ambiente="producao")
    with pytest.raises(ValueError):
        Settings(database_url="postgresql://x", secret_key="troque-por-uma-chave-aleatoria-de-verdade", ambiente="producao")
    Settings(database_url="postgresql://x", secret_key="a" * 40, ambiente="producao")


def _casal(client, db):
    a = novo_usuario(client, "Ana", "ana@op.dev")
    b = novo_usuario(client, "Bia", "bia@op.dev")
    lar_id = juntar_no_lar(db, a["id"], b["id"])
    casa = nova_categoria(client, a, "Mercado", da_casa=True)
    pessoal = nova_categoria(client, a, "Hobby")
    hoje = date.today().isoformat()
    nova_transacao(client, a, casa, descricao="Mercado", valor="200.00", data=hoje, da_casa=True)
    nova_transacao(client, a, pessoal, descricao="Tinta a óleo", valor="90.00", data=hoje)
    nova_transacao(client, b, casa, descricao="Feira", valor="50.00", data=hoje, da_casa=True, pago_por=b["id"])
    return a, b, lar_id


def test_exportar_traz_o_que_a_pessoa_ve_e_nenhum_segredo(client, db):
    a, b, _ = _casal(client, db)
    r = client.get("/conta/exportar", headers=a["headers"])
    assert r.status_code == 200 and "attachment" in r.headers["Content-Disposition"]
    dados = r.json()
    assert {t["descricao"] for t in dados["transacoes"]} == {"Mercado", "Tinta a óleo", "Feira"}
    assert "senha_hash" not in dados["usuario"] and "calendario_token_hash" not in dados["usuario"]
    # A Bia exporta a casa, mas não o gasto pessoal da Ana.
    dela = client.get("/conta/exportar", headers=b["headers"]).json()
    assert "Tinta a óleo" not in {t["descricao"] for t in dela["transacoes"]}


def test_apagar_conta_exige_senha_e_preserva_a_casa_de_quem_fica(client, db):
    a, b, lar_id = _casal(client, db)
    errada = client.request("DELETE", "/conta", json={"senha": "nao-e-essa"}, headers=a["headers"])
    assert errada.status_code == 403
    assert client.request("DELETE", "/conta", json={"senha": "senha12345"}, headers=a["headers"]).status_code == 204
    db.expire_all()
    assert db.get(Usuario, a["id"]) is None
    restantes = {t.descricao: t for t in db.query(Transacao).filter(Transacao.lar_id == lar_id)}
    assert set(restantes) == {"Mercado", "Feira"}  # histórico da casa continua com a Bia
    assert restantes["Mercado"].usuario_id == b["id"]
    assert db.query(Transacao).filter(Transacao.descricao == "Tinta a óleo").count() == 0  # pessoal some
    assert client.get("/auth/me", headers=a["headers"]).status_code == 401  # token antigo não vale mais


def test_apagar_conta_sozinha_apaga_a_casa(client, db):
    a = novo_usuario(client, "Solo", "solo@op.dev")
    lar_id = juntar_no_lar(db, a["id"])
    assert client.request("DELETE", "/conta", json={"senha": "senha12345"}, headers=a["headers"]).status_code == 204
    db.expire_all()
    assert db.get(Lar, lar_id) is None
