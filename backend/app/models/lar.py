from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:  # só para o verificador de tipos; em runtime o SQLAlchemy resolve pelo nome
    from app.models.usuario import Usuario
from app.models.enums import RegraDivisao

COR_PRIMEIRO_MEMBRO = "#c5f05a"  # lima da marca
COR_SEGUNDO_MEMBRO = "#ff8c69"  # coral da marca
MAX_MEMBROS = 2


class Lar(Base):
    __tablename__ = "lares"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(80), nullable=False, default="Nossa casa")
    regra_divisao: Mapped[RegraDivisao] = mapped_column(
        nullable=False, default=RegraDivisao.METADE, server_default=RegraDivisao.METADE.value
    )
    meta_reserva: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    membros: Mapped[list["LarMembro"]] = relationship(
        back_populates="lar", cascade="all, delete-orphan", order_by="LarMembro.id"
    )


class LarMembro(Base):
    __tablename__ = "lar_membros"

    id: Mapped[int] = mapped_column(primary_key=True)
    lar_id: Mapped[int] = mapped_column(ForeignKey("lares.id", ondelete="CASCADE"), nullable=False)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    cor: Mapped[str] = mapped_column(String(7), nullable=False, default=COR_PRIMEIRO_MEMBRO)
    entrou_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    lar: Mapped["Lar"] = relationship(back_populates="membros")
    usuario: Mapped["Usuario"] = relationship()
