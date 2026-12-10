from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:  # só para o verificador de tipos; em runtime o SQLAlchemy resolve pelo nome
    from app.models.lar import Lar
    from app.models.usuario import Usuario


class Convite(Base):
    __tablename__ = "convites"

    id: Mapped[int] = mapped_column(primary_key=True)
    lar_id: Mapped[int] = mapped_column(ForeignKey("lares.id", ondelete="CASCADE"), nullable=False)
    codigo: Mapped[str] = mapped_column(String(16), nullable=False, unique=True)
    criado_por: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False)
    expira_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    usado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    usado_por: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id", ondelete="SET NULL"))

    lar: Mapped["Lar"] = relationship()
    autor: Mapped["Usuario"] = relationship(foreign_keys=[criado_por])
