from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_usuario, get_db
from app.crud.lar import (
    aceitar_convite,
    criar_convite,
    get_convite,
    get_lar_do_usuario,
    motivo_invalido,
    obter_ou_criar_lar,
)
from app.models.lar import Lar
from app.models.usuario import Usuario
from app.schemas.lar import ConviteInfo, ConviteResponse, LarResponse, LarUpdate, MembroResponse, MembroUpdate

router = APIRouter(prefix="/lar", tags=["Nossa casa"])


def resposta_do_lar(lar: Lar, usuario_id: int) -> LarResponse:
    return LarResponse(
        id=lar.id,
        nome=lar.nome,
        regra_divisao=lar.regra_divisao,
        meta_reserva=lar.meta_reserva,
        membros=[
            MembroResponse(usuario_id=m.usuario_id, nome=m.usuario.nome, cor=m.cor, eu=m.usuario_id == usuario_id)
            for m in lar.membros
        ],
    )


def _lar_ou_404(db: Session, usuario: Usuario) -> Lar:
    lar = get_lar_do_usuario(db, usuario.id)
    if lar is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Você ainda não faz parte de uma casa")
    return lar


@router.get("", response_model=LarResponse)
def obter(db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_usuario)):
    return resposta_do_lar(_lar_ou_404(db, usuario), usuario.id)


@router.put("", response_model=LarResponse)
def atualizar(dados: LarUpdate, db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_usuario)):
    lar = _lar_ou_404(db, usuario)
    lar.nome = dados.nome
    lar.regra_divisao = dados.regra_divisao
    lar.meta_reserva = dados.meta_reserva
    db.commit()
    db.refresh(lar)
    return resposta_do_lar(lar, usuario.id)


@router.put("/membros/eu", response_model=LarResponse)
def atualizar_minha_cor(
    dados: MembroUpdate, db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_usuario)
):
    lar = _lar_ou_404(db, usuario)
    for membro in lar.membros:
        if membro.usuario_id == usuario.id:
            membro.cor = dados.cor.lower()
    db.commit()
    db.refresh(lar)
    return resposta_do_lar(lar, usuario.id)


@router.post("/convites", response_model=ConviteResponse, status_code=status.HTTP_201_CREATED)
def convidar(db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_usuario)):
    lar = obter_ou_criar_lar(db, usuario.id)
    if len(lar.membros) >= 2:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Sua casa já está completa")
    return criar_convite(db, lar, usuario.id)


def _convite_ou_404(db: Session, codigo: str):
    convite = get_convite(db, codigo)
    if convite is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Convite não encontrado")
    return convite


@router.get("/convites/{codigo}", response_model=ConviteInfo)
def ver_convite(codigo: str, db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_usuario)):
    convite = _convite_ou_404(db, codigo)
    motivo = motivo_invalido(db, convite, usuario.id)
    return ConviteInfo(
        lar_nome=convite.lar.nome, convidado_por=convite.autor.nome, valido=motivo is None, motivo=motivo
    )


@router.post("/convites/{codigo}/aceitar", response_model=LarResponse)
def aceitar(codigo: str, db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_usuario)):
    convite = _convite_ou_404(db, codigo)
    motivo = motivo_invalido(db, convite, usuario.id)
    if motivo is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=motivo)
    return resposta_do_lar(aceitar_convite(db, convite, usuario.id), usuario.id)
