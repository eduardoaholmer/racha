import pytest
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.models import Usuario
from scripts import seed_demo
from tests.conftest import novo_usuario


@pytest.mark.parametrize("com_usuario", [False, True], ids=["banco-vazio", "com-usuario-real"])
def test_seed_se_vazio(client, db, monkeypatch, com_usuario):
    # A consulta do script precisa enxergar a mesma transação que a API usa neste teste.
    monkeypatch.setattr(seed_demo, "SessionLocal", sessionmaker(bind=db.get_bind(), join_transaction_mode="create_savepoint"))
    if com_usuario:
        novo_usuario(client, "Ana", "ana@exemplo.dev")

    seed_demo.main(["--se-vazio"])

    emails = set(db.scalars(select(Usuario.email)))
    assert emails == ({"ana@exemplo.dev"} if com_usuario else set(seed_demo.EMAILS))
