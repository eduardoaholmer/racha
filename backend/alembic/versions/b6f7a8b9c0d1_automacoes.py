"""automações: regras, sugestões dispensadas, orçamentos, fechamentos e histórico

Revision ID: b6f7a8b9c0d1
Revises: a5e6f7a8b9c0
Create Date: 2026-12-11 09:00:00

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

revision: str = "b6f7a8b9c0d1"
down_revision: Union[str, None] = "a5e6f7a8b9c0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "regras",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("usuario_id", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False),
        sa.Column("lar_id", sa.Integer(), sa.ForeignKey("lares.id", ondelete="SET NULL")),
        sa.Column("nome", sa.String(80), nullable=False),
        sa.Column("prioridade", sa.SmallInteger(), nullable=False, server_default="0"),
        sa.Column("condicoes", sa.JSON(), nullable=False),
        sa.Column("acoes", sa.JSON(), nullable=False),
        sa.Column("ativa", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("criada_por", sa.String(20), nullable=False, server_default="usuario"),
        sa.Column("execucoes", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("ultima_execucao", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_table(
        "sugestoes_dispensadas",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("usuario_id", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False),
        sa.Column("estabelecimento", sa.String(80), nullable=False),
        sa.UniqueConstraint("usuario_id", "estabelecimento", name="uq_sugestao_dispensada"),
    )
    op.create_table(
        "orcamentos",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("usuario_id", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False),
        sa.Column("lar_id", sa.Integer(), sa.ForeignKey("lares.id", ondelete="SET NULL")),
        sa.Column("categoria_id", sa.Integer(), sa.ForeignKey("categorias.id", ondelete="CASCADE"), nullable=False),
        sa.Column("valor_mensal", sa.Numeric(12, 2), nullable=False),
        sa.Column("alerta_pct", sa.SmallInteger(), nullable=False, server_default="80"),
        sa.Column("ativo", sa.Boolean(), nullable=False, server_default="true"),
        sa.UniqueConstraint("categoria_id", name="uq_orcamento_categoria"),
        sa.CheckConstraint("valor_mensal > 0", name="ck_orcamento_valor"),
        sa.CheckConstraint("alerta_pct BETWEEN 10 AND 100", name="ck_orcamento_alerta"),
    )
    op.create_table(
        "fechamentos",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("usuario_id", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False),
        sa.Column("competencia", sa.Date(), nullable=False),
        sa.Column("sobra", sa.Numeric(12, 2), nullable=False),
        sa.Column("valor_reserva", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("transacao_id", sa.Integer(), sa.ForeignKey("transacoes.id", ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("usuario_id", "competencia", name="uq_fechamento_usuario_mes"),
    )
    op.create_table(
        "execucoes_automacao",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("usuario_id", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False),
        sa.Column("tipo", sa.String(30), nullable=False),
        sa.Column("chave", sa.String(120)),
        sa.Column("descricao", sa.String(255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("usuario_id", "chave", name="uq_execucao_chave"),
    )


def downgrade() -> None:
    for tabela in ("execucoes_automacao", "fechamentos", "orcamentos", "sugestoes_dispensadas", "regras"):
        op.drop_table(tabela)
