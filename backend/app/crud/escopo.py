"""Quem vê o quê: itens pessoais (lar_id nulo) só para quem lançou; itens da casa para os membros do lar."""
from dataclasses import dataclass, field

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from app.models.lar import LarMembro


@dataclass(frozen=True)
class Escopo:
    usuario_id: int
    lar_id: int | None
    membros: tuple[int, ...] = field(default_factory=tuple)

    @property
    def tem_parceiro(self) -> bool:
        return len(self.membros) > 1

    @property
    def parceiro_id(self) -> int | None:
        outros = [m for m in self.membros if m != self.usuario_id]
        return outros[0] if outros else None

    def pode_pagar(self, usuario_id: int) -> bool:
        return usuario_id == self.usuario_id or usuario_id in self.membros


def lar_id_de(db: Session, usuario_id: int) -> int | None:
    return db.scalar(select(LarMembro.lar_id).where(LarMembro.usuario_id == usuario_id))


def ids_membros(db: Session, lar_id: int) -> list[int]:
    return list(db.scalars(select(LarMembro.usuario_id).where(LarMembro.lar_id == lar_id).order_by(LarMembro.id)))


def escopo_de(db: Session, usuario_id: int) -> Escopo:
    lar_id = lar_id_de(db, usuario_id)
    membros = tuple(ids_membros(db, lar_id)) if lar_id else (usuario_id,)
    return Escopo(usuario_id=usuario_id, lar_id=lar_id, membros=membros)


def filtro_visivel(model, escopo: Escopo) -> ColumnElement[bool]:
    pessoal = and_(model.usuario_id == escopo.usuario_id, model.lar_id.is_(None))
    if escopo.lar_id is None:
        return pessoal
    return or_(pessoal, model.lar_id == escopo.lar_id)
