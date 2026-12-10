from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    SmallInteger,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class RegraAutomacao(Base):
    __tablename__ = "regras"

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False)
    lar_id: Mapped[int | None] = mapped_column(ForeignKey("lares.id", ondelete="SET NULL"))
    nome: Mapped[str] = mapped_column(String(80), nullable=False)
    prioridade: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0, server_default="0")
    condicoes: Mapped[list] = mapped_column(JSON, nullable=False)
    acoes: Mapped[list] = mapped_column(JSON, nullable=False)
    ativa: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    criada_por: Mapped[str] = mapped_column(String(20), nullable=False, default="usuario", server_default="usuario")
    execucoes: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    ultima_execucao: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SugestaoDispensada(Base):
    __tablename__ = "sugestoes_dispensadas"
    __table_args__ = (UniqueConstraint("usuario_id", "estabelecimento", name="uq_sugestao_dispensada"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False)
    estabelecimento: Mapped[str] = mapped_column(String(80), nullable=False)


class Orcamento(Base):
    __tablename__ = "orcamentos"
    __table_args__ = (UniqueConstraint("categoria_id", name="uq_orcamento_categoria"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False)
    lar_id: Mapped[int | None] = mapped_column(ForeignKey("lares.id", ondelete="SET NULL"))
    categoria_id: Mapped[int] = mapped_column(ForeignKey("categorias.id", ondelete="CASCADE"), nullable=False)
    valor_mensal: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    alerta_pct: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=80, server_default="80")
    ativo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")


class Fechamento(Base):
    __tablename__ = "fechamentos"
    __table_args__ = (UniqueConstraint("usuario_id", "competencia", name="uq_fechamento_usuario_mes"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False)
    competencia: Mapped[date] = mapped_column(Date, nullable=False)
    sobra: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    valor_reserva: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=Decimal("0"))
    transacao_id: Mapped[int | None] = mapped_column(ForeignKey("transacoes.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ExecucaoAutomacao(Base):
    """Rastro de cada efeito automático; `chave` única quando a ação não pode se repetir."""

    __tablename__ = "execucoes_automacao"
    __table_args__ = (UniqueConstraint("usuario_id", "chave", name="uq_execucao_chave"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False)
    tipo: Mapped[str] = mapped_column(String(30), nullable=False)  # regra | orcamento | fechamento | assinatura
    chave: Mapped[str | None] = mapped_column(String(120))
    descricao: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
