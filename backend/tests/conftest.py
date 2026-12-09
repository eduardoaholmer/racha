import os
from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Connection, create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session


@pytest.fixture(scope="session")
def test_engine():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.fail("Defina TEST_DATABASE_URL apontando para um PostgreSQL de teste.")
    database = make_url(url)
    if database.get_backend_name() != "postgresql" or not (database.database or "").endswith("_test"):
        pytest.fail("Use um PostgreSQL com nome de banco terminado em _test.")

    with pytest.MonkeyPatch.context() as config:
        config.setenv("DATABASE_URL", url)
        config.setenv("SECRET_KEY", "chave-exclusiva-dos-testes-de-integracao-1234567890")
        command.upgrade(Config("alembic.ini"), "head")
        engine = create_engine(database)
        try:
            yield engine
        finally:
            engine.dispose()


@pytest.fixture
def connection(test_engine) -> Iterator[Connection]:
    with test_engine.connect() as conexao:
        transaction = conexao.begin()
        try:
            yield conexao
        finally:
            transaction.rollback()


@pytest.fixture
def db_session(connection) -> Iterator[Session]:
    with Session(bind=connection, join_transaction_mode="create_savepoint") as session:
        yield session


@pytest.fixture
def client(connection) -> Iterator[TestClient]:
    from app.api.deps import get_db
    from app.main import app

    def test_session():
        with Session(bind=connection, join_transaction_mode="create_savepoint") as session:
            yield session

    app.dependency_overrides[get_db] = test_session
    try:
        with TestClient(app) as api:
            yield api
    finally:
        app.dependency_overrides.pop(get_db, None)


@pytest.fixture
def autenticar(client):
    def obter_headers(email="pessoa@example.com", senha="SenhaFicticia123"):
        resposta = client.post(
            "/auth/register",
            json={"email": email, "nome": "Pessoa Teste", "senha": senha},
        )
        assert resposta.status_code == 201, resposta.text
        login = client.post("/auth/login", data={"username": email, "password": senha})
        assert login.status_code == 200, login.text
        return {"Authorization": f"Bearer {login.json()['access_token']}"}

    return obter_headers
