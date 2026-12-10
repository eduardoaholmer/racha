from sqlalchemy.orm import Session

from app.crud.escopo import Escopo, filtro_visivel
from app.models.categoria import Categoria
from app.models.enums import TipoTransacao
from app.schemas.categoria import CategoriaCreate, CategoriaUpdate


def get_categoria(db: Session, categoria_id: int, escopo: Escopo) -> Categoria | None:
    return (
        db.query(Categoria)
        .filter(Categoria.id == categoria_id, filtro_visivel(Categoria, escopo))
        .first()
    )


def listar_categorias(db: Session, escopo: Escopo, tipo: TipoTransacao | None = None) -> list[Categoria]:
    query = db.query(Categoria).filter(filtro_visivel(Categoria, escopo))
    if tipo is not None:
        query = query.filter(Categoria.tipo == tipo)
    return query.order_by(Categoria.nome).all()


def existe_categoria_com_nome(
    db: Session, escopo: Escopo, nome: str, tipo: TipoTransacao, ignorar_id: int | None = None
) -> bool:
    query = db.query(Categoria).filter(
        filtro_visivel(Categoria, escopo), Categoria.nome == nome, Categoria.tipo == tipo
    )
    if ignorar_id is not None:
        query = query.filter(Categoria.id != ignorar_id)
    return query.first() is not None


def criar_categoria(db: Session, escopo: Escopo, dados: CategoriaCreate) -> Categoria:
    categoria = Categoria(
        nome=dados.nome,
        tipo=dados.tipo,
        usuario_id=escopo.usuario_id,
        lar_id=escopo.lar_id if dados.da_casa else None,
        papel=dados.papel,
        icone=dados.icone,
    )
    db.add(categoria)
    db.commit()
    db.refresh(categoria)
    return categoria


def atualizar_categoria(db: Session, categoria: Categoria, dados: CategoriaUpdate) -> Categoria:
    categoria.nome = dados.nome
    categoria.papel = dados.papel
    categoria.icone = dados.icone
    db.commit()
    db.refresh(categoria)
    return categoria


def deletar_categoria(db: Session, categoria: Categoria) -> None:
    db.delete(categoria)
    db.commit()
