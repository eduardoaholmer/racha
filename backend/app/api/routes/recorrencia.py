from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_escopo
from app.crud.cartao import get_cartao
from app.crud.categoria import get_categoria
from app.crud.escopo import Escopo
from app.crud.recorrencia import (
    atualizar_recorrencia,
    criar_recorrencia,
    deletar_recorrencia,
    get_recorrencia,
    listar_recorrencias,
)
from app.models.enums import TipoTransacao
from app.schemas.recorrencia import RecorrenciaCreate, RecorrenciaResponse

router = APIRouter(prefix="/recorrencias", tags=["Contas fixas"])


def _erro(detalhe: str, codigo: int = status.HTTP_400_BAD_REQUEST) -> HTTPException:
    return HTTPException(status_code=codigo, detail=detalhe)


def _validar(db: Session, dados: RecorrenciaCreate, escopo: Escopo):
    categoria = get_categoria(db, dados.categoria_id, escopo)
    if categoria is None:
        raise _erro("Categoria inválida")
    if dados.da_casa and escopo.lar_id is None:
        raise _erro("Você ainda não faz parte de uma casa compartilhada")
    if dados.pago_por is not None and not escopo.pode_pagar(dados.pago_por):
        raise _erro("Quem paga precisa ser você ou alguém da sua casa")
    if dados.cartao_id is not None:
        if get_cartao(db, dados.cartao_id, escopo) is None:
            raise _erro("Cartão inválido")
        if categoria.tipo != TipoTransacao.DESPESA:
            raise _erro("Só despesas podem ser lançadas no cartão")
    return categoria


def _obter_ou_404(db: Session, rec_id: int, escopo: Escopo):
    rec = get_recorrencia(db, rec_id, escopo)
    if rec is None:
        raise _erro("Conta fixa não encontrada", status.HTTP_404_NOT_FOUND)
    return rec


@router.get("", response_model=list[RecorrenciaResponse])
def listar(tipo: TipoTransacao | None = None, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    return listar_recorrencias(db, escopo, tipo)


@router.post("", response_model=RecorrenciaResponse, status_code=status.HTTP_201_CREATED)
def criar(dados: RecorrenciaCreate, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    return criar_recorrencia(db, escopo, dados, _validar(db, dados, escopo))


@router.put("/{rec_id}", response_model=RecorrenciaResponse)
def atualizar(
    rec_id: int, dados: RecorrenciaCreate, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)
):
    rec = _obter_ou_404(db, rec_id, escopo)
    return atualizar_recorrencia(db, rec, dados, escopo, _validar(db, dados, escopo), date.today())


@router.delete("/{rec_id}", status_code=status.HTTP_204_NO_CONTENT)
def deletar(rec_id: int, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    deletar_recorrencia(db, _obter_ou_404(db, rec_id, escopo), date.today())
