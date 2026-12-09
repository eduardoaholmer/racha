from datetime import date
from decimal import Decimal

from sqlalchemy import Integer, cast, extract, func
from sqlalchemy.orm import Session, joinedload

from app.models.categoria import Categoria
from app.models.enums import TipoTransacao
from app.models.transacao import Transacao
from app.repositories.utils import filtrar_por_mes


def totais_por_tipo(
    db: Session, usuario_id: int, ano: int | None, mes: int | None
) -> dict[TipoTransacao, Decimal]:
    query = db.query(Transacao.tipo, func.sum(Transacao.valor)).filter(Transacao.usuario_id == usuario_id)
    query = filtrar_por_mes(query, Transacao.data, ano, mes)
    return dict(query.group_by(Transacao.tipo).all())


def gastos_por_categoria(db: Session, usuario_id: int, ano: int | None, mes: int | None) -> list[tuple[str, Decimal]]:
    query = (
        db.query(Categoria.nome, func.sum(Transacao.valor))
        .join(Transacao, Transacao.categoria_id == Categoria.id)
        .filter(Transacao.usuario_id == usuario_id, Transacao.tipo == TipoTransacao.DESPESA)
    )
    query = filtrar_por_mes(query, Transacao.data, ano, mes)
    linhas = query.group_by(Categoria.nome).order_by(func.sum(Transacao.valor).desc()).all()
    return [(nome, total) for nome, total in linhas]


def ultimas_movimentacoes(
    db: Session, usuario_id: int, limite: int, ano: int | None, mes: int | None
) -> list[Transacao]:
    query = (
        db.query(Transacao)
        .options(joinedload(Transacao.categoria))
        .filter(Transacao.usuario_id == usuario_id)
    )
    query = filtrar_por_mes(query, Transacao.data, ano, mes)
    return query.order_by(Transacao.data.desc(), Transacao.id.desc()).limit(limite).all()


def totais_mensais(
    db: Session, usuario_id: int, inicio: date, fim: date
) -> list[tuple[int, int, TipoTransacao, Decimal]]:
    ano = cast(extract("year", Transacao.data), Integer)
    mes = cast(extract("month", Transacao.data), Integer)
    query = (
        db.query(ano, mes, Transacao.tipo, func.sum(Transacao.valor))
        .filter(Transacao.usuario_id == usuario_id, Transacao.data >= inicio, Transacao.data <= fim)
        .group_by(ano, mes, Transacao.tipo)
    )
    return [(linha_ano, linha_mes, tipo, total) for linha_ano, linha_mes, tipo, total in query.all()]
