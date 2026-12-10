from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_escopo
from app.crud.categoria import (
    atualizar_categoria,
    criar_categoria,
    deletar_categoria,
    existe_categoria_com_nome,
    get_categoria,
    listar_categorias,
)
from app.crud.escopo import Escopo
from app.models.enums import TipoTransacao
from app.schemas.categoria import CategoriaCreate, CategoriaResponse, CategoriaUpdate

router = APIRouter(prefix="/categorias", tags=["Categorias"])

SEM_LAR = "Você ainda não faz parte de uma casa compartilhada"


def _obter_categoria_ou_404(db: Session, categoria_id: int, escopo: Escopo):
    categoria = get_categoria(db, categoria_id, escopo)
    if categoria is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Categoria não encontrada")
    return categoria


@router.post("/", response_model=CategoriaResponse, status_code=status.HTTP_201_CREATED)
def criar(dados: CategoriaCreate, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    if dados.da_casa and escopo.lar_id is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=SEM_LAR)
    if existe_categoria_com_nome(db, escopo, dados.nome, dados.tipo):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Categoria já cadastrada")
    try:
        return criar_categoria(db, escopo, dados)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Categoria já cadastrada") from None


@router.get("/", response_model=list[CategoriaResponse])
def listar(tipo: TipoTransacao | None = None, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    return listar_categorias(db, escopo, tipo)


@router.get("/{categoria_id}", response_model=CategoriaResponse)
def obter(categoria_id: int, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    return _obter_categoria_ou_404(db, categoria_id, escopo)


@router.put("/{categoria_id}", response_model=CategoriaResponse)
def atualizar(
    categoria_id: int, dados: CategoriaUpdate, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)
):
    categoria = _obter_categoria_ou_404(db, categoria_id, escopo)
    if existe_categoria_com_nome(db, escopo, dados.nome, categoria.tipo, ignorar_id=categoria.id):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Categoria já cadastrada")
    return atualizar_categoria(db, categoria, dados)


@router.delete("/{categoria_id}", status_code=status.HTTP_204_NO_CONTENT)
def deletar(categoria_id: int, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    categoria = _obter_categoria_ou_404(db, categoria_id, escopo)
    try:
        deletar_categoria(db, categoria)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Não é possível excluir uma categoria com transações ou contas fixas vinculadas",
        ) from None
