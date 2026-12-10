from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class InscricaoPush(Base):
    """Um aparelho/navegador que aceitou receber notificações."""

    __tablename__ = "inscricoes_push"

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True)
    endpoint: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    p256dh: Mapped[str] = mapped_column(String(200), nullable=False)
    auth: Mapped[str] = mapped_column(String(100), nullable=False)
    aparelho: Mapped[str] = mapped_column(String(60), nullable=False, default="Navegador")
    ativa: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    falhas_seguidas: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    ultimo_sucesso: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PreferenciaNotificacao(Base):
    __tablename__ = "preferencias_notificacao"

    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"), primary_key=True)
    contas: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    dias_antes: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=3, server_default="3")
    faturas: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    acerto: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    hora: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=9, server_default="9")


class Lembrete(Base):
    """Outbox de notificações: planejado uma vez (chave única), despachado com retentativa."""

    __tablename__ = "lembretes"
    __table_args__ = (
        UniqueConstraint("usuario_id", "chave", name="uq_lembrete_usuario_chave"),
        Index("idx_lembretes_fila", "status", "agendado_para"),  # o worker busca pendentes vencidos
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False)
    chave: Mapped[str] = mapped_column(String(120), nullable=False)
    titulo: Mapped[str] = mapped_column(String(120), nullable=False)
    corpo: Mapped[str] = mapped_column(String(255), nullable=False)
    url: Mapped[str] = mapped_column(String(200), nullable=False, default="/")
    ref_tipo: Mapped[str | None] = mapped_column(String(20))  # conta | fatura | acerto | teste
    ref_id: Mapped[int | None] = mapped_column(Integer)
    ref_data: Mapped[date | None] = mapped_column(Date)
    agendado_para: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    # pendente | enviado | falhou | cancelado | sem_destino
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pendente", server_default="pendente")
    tentativas: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    proxima_tentativa: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ultimo_erro: Mapped[str | None] = mapped_column(String(255))
    enviado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
