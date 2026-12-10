"""importação de extratos: lotes, itens rastreáveis e estabelecimento nas transações

Revision ID: e3c4d5e6f7a8
Revises: d2b3c4d5e6f7
Create Date: 2026-12-10 12:00:00

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

revision: str = "e3c4d5e6f7a8"
down_revision: Union[str, None] = "d2b3c4d5e6f7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("transacoes", sa.Column("estabelecimento", sa.String(80)))
    op.create_index("idx_transacoes_estabelecimento", "transacoes", ["estabelecimento"])
    op.create_table(
        "importacoes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("usuario_id", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False),
        sa.Column("lar_id", sa.Integer(), sa.ForeignKey("lares.id", ondelete="SET NULL")),
        sa.Column("cartao_id", sa.Integer(), sa.ForeignKey("cartoes.id", ondelete="SET NULL")),
        sa.Column("arquivo_nome", sa.String(255), nullable=False),
        sa.Column("arquivo_hash", sa.String(64), nullable=False),
        sa.Column("formato", sa.String(10), nullable=False),
        sa.Column("perfil", sa.String(40), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        *[sa.Column(c, sa.Integer(), nullable=False, server_default="0") for c in (
            "linhas_lidas", "lancadas", "conciliadas", "duplicadas", "invalidas", "ignoradas", "para_revisar", "duracao_ms")],
        sa.Column("erro", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("usuario_id", "arquivo_hash", name="uq_importacao_usuario_arquivo"),
    )
    op.create_table(
        "importacao_itens",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("importacao_id", sa.Integer(), sa.ForeignKey("importacoes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("linha", sa.Integer(), nullable=False),
        sa.Column("data", sa.Date()),
        sa.Column("valor", sa.Numeric(12, 2)),
        sa.Column("descricao_original", sa.String(255), nullable=False, server_default=""),
        sa.Column("descricao_normalizada", sa.String(255), nullable=False, server_default=""),
        sa.Column("estabelecimento", sa.String(80), nullable=False, server_default=""),
        sa.Column("parcela_num", sa.SmallInteger()),
        sa.Column("parcela_total", sa.SmallInteger()),
        sa.Column("hash_dedup", sa.String(64)),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("motivo", sa.String(255)),
        sa.Column("categoria_sugerida_id", sa.Integer(), sa.ForeignKey("categorias.id", ondelete="SET NULL")),
        sa.Column("confianca", sa.Numeric(5, 4)),
        sa.Column("origem_sugestao", sa.String(20)),
        sa.Column("conciliacao_tipo", sa.String(30)),
        sa.Column("conciliacao_alvo", sa.Integer()),
        sa.Column("efeito", sa.String(30)),
        sa.Column("efeito_ref", sa.Integer()),
        sa.Column("transacao_id", sa.Integer(), sa.ForeignKey("transacoes.id", ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("uq_importacao_item_hash", "importacao_itens", ["hash_dedup"], unique=True, postgresql_where=sa.text("hash_dedup IS NOT NULL"))
    op.create_index("idx_importacao_itens_status", "importacao_itens", ["importacao_id", "status"])
    # Histórico existente ganha a chave de estabelecimento aproximada (a precisa é calculada em Python nos novos).
    op.execute("UPDATE transacoes SET estabelecimento = lower(split_part(descricao, ' ', 1)) WHERE estabelecimento IS NULL")


def downgrade() -> None:
    op.drop_index("idx_importacao_itens_status", table_name="importacao_itens")
    op.drop_index("uq_importacao_item_hash", table_name="importacao_itens")
    op.drop_table("importacao_itens")
    op.drop_table("importacoes")
    op.drop_index("idx_transacoes_estabelecimento", table_name="transacoes")
    op.drop_column("transacoes", "estabelecimento")
