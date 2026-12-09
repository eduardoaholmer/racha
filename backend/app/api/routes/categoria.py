from typing import Annotated

from fastapi import APIRouter, Path, status

from app.api.deps import Sessao, UsuarioAtual
from app.models.categoria import Categoria
from app.models.enums import TipoTransacao
from app.schemas.categoria import CategoriaCreate, CategoriaResponse, CategoriaUpdate
from app.services import categoria

router = APIRouter(prefix="/categorias", tags=["Categorias"])
CategoriaId = Annotated[int, Path(gt=0, le=2_147_483_647)]


@router.post("/", response_model=CategoriaResponse, status_code=status.HTTP_201_CREATED)
def criar(dados: CategoriaCreate, db: Sessao, usuario: UsuarioAtual) -> Categoria:
    return categoria.criar(db, usuario.id, dados)


@router.get("/", response_model=list[CategoriaResponse])
def listar(db: Sessao, usuario: UsuarioAtual, tipo: TipoTransacao | None = None) -> list[Categoria]:
    return categoria.listar(db, usuario.id, tipo)


@router.get("/{categoria_id}", response_model=CategoriaResponse)
def obter(categoria_id: CategoriaId, db: Sessao, usuario: UsuarioAtual) -> Categoria:
    return categoria.obter(db, categoria_id, usuario.id)


@router.put("/{categoria_id}", response_model=CategoriaResponse)
def atualizar(
    categoria_id: CategoriaId, dados: CategoriaUpdate, db: Sessao, usuario: UsuarioAtual
) -> Categoria:
    return categoria.atualizar(db, categoria_id, usuario.id, dados)


@router.delete("/{categoria_id}", status_code=status.HTTP_204_NO_CONTENT)
def excluir(categoria_id: CategoriaId, db: Sessao, usuario: UsuarioAtual) -> None:
    categoria.excluir(db, categoria_id, usuario.id)
