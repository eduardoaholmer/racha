from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import competencia_obrigatoria, get_db, get_escopo
from app.crud.cartao import get_cartao, listar_cartoes
from app.crud.escopo import Escopo
from app.crud.fatura import compras_da_fatura as compras_da_fatura_db
from app.crud.fatura import desfazer_pagamento, fatura_do_mes, pagar_fatura, resumo_do_cartao
from app.models.cartao import Cartao
from app.schemas.cartao import CartaoCreate, CartaoResponse, CartoesResumo, FaturaResumo
from app.schemas.transacao import TransacaoResponse
from app.services.datas import parse_mes, somar_meses
from app.services.dinheiro import ZERO
from app.services.recorrencias import gerar_meses

router = APIRouter(prefix="/cartoes", tags=["Cartões"])
faturas_router = APIRouter(prefix="/faturas", tags=["Cartões"])


def _do_titular_ou_404(db: Session, cartao_id: int, escopo: Escopo) -> Cartao:
    cartao = get_cartao(db, cartao_id, escopo)
    if cartao is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cartão não encontrado")
    if cartao.usuario_id != escopo.usuario_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Só o titular pode alterar o cartão")
    return cartao


def _aplicar(cartao: Cartao, dados: CartaoCreate, escopo: Escopo) -> None:
    if dados.da_casa and escopo.lar_id is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Você ainda não faz parte de uma casa compartilhada")
    cartao.nome = dados.nome
    cartao.cor = dados.cor.lower()
    cartao.limite = dados.limite
    cartao.dia_fechamento = dados.dia_fechamento
    cartao.dia_vencimento = dados.dia_vencimento
    cartao.lar_id = escopo.lar_id if dados.da_casa else None


@router.get("", response_model=list[CartaoResponse])
def listar(db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    return listar_cartoes(db, escopo)


@router.get("/resumo", response_model=CartoesResumo)
def resumo(
    competencia: date = Depends(competencia_obrigatoria),
    db: Session = Depends(get_db),
    escopo: Escopo = Depends(get_escopo),
):
    gerar_meses(db, escopo, [somar_meses(competencia, i) for i in range(3)])
    hoje = date.today()
    cartoes = [resumo_do_cartao(db, c, competencia, hoje) for c in listar_cartoes(db, escopo)]
    return CartoesResumo(total_mes=sum((c.fatura.valor for c in cartoes), ZERO), cartoes=cartoes)


@router.post("", response_model=CartaoResponse, status_code=status.HTTP_201_CREATED)
def criar(dados: CartaoCreate, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    cartao = Cartao(usuario_id=escopo.usuario_id)
    _aplicar(cartao, dados, escopo)
    db.add(cartao)
    db.commit()
    db.refresh(cartao)
    return cartao


@router.put("/{cartao_id}", response_model=CartaoResponse)
def atualizar(cartao_id: int, dados: CartaoCreate, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    cartao = _do_titular_ou_404(db, cartao_id, escopo)
    _aplicar(cartao, dados, escopo)
    db.commit()
    db.refresh(cartao)
    return cartao


@router.delete("/{cartao_id}", status_code=status.HTTP_204_NO_CONTENT)
def deletar(cartao_id: int, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    cartao = _do_titular_ou_404(db, cartao_id, escopo)
    try:
        db.delete(cartao)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="O cartão tem compras lançadas e não pode ser excluído") from None


def _cartao_e_mes(db: Session, cartao_id: int, mes: str, escopo: Escopo) -> tuple[Cartao, date]:
    cartao = get_cartao(db, cartao_id, escopo)
    if cartao is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cartão não encontrado")
    try:
        return cartao, parse_mes(mes)
    except ValueError as erro:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(erro)) from erro


@faturas_router.get("/{cartao_id}/{mes}", response_model=list[TransacaoResponse])
def compras_da_fatura(cartao_id: int, mes: str, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    cartao, comp = _cartao_e_mes(db, cartao_id, mes, escopo)
    gerar_meses(db, escopo, [comp])
    return compras_da_fatura_db(db, cartao.id, comp)


@faturas_router.post("/{cartao_id}/{mes}/pagar", response_model=FaturaResumo)
def pagar(cartao_id: int, mes: str, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    cartao, comp = _cartao_e_mes(db, cartao_id, mes, escopo)
    pagar_fatura(db, cartao, comp, date.today())
    return fatura_do_mes(db, cartao, comp, date.today())


@faturas_router.delete("/{cartao_id}/{mes}/pagar", response_model=FaturaResumo)
def despagar(cartao_id: int, mes: str, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    cartao, comp = _cartao_e_mes(db, cartao_id, mes, escopo)
    desfazer_pagamento(db, cartao, comp)
    return fatura_do_mes(db, cartao, comp, date.today())
