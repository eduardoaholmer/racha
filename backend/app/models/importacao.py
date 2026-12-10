from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:  # só para o verificador de tipos; em runtime o SQLAlchemy resolve pelo nome
    from app.models.categoria import Categoria
    from app.models.transacao import Transacao


class Importacao(Base):
    """Um lote: um arquivo de extrato importado, com o resumo do que aconteceu com cada linha."""

    __tablename__ = "importacoes"
    __table_args__ = (UniqueConstraint("usuario_id", "arquivo_hash", name="uq_importacao_usuario_arquivo"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False)
    lar_id: Mapped[int | None] = mapped_column(ForeignKey("lares.id", ondelete="SET NULL"))
    cartao_id: Mapped[int | None] = mapped_column(ForeignKey("cartoes.id", ondelete="SET NULL"))
    arquivo_nome: Mapped[str] = mapped_column(String(255), nullable=False)
    arquivo_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    formato: Mapped[str] = mapped_column(String(10), nullable=False)
    perfil: Mapped[str] = mapped_column(String(40), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="processando")
    linhas_lidas: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    lancadas: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    conciliadas: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    duplicadas: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    invalidas: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    ignoradas: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    para_revisar: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    duracao_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    erro: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    itens: Mapped[list["ImportacaoItem"]] = relationship(
        back_populates="importacao", cascade="all, delete-orphan", order_by="ImportacaoItem.linha"
    )


class ImportacaoItem(Base):
    """Uma linha do extrato e tudo o que o pipeline decidiu sobre ela (rastreabilidade e desfazer)."""

    __tablename__ = "importacao_itens"
    __table_args__ = (
        Index("uq_importacao_item_hash", "hash_dedup", unique=True, postgresql_where=text("hash_dedup IS NOT NULL")),
        Index("idx_importacao_itens_status", "importacao_id", "status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    importacao_id: Mapped[int] = mapped_column(ForeignKey("importacoes.id", ondelete="CASCADE"), nullable=False)
    linha: Mapped[int] = mapped_column(Integer, nullable=False)
    data: Mapped[date | None] = mapped_column(Date)
    valor: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    descricao_original: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    descricao_normalizada: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    estabelecimento: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    parcela_num: Mapped[int | None] = mapped_column(SmallInteger)
    parcela_total: Mapped[int | None] = mapped_column(SmallInteger)
    hash_dedup: Mapped[str | None] = mapped_column(String(64))
    # lancado | conciliado | duplicado | invalido | ignorado | revisar | descartado
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    motivo: Mapped[str | None] = mapped_column(String(255))
    categoria_sugerida_id: Mapped[int | None] = mapped_column(ForeignKey("categorias.id", ondelete="SET NULL"))
    confianca: Mapped[Decimal | None] = mapped_column(Numeric(5, 4))
    origem_sugestao: Mapped[str | None] = mapped_column(String(20))
    conciliacao_tipo: Mapped[str | None] = mapped_column(String(30))
    conciliacao_alvo: Mapped[int | None] = mapped_column(Integer)
    # Efeito colateral aplicado, para poder desfazer: transacao_criada (ref = transacao_id) | marcou_pago | fatura_paga | acerto
    efeito: Mapped[str | None] = mapped_column(String(30))
    efeito_ref: Mapped[int | None] = mapped_column(Integer)
    transacao_id: Mapped[int | None] = mapped_column(ForeignKey("transacoes.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    importacao: Mapped["Importacao"] = relationship(back_populates="itens")
    categoria_sugerida: Mapped["Categoria | None"] = relationship()
    transacao: Mapped["Transacao | None"] = relationship()
