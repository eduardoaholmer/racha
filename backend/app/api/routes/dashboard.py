from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import PeriodoFiltro, Sessao, UsuarioAtual
from app.models.transacao import Transacao
from app.schemas.dashboard import GastoPorCategoria, ResumoResponse
from app.schemas.transacao import TransacaoResponse
from app.services import dashboard

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/resumo", response_model=ResumoResponse)
def resumo(db: Sessao, usuario: UsuarioAtual, periodo: PeriodoFiltro) -> ResumoResponse:
    return dashboard.resumo(db, usuario.id, periodo.ano, periodo.mes)


@router.get("/gastos-por-categoria", response_model=list[GastoPorCategoria])
def gastos_categoria(db: Sessao, usuario: UsuarioAtual, periodo: PeriodoFiltro) -> list[GastoPorCategoria]:
    return dashboard.gastos_por_categoria(db, usuario.id, periodo.ano, periodo.mes)


@router.get("/ultimas-movimentacoes", response_model=list[TransacaoResponse])
def ultimas(
    db: Sessao,
    usuario: UsuarioAtual,
    periodo: PeriodoFiltro,
    limite: Annotated[int, Query(ge=1, le=100)] = 10,
) -> list[Transacao]:
    return dashboard.ultimas(db, usuario.id, limite, periodo.ano, periodo.mes)
