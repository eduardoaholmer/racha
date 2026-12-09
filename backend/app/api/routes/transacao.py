from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import competencia_opcional, get_db, get_escopo
from app.crud.cartao import get_cartao
from app.crud.categoria import get_categoria
from app.crud.escopo import Escopo
from app.crud.transacao import (
    atualizar_transacao,
    criar_transacao,
    deletar_transacao,
    get_por_client_id,
    get_transacao,
    listar_transacoes,
    marcar_pagamento,
)
from app.models.enums import TipoTransacao
from app.services.recorrencias import gerar_mes
from app.schemas.transacao import TransacaoCreate, TransacaoResponse, TransacaoUpdate

router = APIRouter(prefix="/transacoes", tags=["Transações"])


def _erro(detalhe: str, codigo: int = status.HTTP_400_BAD_REQUEST) -> HTTPException:
    return HTTPException(status_code=codigo, detail=detalhe)


def _validar(db: Session, dados: TransacaoCreate, escopo: Escopo):
    categoria = get_categoria(db, dados.categoria_id, escopo)
    if categoria is None:
        raise _erro("Categoria inválida")
    if dados.da_casa and escopo.lar_id is None:
        raise _erro("Você ainda não faz parte de uma casa compartilhada")
    if dados.pago_por is not None and not escopo.pode_pagar(dados.pago_por):
        raise _erro("Quem paga precisa ser você ou alguém da sua casa")
    cartao = None
    if dados.cartao_id is not None:
        cartao = get_cartao(db, dados.cartao_id, escopo)
        if cartao is None:
            raise _erro("Cartão inválido")
        if categoria.tipo != TipoTransacao.DESPESA:
            raise _erro("Só despesas podem ser lançadas no cartão")
    if dados.parcelas > 1 and cartao is None:
        raise _erro("Parcelamento só existe em compras no cartão")
    return categoria, cartao


def _obter_ou_404(db: Session, transacao_id: int, escopo: Escopo):
    transacao = get_transacao(db, transacao_id, escopo)
    if transacao is None:
        raise _erro("Transação não encontrada", status.HTTP_404_NOT_FOUND)
    return transacao


@router.post("/", response_model=TransacaoResponse, status_code=status.HTTP_201_CREATED)
def criar(
    dados: TransacaoCreate,
    response: Response,
    db: Session = Depends(get_db),
    escopo: Escopo = Depends(get_escopo),
):
    """Com `client_id`, a criação é idempotente: reenviar devolve o lançamento já criado (200)."""
    if dados.client_id is not None:
        existente = _ja_enviado(db, dados.client_id, escopo, response)
        if existente is not None:
            return existente
    categoria, cartao = _validar(db, dados, escopo)
    try:
        return criar_transacao(db, escopo, dados, categoria, cartao)
    except IntegrityError:
        # Dois envios simultâneos com a mesma chave: o segundo perde a corrida e devolve o do primeiro.
        db.rollback()
        existente = _ja_enviado(db, dados.client_id, escopo, response) if dados.client_id else None
        if existente is None:
            raise
        return existente


def _ja_enviado(db: Session, client_id, escopo: Escopo, response: Response):
    existente = get_por_client_id(db, client_id)
    if existente is None:
        return None
    if existente.usuario_id != escopo.usuario_id:
        raise _erro("Identificador de envio já usado", status.HTTP_409_CONFLICT)
    response.status_code = status.HTTP_200_OK
    return existente


@router.get("/", response_model=list[TransacaoResponse])
def listar(
    tipo: TipoTransacao | None = None,
    categoria_id: int | None = None,
    cartao_id: int | None = None,
    competencia: date | None = Depends(competencia_opcional),
    db: Session = Depends(get_db),
    escopo: Escopo = Depends(get_escopo),
):
    if competencia is not None:
        gerar_mes(db, escopo, competencia)
    return listar_transacoes(db, escopo, tipo, categoria_id, competencia, cartao_id)


@router.get("/{transacao_id}", response_model=TransacaoResponse)
def obter(transacao_id: int, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    return _obter_ou_404(db, transacao_id, escopo)


@router.put("/{transacao_id}", response_model=TransacaoResponse)
def atualizar(
    transacao_id: int, dados: TransacaoUpdate, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)
):
    transacao = _obter_ou_404(db, transacao_id, escopo)
    categoria, cartao = _validar(db, dados.model_copy(update={"parcelas": 1}), escopo)
    return atualizar_transacao(db, transacao, dados, escopo, categoria, cartao)


@router.delete("/{transacao_id}", status_code=status.HTTP_204_NO_CONTENT)
def deletar(transacao_id: int, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    deletar_transacao(db, _obter_ou_404(db, transacao_id, escopo))


@router.post("/{transacao_id}/pagar", response_model=TransacaoResponse)
def pagar(transacao_id: int, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    return marcar_pagamento(db, _obter_ou_404(db, transacao_id, escopo), date.today())


@router.delete("/{transacao_id}/pagar", response_model=TransacaoResponse)
def despagar(transacao_id: int, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    transacao = _obter_ou_404(db, transacao_id, escopo)
    if transacao.vencimento is None:
        raise _erro("Só contas com vencimento podem voltar a ficar em aberto")
    return marcar_pagamento(db, transacao, None)
