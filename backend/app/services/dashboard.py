from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.enums import TipoTransacao
from app.models.transacao import Transacao
from app.repositories import dashboard
from app.schemas.dashboard import GastoPorCategoria, ResumoResponse


def resumo(db: Session, usuario_id: int, ano: int | None, mes: int | None) -> ResumoResponse:
    totais = dashboard.totais_por_tipo(db, usuario_id, ano, mes)
    receitas = totais.get(TipoTransacao.RECEITA, Decimal("0"))
    despesas = totais.get(TipoTransacao.DESPESA, Decimal("0"))
    return ResumoResponse(total_receitas=receitas, total_despesas=despesas, saldo=receitas - despesas)


def gastos_por_categoria(
    db: Session, usuario_id: int, ano: int | None, mes: int | None
) -> list[GastoPorCategoria]:
    gastos = dashboard.gastos_por_categoria(db, usuario_id, ano, mes)
    return [GastoPorCategoria(categoria=nome, total=total) for nome, total in gastos]


def ultimas(
    db: Session, usuario_id: int, limite: int, ano: int | None, mes: int | None
) -> list[Transacao]:
    return dashboard.ultimas_movimentacoes(db, usuario_id, limite, ano, mes)
