"""Notificações e calendário: planejador e iCal puros, despachante e API com banco."""
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal as D

import icalendar
import pytest

from app.core.config import settings
from app.models import InscricaoPush, Lembrete, Transacao
from app.notificacoes import ical
from app.notificacoes.despachante import MAX_TENTATIVAS, ErroEnvio, despachar
from app.notificacoes.planejador import (
    FUSO,
    AcertoParaAvisar,
    ContaParaAvisar,
    FaturaParaAvisar,
    Preferencias,
    planejar,
)
from app.notificacoes.servico import gravar_planejados, planejar_usuario
from tests.conftest import nova_categoria, nova_transacao, novo_usuario

AGORA = datetime(2026, 12, 1, 8, 0, tzinfo=FUSO)


# ---------- planejador ----------

def test_planeja_conta_antes_e_no_dia_no_horario_preferido():
    conta = ContaParaAvisar(7, "Aluguel", D("4800.00"), date(2026, 12, 5))
    lembretes = {l.chave: l for l in planejar([conta], [], [], Preferencias(dias_antes=3, hora=9), AGORA)}
    assert set(lembretes) == {"conta:7:D-3", "conta:7:D-0"}
    assert lembretes["conta:7:D-3"].agendado_para == datetime(2026, 12, 2, 9, 0, tzinfo=FUSO)
    assert lembretes["conta:7:D-3"].titulo == "Aluguel vence em 3 dias"
    assert lembretes["conta:7:D-0"].titulo == "Aluguel vence hoje"
    assert "R$ 4.800,00" in lembretes["conta:7:D-0"].corpo


def test_nao_planeja_passado_nem_o_que_foi_desligado():
    antiga = ContaParaAvisar(1, "Luz", D("10"), date(2026, 11, 20))
    assert planejar([antiga], [], [], Preferencias(), AGORA) == []
    assert planejar([ContaParaAvisar(2, "Luz", D("10"), date(2026, 12, 9))], [], [], Preferencias(contas=False), AGORA) == []


def test_planeja_fatura_e_acerto():
    fatura = FaturaParaAvisar(3, "Principal", date(2026, 12, 1), D("1800"), date(2026, 12, 28), date(2027, 1, 5))
    acerto = AcertoParaAvisar(9, date(2026, 11, 1), D("533.68"), eu_devo=False, outra_pessoa="Gabriela")
    chaves = {l.chave: l for l in planejar([], [fatura], [acerto], Preferencias(), AGORA)}
    assert chaves["fatura:3:2026-12:fecha"].agendado_para.date() == date(2026, 12, 27)
    assert chaves["fatura:3:2026-12:vence:D-3"].agendado_para.date() == date(2027, 1, 2)
    assert chaves["acerto:9:2026-11"].agendado_para.date() == date(2026, 12, 1)
    assert chaves["acerto:9:2026-11"].corpo.startswith("Gabriela te devolve R$ 533,68")


# ---------- iCal ----------

def test_escape_e_dobra_em_octetos():
    assert ical.escapar("Luz; água, gás\\x\nfim") == "Luz\\; água\\, gás\\\\x\\nfim"
    longa = "SUMMARY:" + "ação " * 40
    dobrada = ical.dobrar(longa)
    assert all(len(l.encode("utf-8")) <= 75 for l in dobrada.split("\r\n"))
    assert dobrada.replace("\r\n ", "") == longa


def test_ics_valido_para_parser_de_terceiros():
    eventos = [ical.Evento("conta-1", date(2026, 12, 5), "Vence: Aluguel, casa; dez", "Conta a pagar")]
    texto = ical.gerar("Racha — contas", eventos, datetime(2026, 12, 1, tzinfo=UTC))
    assert texto.endswith("\r\n") and "\n" not in texto.replace("\r\n", "")
    cal = icalendar.Calendar.from_ical(texto)
    [evento] = cal.walk("VEVENT")
    assert str(evento["SUMMARY"]) == "Vence: Aluguel, casa; dez"
    assert str(evento["UID"]) == "conta-1@racha.app"
    assert evento["DTSTART"].dt == date(2026, 12, 5)


# ---------- despachante ----------

@pytest.fixture
def com_aparelho(client, db):
    a = novo_usuario(client, "Ana", "ana@n.dev")
    db.add(InscricaoPush(usuario_id=a["id"], endpoint="https://push.exemplo.invalid/1", p256dh="x" * 30, auth="y" * 10, aparelho="Chrome"))
    db.flush()
    return a


