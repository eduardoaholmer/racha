"""finanças a dois: lares, convites, cartões, recorrências, faturas pagas e acertos

Revision ID: c1a2b3c4d5e6
Revises: b9ba38a434e1
Create Date: 2026-12-09 18:00:00

"""
from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "c1a2b3c4d5e6"
down_revision: Union[str, None] = "b9ba38a434e1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

regra_divisao = postgresql.ENUM("METADE", "PROPORCIONAL_RENDA", name="regradivisao", create_type=False)
papel_categoria = postgresql.ENUM("NENHUM", "MORADIA", "RESERVA", name="papelcategoria", create_type=False)
tipo_transacao = postgresql.ENUM("RECEITA", "DESPESA", name="tipotransacao", create_type=False)


def upgrade() -> None:
    bind = op.get_bind()
    regra_divisao.create(bind, checkfirst=True)
    papel_categoria.create(bind, checkfirst=True)

    op.create_table(
        "lares",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("nome", sa.String(80), nullable=False),
        sa.Column("regra_divisao", regra_divisao, nullable=False, server_default="METADE"),
        sa.Column("meta_reserva", sa.Numeric(12, 2)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_table(
        "lar_membros",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("lar_id", sa.Integer(), sa.ForeignKey("lares.id", ondelete="CASCADE"), nullable=False),
        sa.Column("usuario_id", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("cor", sa.String(7), nullable=False),
        sa.Column("entrou_em", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_table(
        "convites",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("lar_id", sa.Integer(), sa.ForeignKey("lares.id", ondelete="CASCADE"), nullable=False),
        sa.Column("codigo", sa.String(16), nullable=False, unique=True),
        sa.Column("criado_por", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False),
        sa.Column("expira_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("usado_em", sa.DateTime(timezone=True)),
        sa.Column("usado_por", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="SET NULL")),
    )
    op.create_table(
        "cartoes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("nome", sa.String(60), nullable=False),
        sa.Column("cor", sa.String(7), nullable=False),
        sa.Column("limite", sa.Numeric(12, 2), nullable=False),
        sa.Column("dia_fechamento", sa.Integer(), nullable=False),
        sa.Column("dia_vencimento", sa.Integer(), nullable=False),
        sa.Column("usuario_id", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False),
        sa.Column("lar_id", sa.Integer(), sa.ForeignKey("lares.id", ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.CheckConstraint("dia_fechamento BETWEEN 1 AND 31", name="ck_cartao_dia_fechamento"),
        sa.CheckConstraint("dia_vencimento BETWEEN 1 AND 31", name="ck_cartao_dia_vencimento"),
        sa.CheckConstraint("limite >= 0", name="ck_cartao_limite"),
    )
    op.create_table(
        "faturas_pagas",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("cartao_id", sa.Integer(), sa.ForeignKey("cartoes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("competencia", sa.Date(), nullable=False),
        sa.Column("valor", sa.Numeric(12, 2), nullable=False),
        sa.Column("pago_em", sa.Date(), nullable=False),
        sa.UniqueConstraint("cartao_id", "competencia", name="uq_fatura_paga_cartao_competencia"),
    )
    op.create_table(
        "recorrencias",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("descricao", sa.String(255), nullable=False),
        sa.Column("valor_previsto", sa.Numeric(12, 2), nullable=False),
        sa.Column("tipo", tipo_transacao, nullable=False),
        sa.Column("categoria_id", sa.Integer(), sa.ForeignKey("categorias.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("dia_vencimento", sa.Integer(), nullable=False),
        sa.Column("inicio", sa.Date(), nullable=False),
        sa.Column("fim", sa.Date()),
        sa.Column("usuario_id", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False),
        sa.Column("lar_id", sa.Integer(), sa.ForeignKey("lares.id", ondelete="SET NULL")),
        sa.Column("pago_por", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="SET NULL")),
        sa.Column("cartao_id", sa.Integer(), sa.ForeignKey("cartoes.id", ondelete="SET NULL")),
        sa.Column("estimado", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("destaque", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("ativa", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.CheckConstraint("valor_previsto > 0", name="ck_recorrencia_valor_positivo"),
        sa.CheckConstraint("dia_vencimento BETWEEN 1 AND 31", name="ck_recorrencia_dia"),
    )
    op.create_table(
        "acertos",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("lar_id", sa.Integer(), sa.ForeignKey("lares.id", ondelete="CASCADE"), nullable=False),
        sa.Column("competencia", sa.Date(), nullable=False),
        sa.Column("de_usuario", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False),
        sa.Column("para_usuario", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False),
        sa.Column("valor", sa.Numeric(12, 2), nullable=False),
        sa.Column("feito_em", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.CheckConstraint("valor > 0", name="ck_acerto_valor_positivo"),
    )

    op.add_column("usuarios", sa.Column("orcamento_dia_a_dia", sa.Numeric(12, 2), nullable=False, server_default="0"))

    op.add_column("categorias", sa.Column("lar_id", sa.Integer(), sa.ForeignKey("lares.id", ondelete="SET NULL")))
    op.add_column("categorias", sa.Column("papel", papel_categoria, nullable=False, server_default="NENHUM"))
    op.add_column("categorias", sa.Column("icone", sa.String(30)))

    op.add_column("transacoes", sa.Column("lar_id", sa.Integer(), sa.ForeignKey("lares.id", ondelete="SET NULL")))
    op.add_column("transacoes", sa.Column("pago_por", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="SET NULL")))
    op.add_column("transacoes", sa.Column("competencia", sa.Date()))
    op.add_column("transacoes", sa.Column("vencimento", sa.Date()))
    op.add_column("transacoes", sa.Column("pago_em", sa.Date()))
    op.add_column(
        "transacoes", sa.Column("recorrencia_id", sa.Integer(), sa.ForeignKey("recorrencias.id", ondelete="SET NULL"))
    )
    op.add_column("transacoes", sa.Column("cartao_id", sa.Integer(), sa.ForeignKey("cartoes.id", ondelete="RESTRICT")))
    op.add_column("transacoes", sa.Column("parcela_grupo", postgresql.UUID(as_uuid=True)))
    op.add_column("transacoes", sa.Column("parcela_num", sa.SmallInteger()))
    op.add_column("transacoes", sa.Column("parcela_total", sa.SmallInteger()))
    op.add_column("transacoes", sa.Column("pulada", sa.Boolean(), nullable=False, server_default="false"))

    # Lançamentos existentes: competência = mês da data, já considerados pagos.
    op.execute("UPDATE transacoes SET competencia = date_trunc('month', data)::date, pago_em = data")
    op.alter_column("transacoes", "competencia", nullable=False)

    op.create_index("idx_transacoes_usuario_competencia", "transacoes", ["usuario_id", "competencia"])
    op.create_index("idx_transacoes_lar_competencia", "transacoes", ["lar_id", "competencia"])
    op.create_index("idx_transacoes_cartao_competencia", "transacoes", ["cartao_id", "competencia"])
    op.create_index(
        "uq_transacao_recorrencia_competencia",
        "transacoes",
        ["recorrencia_id", "competencia"],
        unique=True,
        postgresql_where=sa.text("recorrencia_id IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index("uq_transacao_recorrencia_competencia", table_name="transacoes")
    op.drop_index("idx_transacoes_cartao_competencia", table_name="transacoes")
    op.drop_index("idx_transacoes_lar_competencia", table_name="transacoes")
    op.drop_index("idx_transacoes_usuario_competencia", table_name="transacoes")
    for coluna in (
        "pulada", "parcela_total", "parcela_num", "parcela_grupo", "cartao_id", "recorrencia_id",
        "pago_em", "vencimento", "competencia", "pago_por", "lar_id",
    ):
        op.drop_column("transacoes", coluna)
    for coluna in ("icone", "papel", "lar_id"):
        op.drop_column("categorias", coluna)
    op.drop_column("usuarios", "orcamento_dia_a_dia")
    for tabela in ("acertos", "recorrencias", "faturas_pagas", "cartoes", "convites", "lar_membros", "lares"):
        op.drop_table(tabela)
    bind = op.get_bind()
    papel_categoria.drop(bind, checkfirst=True)
    regra_divisao.drop(bind, checkfirst=True)
