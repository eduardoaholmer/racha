from datetime import datetime, timedelta, timezone

import jwt
import pytest


def test_cadastro_login_e_conflito(client, autenticar):
    headers = autenticar()
    pessoa = client.get("/auth/me", headers=headers)
    assert pessoa.status_code == 200
    assert pessoa.json()["email"] == "pessoa@example.com"
    assert "senha_hash" not in pessoa.json()
    duplicado = client.post(
        "/auth/register",
        json={"nome": "Outra Pessoa", "email": "pessoa@example.com", "senha": "SenhaFicticia123"},
    )
    assert duplicado.status_code == 409


def test_login_invalido_retorna_401(client, autenticar):
    autenticar()
    resposta = client.post(
        "/auth/login",
        data={"username": "pessoa@example.com", "password": "senha errada"},
    )
    assert resposta.status_code == 401
    assert resposta.headers["WWW-Authenticate"] == "Bearer"


def test_rota_privada_sem_token(client):
    assert client.get("/auth/me").status_code == 401


@pytest.mark.parametrize("tipo", ["expirado", "sem_exp", "sem_sub", "sub_invalido", "assinatura_invalida"])
def test_token_invalido_retorna_401(client, autenticar, tipo):
    from app.core.config import settings

    headers = autenticar()
    usuario_id = client.get("/auth/me", headers=headers).json()["id"]
    agora = datetime.now(timezone.utc)
    claims = {"sub": str(usuario_id), "exp": agora + timedelta(minutes=5)}
    chave = settings.secret_key
    if tipo == "expirado":
        claims["exp"] = agora - timedelta(minutes=5)
    elif tipo == "sem_exp":
        del claims["exp"]
    elif tipo == "sem_sub":
        del claims["sub"]
    elif tipo == "sub_invalido":
        claims["sub"] = "sem-id"
    else:
        chave = "outra-chave-exclusiva-dos-testes-de-integracao"

    token = jwt.encode(claims, chave, algorithm=settings.algorithm)
    resposta = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resposta.status_code == 401
    assert resposta.headers["WWW-Authenticate"] == "Bearer"


def test_cadastro_rejeita_senha_com_mais_de_72_bytes(client):
    resposta = client.post(
        "/auth/register",
        json={"nome": "Pessoa Teste", "email": "pessoa@example.com", "senha": "é" * 37},
    )
    assert resposta.status_code == 422


def test_email_ignora_maiusculas_no_cadastro_e_no_login(client):
    cadastro = client.post(
        "/auth/register",
        json={"nome": "Pessoa Teste", "email": "Pessoa.Teste@Example.com", "senha": "SenhaFicticia123"},
    )
    assert cadastro.status_code == 201
    assert cadastro.json()["email"] == "pessoa.teste@example.com"

    login = client.post(
        "/auth/login",
        data={"username": "PESSOA.teste@example.com", "password": "SenhaFicticia123"},
    )
    assert login.status_code == 200

    repetido = client.post(
        "/auth/register",
        json={"nome": "Outra Pessoa", "email": "pessoa.teste@EXAMPLE.com", "senha": "SenhaFicticia123"},
    )
    assert repetido.status_code == 409
