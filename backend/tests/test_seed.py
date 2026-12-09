from datetime import date

from sqlalchemy import func, select


def test_seed_cria_historico_de_seis_meses_sem_datas_futuras(client, db_session):
    from app.models import Transacao
    from app.seed import EMAIL_DEMO, SENHA_DEMO, criar_demonstracao

    hoje = date(2026, 3, 9)
    assert criar_demonstracao(db_session, hoje) is True
    db_session.commit()

    datas = db_session.scalars(select(Transacao.data)).all()
    assert len(datas) == 84
    assert max(datas) <= hoje
    assert min(datas) >= date(2025, 10, 1)
    assert db_session.scalar(select(func.count(func.distinct(func.date_trunc("month", Transacao.data))))) == 6
    assert len({data for data in datas if data.month == 3}) > 3

    login = client.post("/auth/login", data={"username": EMAIL_DEMO, "password": SENHA_DEMO})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    assert client.get("/dashboard/resumo?ano=2026&mes=3", headers=headers).json() == {
        "total_receitas": "7150.00",
        "total_despesas": "3968.75",
        "saldo": "3181.25",
    }
    evolucao = client.get("/dashboard/evolucao?ano=2026&mes=3", headers=headers).json()
    assert [(item["ano"], item["mes"]) for item in evolucao] == [
        (2025, 10), (2025, 11), (2025, 12), (2026, 1), (2026, 2), (2026, 3),
    ]
    assert all(item["total_receitas"] != "0.00" for item in evolucao)


def test_seed_no_primeiro_dia_do_mes_nao_cria_datas_futuras(db_session):
    from app.models import Transacao
    from app.seed import criar_demonstracao

    hoje = date(2026, 3, 1)
    assert criar_demonstracao(db_session, hoje) is True
    db_session.flush()
    assert db_session.scalar(select(func.max(Transacao.data))) == hoje


def test_seed_preserva_conta_existente(db_session):
    from app.seed import criar_demonstracao

    assert criar_demonstracao(db_session, date(2026, 3, 9)) is True
    db_session.commit()
    assert criar_demonstracao(db_session, date(2026, 4, 9)) is False
