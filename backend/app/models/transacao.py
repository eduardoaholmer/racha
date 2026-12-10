import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    SmallInteger,
    String,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:  # só para o verificador de tipos; em runtime o SQLAlchemy resolve pelo nome
    from app.models.categoria import Categoria
    from app.models.usuario import Usuario
from app.models.enums import TipoTransacao


class Transacao(Base):
    __tablename__ = "transacoes"
    __table_args__ = (
        CheckConstraint("valor > 0", name="ck_transacao_valor_positivo"),
        Index("idx_transacoes_usuario_data", "usuario_id", "data"),
        Index("idx_transacoes_categoria", "categoria_id"),
        Index("idx_transacoes_estabelecimento", "estabelecimento"),
        Index("idx_transacoes_usuario_competencia", "usuario_id", "competencia"),
        Index("idx_transacoes_lar_competencia", "lar_id", "competencia"),
        Index("idx_transacoes_cartao_competencia", "cartao_id", "competencia"),
        Index(
            "uq_transacao_recorrencia_competencia",
            "recorrencia_id",
            "competencia",
            unique=True,
            postgresql_where=text("recorrencia_id IS NOT NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    tipo: Mapped[TipoTransacao] = mapped_column(nullable=False)
    descricao: Mapped[str] = mapped_column(String(255), nullable=False)
    valor: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    data: Mapped[date] = mapped_column(Date, nullable=False)
    categoria_id: Mapped[int] = mapped_column(ForeignKey("categorias.id", ondelete="RESTRICT"), nullable=False)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False)
    lar_id: Mapped[int | None] = mapped_column(ForeignKey("lares.id", ondelete="SET NULL"))
    pago_por: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id", ondelete="SET NULL"))
    competencia: Mapped[date] = mapped_column(Date, nullable=False)
    vencimento: Mapped[date | None] = mapped_column(Date)
    pago_em: Mapped[date | None] = mapped_column(Date)
    recorrencia_id: Mapped[int | None] = mapped_column(ForeignKey("recorrencias.id", ondelete="SET NULL"))
    cartao_id: Mapped[int | None] = mapped_column(ForeignKey("cartoes.id", ondelete="RESTRICT"))
    parcela_grupo: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    parcela_num: Mapped[int | None] = mapped_column(SmallInteger)
    parcela_total: Mapped[int | None] = mapped_column(SmallInteger)
    estabelecimento: Mapped[str | None] = mapped_column(String(80))
    client_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), unique=True)
    pulada: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    categoria: Mapped["Categoria"] = relationship(back_populates="transacoes")
    usuario: Mapped["Usuario"] = relationship(back_populates="transacoes", foreign_keys=[usuario_id])