def _lembrete(db, usuario_id, **extra):
    l = Lembrete(usuario_id=usuario_id, chave=extra.pop("chave", "k"), titulo="t", corpo="c", url="/",
                 agendado_para=datetime.now(UTC) - timedelta(minutes=1), **extra)
    db.add(l)
    db.flush()
    return l


def test_envio_com_sucesso(db, com_aparelho):
    l = _lembrete(db, com_aparelho["id"])
    enviados = []
    assert despachar(db, datetime.now(UTC), lambda ins, corpo: enviados.append(corpo))["enviado"] == 1
    assert l.status == "enviado" and '"titulo": "t"' in enviados[0]


def test_inscricao_morta_e_desativada(db, com_aparelho):
    l = _lembrete(db, com_aparelho["id"])

    def gone(ins, corpo):
        raise ErroEnvio(410, "gone")

    despachar(db, datetime.now(UTC), gone)
    assert l.status == "sem_destino"
    assert db.query(InscricaoPush).one().ativa is False


def test_falha_transitoria_reagenda_com_backoff_e_desiste(db, com_aparelho):
    l = _lembrete(db, com_aparelho["id"])

    def falha(ins, corpo):
        raise ErroEnvio(500, "erro do servidor de push")

    agora = datetime.now(UTC)
    despachar(db, agora, falha)
    assert (l.status, l.tentativas, l.proxima_tentativa) == ("pendente", 1, agora + timedelta(minutes=1))
    assert despachar(db, agora, falha).total() == 0  # ainda não chegou a hora da nova tentativa
    for _ in range(MAX_TENTATIVAS - 1):
        agora = l.proxima_tentativa
        despachar(db, agora, falha)
    assert (l.status, l.tentativas) == ("falhou", MAX_TENTATIVAS)


def test_conta_paga_antes_do_aviso_cancela(client, db, com_aparelho):
    cat = nova_categoria(client, com_aparelho)
    t = nova_transacao(client, com_aparelho, cat, data="2026-12-01", vencimento="2026-12-10")
    client.post(f"/transacoes/{t['id']}/pagar", headers=com_aparelho["headers"])
    l = _lembrete(db, com_aparelho["id"], ref_tipo="conta", ref_id=t["id"])
    despachar(db, datetime.now(UTC), lambda *a: None)
    assert l.status == "cancelado"


def test_planejamento_e_idempotente(client, db, com_aparelho):
    cat = nova_categoria(client, com_aparelho)
    hoje = datetime.now(FUSO).date()
    nova_transacao(client, com_aparelho, cat, data=hoje.isoformat(), vencimento=(hoje + timedelta(days=5)).isoformat())
    agora = datetime.now(UTC)
    assert planejar_usuario(db, com_aparelho["id"], agora) >= 1
    assert planejar_usuario(db, com_aparelho["id"], agora) == 0
    assert gravar_planejados(db, com_aparelho["id"], []) == 0


# ---------- API ----------

def test_inscricao_exige_push_configurado_e_faz_upsert(client, db, monkeypatch):
    a = novo_usuario(client, "Ana", "ana2@n.dev")
    b = novo_usuario(client, "Bia", "bia2@n.dev")
    corpo = {"endpoint": "https://push.exemplo.invalid/abc", "keys": {"p256dh": "p" * 40, "auth": "a" * 16}}
    monkeypatch.setattr(settings, "vapid_private_key", None)  # independe do .env da máquina
    assert client.post("/notificacoes/inscricoes", json=corpo, headers=a["headers"]).status_code == 503
    monkeypatch.setattr(settings, "vapid_public_key", "pub")
    monkeypatch.setattr(settings, "vapid_private_key", "priv")
    r = client.post("/notificacoes/inscricoes", json=corpo, headers={**a["headers"], "User-Agent": "Mozilla/5.0 (Linux; Android 14) Chrome/130"})
    assert r.status_code == 201 and r.json()["aparelho"] == "Chrome · Android"
    client.post("/notificacoes/inscricoes", json=corpo, headers=b["headers"])  # mesmo navegador, outra conta
    assert db.query(InscricaoPush).one().usuario_id == b["id"]
    assert client.get("/notificacoes/config", headers=b["headers"]).json() == {"push_ativo": True, "chave_publica": "pub", "aparelhos": 1}


def test_preferencias_validam_e_replanejam(client, db):
    a = novo_usuario(client, "Ana", "ana3@n.dev")
    assert client.get("/notificacoes/preferencias", headers=a["headers"]).json()["dias_antes"] == 3
    _lembrete(db, a["id"], chave="conta:1:D-3", ref_tipo="conta")
    r = client.put("/notificacoes/preferencias", json={"contas": True, "dias_antes": 1, "faturas": False, "acerto": True, "hora": 20}, headers=a["headers"])
    assert r.status_code == 200 and r.json()["hora"] == 20
    assert db.query(Lembrete).count() == 0  # pendentes antigos descartados para replanejar
    assert client.put("/notificacoes/preferencias", json={"contas": True, "dias_antes": 9, "faturas": True, "acerto": True, "hora": 9}, headers=a["headers"]).status_code == 422


