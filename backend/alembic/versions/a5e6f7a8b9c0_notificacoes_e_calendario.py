"""notificações push, lembretes (outbox) e token do calendário

Revision ID: a5e6f7a8b9c0
Revises: f4d5e6f7a8b9
Create Date: 2026-12-10 18:00:00

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

revision: str = "a5e6f7a8b9c0"
down_revision: Union[str, None] = "f4d5e6f7a8b9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("usuarios", sa.Column("calendario_token_hash", sa.String(64), unique=True))
    op.create_table(
        "inscricoes_push",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("usuario_id", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("endpoint", sa.Text(), nullable=False, unique=True),
        sa.Column("p256dh", sa.String(200), nullable=False),
        sa.Column("auth", sa.String(100), nullable=False),
        sa.Column("aparelho", sa.String(60), nullable=False),
        sa.Column("ativa", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("falhas_seguidas", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("ultimo_sucesso", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_table(
        "preferencias_notificacao",
        sa.Column("usuario_id", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("contas", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("dias_antes", sa.SmallInteger(), nullable=False, server_default="3"),
        sa.Column("faturas", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("acerto", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("hora", sa.SmallInteger(), nullable=False, server_default="9"),
        sa.CheckConstraint("dias_antes BETWEEN 0 AND 7", name="ck_pref_dias_antes"),
        sa.CheckConstraint("hora BETWEEN 0 AND 23", name="ck_pref_hora"),
    )
    op.create_table(
        "lembretes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("usuario_id", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False),
        sa.Column("chave", sa.String(120), nullable=False),
        sa.Column("titulo", sa.String(120), nullable=False),
        sa.Column("corpo", sa.String(255), nullable=False),
        sa.Column("url", sa.String(200), nullable=False),
        sa.Column("ref_tipo", sa.String(20)),
        sa.Column("ref_id", sa.Integer()),
        sa.Column("ref_data", sa.Date()),
        sa.Column("agendado_para", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="pendente"),
        sa.Column("tentativas", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("proxima_tentativa", sa.DateTime(timezone=True)),
        sa.Column("ultimo_erro", sa.String(255)),
        sa.Column("enviado_em", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("usuario_id", "chave", name="uq_lembrete_usuario_chave"),
    )
    op.create_index("idx_lembretes_fila", "lembretes", ["status", "agendado_para"])


def downgrade() -> None:
    op.drop_index("idx_lembretes_fila", table_name="lembretes")
    op.drop_table("lembretes")
    op.drop_table("preferencias_notificacao")
    op.drop_table("inscricoes_push")
    op.drop_column("usuarios", "calendario_token_hash")
