"""Tokens: só passam com assinatura, `exp` e `sub` numérico plausível."""
from datetime import UTC, datetime, timedelta

import jwt
import pytest

from app.core.config import settings
from app.core.security import criar_access_token, decodificar_access_token, hash_senha, verificar_senha
from tests.conftest import novo_usuario


def _token(**payload) -> str:
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def _exp(minutos: int = 5) -> datetime:
    return datetime.now(UTC) + timedelta(minutes=minutos)


def test_token_normal_vale():
    assert decodificar_access_token(criar_access_token(42)) == 42


@pytest.mark.parametrize("token", [
    _token(sub="42"),  # sem exp: nunca expiraria
    _token(exp=_exp()),  # sem sub
    _token(sub="42", exp=datetime.now(UTC) - timedelta(seconds=1)),  # expirado
    _token(sub="abc", exp=_exp()),
    _token(sub="-1", exp=_exp()),
    _token(sub="0", exp=_exp()),
    _token(sub="1e9", exp=_exp()),
    _token(sub="99999999999", exp=_exp()),  # além do INTEGER
    _token(sub=42, exp=_exp()),  # sub precisa ser string (RFC 7519)
    jwt.encode({"sub": "42", "exp": _exp()}, "outra-chave-qualquer-com-32-bytes!!", algorithm="HS256"),
    jwt.encode({"sub": "42", "exp": _exp()}, None, algorithm="none"),
    "nao-e-um-jwt",
])
def test_token_invalido_vira_none(token):
    assert decodificar_access_token(token) is None


def test_rota_protegida_responde_401_e_nao_500(client):
    for token in (_token(sub="1e9", exp=_exp()), _token(sub="42")):
        r = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 401


def test_senha_acima_do_limite_do_bcrypt_e_sempre_errada(client):
    h = hash_senha("senha12345")
    assert verificar_senha("senha12345", h)
    assert not verificar_senha("senha12345" + "x" * 80, h)
    novo_usuario(client, "Ana", "ana@token.dev")
    r = client.post("/auth/login", data={"username": "ana@token.dev", "password": "ç" * 100})
    assert r.status_code == 401
