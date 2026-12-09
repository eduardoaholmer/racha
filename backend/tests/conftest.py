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

from app.api.deps import get_db  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.main import app as fastapi_app  # noqa: E402
from app import models as _models  # noqa: E402,F401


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