def test_calendario_privado_revogavel_e_isolado(client, db):
    a = novo_usuario(client, "Ana", "ana4@n.dev")
    b = novo_usuario(client, "Bia", "bia4@n.dev")
    hoje = date.today()
    nova_transacao(client, a, nova_categoria(client, a, "Moradia"), descricao="Aluguel", valor="4800.00", data=hoje.isoformat(), vencimento=hoje.isoformat())
    nova_transacao(client, b, nova_categoria(client, b, "Moradia"), descricao="Escola", valor="900.00", data=hoje.isoformat(), vencimento=hoje.isoformat())
    link = client.post("/calendario/link", headers=a["headers"]).json()
    assert link["webcal"].startswith("webcal://")
    caminho = "/" + link["url"].split("/", 3)[3]
    r = client.get(caminho)
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/calendar")
    texto = r.text
    assert "Vence: Aluguel (R$ 4.800\\,00)" in texto and "Escola" not in texto
    assert db.query(Transacao).filter(Transacao.descricao == "Aluguel").count() == 1
    assert client.get("/calendario/token-invalido.ics").status_code == 404
    client.delete("/calendario/link", headers=a["headers"])
    assert client.get(caminho).status_code == 404


# ---------- protocolo Web Push de ponta a ponta (sem navegador) ----------

def test_webpush_criptografa_para_o_aparelho_e_assina_vapid(monkeypatch):
    """Faz o papel do navegador: decifra a mensagem (RFC 8291) e confere o JWT VAPID (RFC 8292)."""
    import base64
    import json as _json
    import os
    import time

    import http_ece
    import pywebpush
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature

    from app.notificacoes.servico import enviar_webpush

    def b64(d):
        return base64.urlsafe_b64encode(d).rstrip(b"=").decode()

    def unb64(s):
        return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))

    # Chaves do "aparelho" (o que o PushManager do navegador geraria).
    aparelho = ec.generate_private_key(ec.SECP256R1())
    auth = os.urandom(16)
    p256dh = aparelho.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    # Chaves VAPID do servidor (como scripts/gerar_vapid.py).
    vapid = ec.generate_private_key(ec.SECP256R1())
    vapid_pub = vapid.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    vapid_priv = vapid.private_bytes(serialization.Encoding.DER, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    monkeypatch.setattr(settings, "vapid_public_key", b64(vapid_pub))
    monkeypatch.setattr(settings, "vapid_private_key", b64(vapid_priv))

    capturado = {}

    class Resposta:
        status_code = 201
        text = ""

    def post(url, data=None, headers=None, timeout=None, **_):
        capturado.update(url=url, data=data, headers=headers)
        return Resposta()

    monkeypatch.setattr(pywebpush.requests, "post", post)
    corpo = _json.dumps({"titulo": "Aluguel vence amanhã", "corpo": "R$ 4.800,00"})
    enviar_webpush(InscricaoPush(endpoint="https://fcm.googleapis.com/fcm/send/abc", p256dh=b64(p256dh), auth=b64(auth)), corpo)

    # 1) Só o aparelho consegue ler a mensagem.
    assert capturado["headers"]["content-encoding"] == "aes128gcm"
    claro = http_ece.decrypt(capturado["data"], private_key=aparelho, auth_secret=auth, version="aes128gcm")
    assert _json.loads(claro) == _json.loads(corpo)

    # 2) O serviço de push consegue provar que o envio veio deste servidor.
    cabecalho = capturado["headers"]["authorization"]
    assert cabecalho.startswith("vapid t=") and f"k={b64(vapid_pub)}" in cabecalho
    jwt = cabecalho.split("t=")[1].split(",")[0]
    h, p, s = jwt.split(".")
    reivindicacoes = _json.loads(unb64(p))
    assert reivindicacoes["aud"] == "https://fcm.googleapis.com"
    assert reivindicacoes["exp"] > time.time()
    assinatura = unb64(s)
    r, s_ = int.from_bytes(assinatura[:32], "big"), int.from_bytes(assinatura[32:], "big")
    vapid.public_key().verify(encode_dss_signature(r, s_), f"{h}.{p}".encode(), ec.ECDSA(hashes.SHA256()))
