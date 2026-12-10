from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Numeric, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Acerto(Base):
    __tablename__ = "acertos"
    __table_args__ = (CheckConstraint("valor > 0", name="ck_acerto_valor_positivo"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    lar_id: Mapped[int] = mapped_column(ForeignKey("lares.id", ondelete="CASCADE"), nullable=False)
    competencia: Mapped[date] = mapped_column(Date, nullable=False)
    de_usuario: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False)
    para_usuario: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False)
    valor: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    feito_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
