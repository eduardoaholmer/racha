from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.categoria import Categoria
from app.models.enums import TipoTransacao
from app.repositories import categoria as categorias
from app.schemas.categoria import CategoriaCreate, CategoriaUpdate
from app.services.erros import Conflito, NaoEncontrado


def listar(db: Session, usuario_id: int, tipo: TipoTransacao | None) -> list[Categoria]:
    return categorias.listar_categorias(db, usuario_id, tipo)


def obter(db: Session, categoria_id: int, usuario_id: int) -> Categoria:
    categoria = categorias.get_categoria(db, categoria_id, usuario_id)
    if categoria is None:
        raise NaoEncontrado("Categoria não encontrada")
    return categoria


def criar(db: Session, usuario_id: int, dados: CategoriaCreate) -> Categoria:
    categoria = categorias.criar_categoria(db, usuario_id, dados)
    return _salvar(db, categoria)


def atualizar(db: Session, categoria_id: int, usuario_id: int, dados: CategoriaUpdate) -> Categoria:
    categoria = obter(db, categoria_id, usuario_id)
    categorias.atualizar_categoria(categoria, dados)
    return _salvar(db, categoria)


def _salvar(db: Session, categoria: Categoria) -> Categoria:
    try:
        db.commit()
    except IntegrityError as erro:
        db.rollback()
        if getattr(erro.orig, "pgcode", None) == "23505":
            raise Conflito("Categoria já cadastrada") from erro
        raise
    db.refresh(categoria)
    return categoria


def excluir(db: Session, categoria_id: int, usuario_id: int) -> None:
    categoria = obter(db, categoria_id, usuario_id)
    categorias.deletar_categoria(db, categoria)
    try:
        db.commit()
    except IntegrityError as erro:
        db.rollback()
        if getattr(erro.orig, "pgcode", None) == "23503":
            raise Conflito("Não é possível excluir uma categoria com transações vinculadas") from erro
        raise
