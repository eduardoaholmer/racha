from sqlalchemy.orm import Session

from app.models.categoria import Categoria
from app.models.enums import TipoTransacao
from app.schemas.categoria import CategoriaCreate, CategoriaUpdate


def get_categoria(db: Session, categoria_id: int, usuario_id: int) -> Categoria | None:
    return (
        db.query(Categoria)
        .filter(Categoria.id == categoria_id, Categoria.usuario_id == usuario_id)
        .first()
    )


def listar_categorias(db: Session, usuario_id: int, tipo: TipoTransacao | None = None) -> list[Categoria]:
    query = db.query(Categoria).filter(Categoria.usuario_id == usuario_id)
    if tipo is not None:
        query = query.filter(Categoria.tipo == tipo)
    return query.order_by(Categoria.nome).all()


def criar_categoria(db: Session, usuario_id: int, dados: CategoriaCreate) -> Categoria:
    categoria = Categoria(nome=dados.nome, tipo=dados.tipo, usuario_id=usuario_id)
    db.add(categoria)
    return categoria


def atualizar_categoria(categoria: Categoria, dados: CategoriaUpdate) -> None:
    categoria.nome = dados.nome


def deletar_categoria(db: Session, categoria: Categoria) -> None:
    db.delete(categoria)
