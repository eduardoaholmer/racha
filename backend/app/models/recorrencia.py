from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, Date, DateTime, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:  # só para o verificador de tipos; em runtime o SQLAlchemy resolve pelo nome
    from app.models.categoria import Categoria
from app.models.enums import TipoTransacao


class Recorrencia(Base):
    __tablename__ = "recorrencias"
    __table_args__ = (
        CheckConstraint("valor_previsto > 0", name="ck_recorrencia_valor_positivo"),
        CheckConstraint("dia_vencimento BETWEEN 1 AND 31", name="ck_recorrencia_dia"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    descricao: Mapped[str] = mapped_column(String(255), nullable=False)
    valor_previsto: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    tipo: Mapped[TipoTransacao] = mapped_column(nullable=False)
    categoria_id: Mapped[int] = mapped_column(ForeignKey("categorias.id", ondelete="RESTRICT"), nullable=False)
    dia_vencimento: Mapped[int] = mapped_column(nullable=False)
    inicio: Mapped[date] = mapped_column(Date, nullable=False)
    fim: Mapped[date | None] = mapped_column(Date)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False)
    lar_id: Mapped[int | None] = mapped_column(ForeignKey("lares.id", ondelete="SET NULL"))
    pago_por: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id", ondelete="SET NULL"))
    cartao_id: Mapped[int | None] = mapped_column(ForeignKey("cartoes.id", ondelete="SET NULL"))
    estimado: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    destaque: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    ativa: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    categoria: Mapped["Categoria"] = relationship()
