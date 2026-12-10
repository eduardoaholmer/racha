from datetime import date
from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.crud.escopo import Escopo, filtro_visivel
from app.models.categoria import Categoria
from app.models.enums import TipoTransacao
from app.models.transacao import Transacao
from app.schemas.dashboard import GastoPorCategoria, ResumoResponse


def _base(query, escopo: Escopo, competencia: date | None):
    query = query.filter(filtro_visivel(Transacao, escopo), Transacao.pulada.is_(False))
    if competencia is not None:
        query = query.filter(Transacao.competencia == competencia)
    return query


def calcular_resumo(db: Session, escopo: Escopo, competencia: date | None) -> ResumoResponse:
    query = _base(db.query(Transacao.tipo, func.sum(Transacao.valor)), escopo, competencia)
    totais = dict(query.group_by(Transacao.tipo).all())

    total_receitas = totais.get(TipoTransacao.RECEITA, Decimal("0"))
    total_despesas = totais.get(TipoTransacao.DESPESA, Decimal("0"))
    return ResumoResponse(
        total_receitas=total_receitas,
        total_despesas=total_despesas,
        saldo=total_receitas - total_despesas,
    )


def gastos_por_categoria(db: Session, escopo: Escopo, competencia: date | None) -> list[GastoPorCategoria]:
    query = (
        db.query(Categoria.nome, func.sum(Transacao.valor))
        .join(Transacao, Transacao.categoria_id == Categoria.id)
        .filter(Transacao.tipo == TipoTransacao.DESPESA)
    )
    query = _base(query, escopo, competencia)
    resultado = query.group_by(Categoria.nome).order_by(func.sum(Transacao.valor).desc()).all()
    return [GastoPorCategoria(categoria=nome, total=total) for nome, total in resultado]


def ultimas_movimentacoes(db: Session, escopo: Escopo, limite: int = 10) -> list[Transacao]:
    return (
        _base(db.query(Transacao), escopo, None)
        .options(joinedload(Transacao.categoria))
        .order_by(Transacao.data.desc(), Transacao.id.desc())
        .limit(limite)
        .all()
    )
