import os

import psycopg2
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

_BASE_URL = os.environ["DATABASE_URL"]
_PREFIXO, _NOME = _BASE_URL.rsplit("/", 1)
TEST_DB = f"{_NOME}_test"
TEST_URL = f"{_PREFIXO}/{TEST_DB}"
os.environ["DATABASE_URL"] = TEST_URL

from fastapi.testclient import TestClient  # noqa: E402

from app import models as _models  # noqa: E402,F401
from app.api.deps import get_db  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.main import app as fastapi_app  # noqa: E402


def _garantir_banco_de_teste() -> None:
    conn = psycopg2.connect(_BASE_URL)
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (TEST_DB,))
        if cur.fetchone() is None:
            cur.execute(f'CREATE DATABASE "{TEST_DB}"')
    conn.close()


@pytest.fixture(scope="session")
def engine():
    _garantir_banco_de_teste()
    eng = create_engine(TEST_URL)
    Base.metadata.drop_all(eng)
    Base.metadata.create_all(eng)
    yield eng
    eng.dispose()


@pytest.fixture
def db(engine):
    conn = engine.connect()
    trans = conn.begin()
    session = Session(bind=conn, join_transaction_mode="create_savepoint")
    yield session
    session.close()
    trans.rollback()
    conn.close()


@pytest.fixture(autouse=True)
def _limite_de_taxa_zerado():
    # O limitador é global ao processo: cada teste começa com a janela vazia.
    from app.core.middleware import limitador

    limitador.limpar()
    yield
    limitador.limpar()


@pytest.fixture
def client(db):
    fastapi_app.dependency_overrides[get_db] = lambda: db
    with TestClient(fastapi_app) as c:
        yield c
    fastapi_app.dependency_overrides.clear()


def novo_usuario(client, nome: str, email: str, senha: str = "senha12345") -> dict:
    r = client.post("/auth/register", json={"nome": nome, "email": email, "senha": senha})
    assert r.status_code == 201, r.text
    token = client.post("/auth/login", data={"username": email, "password": senha}).json()["access_token"]
    return {"id": r.json()["id"], "headers": {"Authorization": f"Bearer {token}"}}


def juntar_no_lar(db, *usuario_ids: int) -> int:
    from app.models import Lar, LarMembro
    from app.models.lar import COR_PRIMEIRO_MEMBRO, COR_SEGUNDO_MEMBRO

    lar = Lar(nome="Nossa casa")
    db.add(lar)
    db.flush()
    for i, uid in enumerate(usuario_ids):
        db.add(LarMembro(lar_id=lar.id, usuario_id=uid, cor=COR_PRIMEIRO_MEMBRO if i == 0 else COR_SEGUNDO_MEMBRO))
    db.flush()
    return lar.id


def nova_categoria(client, usuario, nome="Mercado", tipo="DESPESA", **extra) -> int:
    r = client.post("/categorias/", json={"nome": nome, "tipo": tipo, **extra}, headers=usuario["headers"])
    assert r.status_code == 201, r.text
    return r.json()["id"]


def nova_transacao(client, usuario, categoria_id, valor="100.00", data="2026-12-03", **extra) -> dict:
    corpo = {"descricao": extra.pop("descricao", "Lançamento"), "valor": valor, "data": data, "categoria_id": categoria_id, **extra}
    r = client.post("/transacoes/", json=corpo, headers=usuario["headers"])
    assert r.status_code == 201, r.text
    return r.json()
