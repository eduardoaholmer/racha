from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import competencia_opcional, get_db, get_escopo
from app.crud.dashboard import calcular_resumo, gastos_por_categoria, ultimas_movimentacoes
from app.crud.escopo import Escopo
from app.schemas.dashboard import GastoPorCategoria, ResumoResponse
from app.schemas.transacao import TransacaoResponse

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/resumo", response_model=ResumoResponse)
def resumo(
    competencia: date | None = Depends(competencia_opcional),
    db: Session = Depends(get_db),
    escopo: Escopo = Depends(get_escopo),
):
    return calcular_resumo(db, escopo, competencia)


@router.get("/gastos-por-categoria", response_model=list[GastoPorCategoria])
def gastos_categoria(
    competencia: date | None = Depends(competencia_opcional),
    db: Session = Depends(get_db),
    escopo: Escopo = Depends(get_escopo),
):
    return gastos_por_categoria(db, escopo, competencia)


@router.get("/ultimas-movimentacoes", response_model=list[TransacaoResponse])
def ultimas(limite: int = 10, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    return ultimas_movimentacoes(db, escopo, limite)
