from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Numeric, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Cartao(Base):
    __tablename__ = "cartoes"
    __table_args__ = (
        CheckConstraint("dia_fechamento BETWEEN 1 AND 31", name="ck_cartao_dia_fechamento"),
        CheckConstraint("dia_vencimento BETWEEN 1 AND 31", name="ck_cartao_dia_vencimento"),
        CheckConstraint("limite >= 0", name="ck_cartao_limite"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(60), nullable=False)
    cor: Mapped[str] = mapped_column(String(7), nullable=False, default="#1b1d23")
    limite: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    dia_fechamento: Mapped[int] = mapped_column(nullable=False)
    dia_vencimento: Mapped[int] = mapped_column(nullable=False)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False)
    lar_id: Mapped[int | None] = mapped_column(ForeignKey("lares.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class FaturaPaga(Base):
    __tablename__ = "faturas_pagas"
    __table_args__ = (UniqueConstraint("cartao_id", "competencia", name="uq_fatura_paga_cartao_competencia"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    cartao_id: Mapped[int] = mapped_column(ForeignKey("cartoes.id", ondelete="CASCADE"), nullable=False)
    competencia: Mapped[date] = mapped_column(Date, nullable=False)
    valor: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    pago_em: Mapped[date] = mapped_column(Date, nullable=False)
