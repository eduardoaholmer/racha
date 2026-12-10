from sqlalchemy.orm import Session

from app.crud.escopo import Escopo, filtro_visivel
from app.models.cartao import Cartao


def get_cartao(db: Session, cartao_id: int, escopo: Escopo) -> Cartao | None:
    return db.query(Cartao).filter(Cartao.id == cartao_id, filtro_visivel(Cartao, escopo)).first()


def listar_cartoes(db: Session, escopo: Escopo) -> list[Cartao]:
    return db.query(Cartao).filter(filtro_visivel(Cartao, escopo)).order_by(Cartao.id).all()
