from calendar import monthrange
from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.enums import TipoTransacao
from app.models.transacao import Transacao
from app.repositories import dashboard
from app.schemas.dashboard import EvolucaoMensal, GastoPorCategoria, ResumoResponse

ZERO = Decimal("0.00")


def resumo(db: Session, usuario_id: int, ano: int | None, mes: int | None) -> ResumoResponse:
    totais = dashboard.totais_por_tipo(db, usuario_id, ano, mes)
    receitas = totais.get(TipoTransacao.RECEITA, ZERO)
    despesas = totais.get(TipoTransacao.DESPESA, ZERO)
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


def evolucao(
    db: Session, usuario_id: int, ano: int | None, mes: int | None, meses: int, hoje: date | None = None
) -> list[EvolucaoMensal]:
    if ano is None or mes is None:
        referencia = hoje or date.today()
        ano, mes = referencia.year, referencia.month
    periodos = [_deslocar_mes(ano, mes, -deslocamento) for deslocamento in reversed(range(meses))]
    periodos = [(periodo_ano, periodo_mes) for periodo_ano, periodo_mes in periodos if periodo_ano >= 1]
    inicio = date(*periodos[0], 1)
    fim = date(ano, mes, monthrange(ano, mes)[1])

    totais: dict[tuple[int, int], dict[TipoTransacao, Decimal]] = {}
    for linha_ano, linha_mes, tipo, total in dashboard.totais_mensais(db, usuario_id, inicio, fim):
        totais.setdefault((linha_ano, linha_mes), {})[tipo] = total

    serie = []
    for periodo in periodos:
        receitas = totais.get(periodo, {}).get(TipoTransacao.RECEITA, ZERO)
        despesas = totais.get(periodo, {}).get(TipoTransacao.DESPESA, ZERO)
        serie.append(
            EvolucaoMensal(
                ano=periodo[0],
                mes=periodo[1],
                total_receitas=receitas,
                total_despesas=despesas,
                saldo=receitas - despesas,
            )
        )
    return serie


def _deslocar_mes(ano: int, mes: int, deslocamento: int) -> tuple[int, int]:
    indice = ano * 12 + (mes - 1) + deslocamento
    return indice // 12, indice % 12 + 1
