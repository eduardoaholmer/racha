"""alinhar models e banco: timestamps NOT NULL

O `alembic check` no CI apontou colunas com server_default now() que o model declara obrigatórias,
mas que as migrações criaram anuláveis. Nenhuma linha tem nulo (default do banco), então é seguro.

Revision ID: c7a8b9c0d1e2
Revises: b6f7a8b9c0d1
"""
import sqlalchemy as sa
from alembic import op

revision = "c7a8b9c0d1e2"
down_revision = "b6f7a8b9c0d1"
branch_labels = None
depends_on = None

COLUNAS = [
    ("acertos", "feito_em"), ("cartoes", "created_at"), ("execucoes_automacao", "created_at"),
    ("fechamentos", "created_at"), ("importacao_itens", "created_at"), ("importacoes", "created_at"),
    ("inscricoes_push", "created_at"), ("lar_membros", "entrou_em"), ("lares", "created_at"),
    ("lembretes", "created_at"), ("recorrencias", "created_at"), ("regras", "created_at"),
]


def upgrade() -> None:
    for tabela, coluna in COLUNAS:
        op.execute(sa.text(f"UPDATE {tabela} SET {coluna} = now() WHERE {coluna} IS NULL"))
        op.alter_column(tabela, coluna, existing_type=sa.DateTime(timezone=True), nullable=False)


def downgrade() -> None:
    for tabela, coluna in COLUNAS:
        op.alter_column(tabela, coluna, existing_type=sa.DateTime(timezone=True), nullable=True)
