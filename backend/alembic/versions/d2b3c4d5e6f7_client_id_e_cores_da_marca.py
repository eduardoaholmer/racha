"""client_id idempotente em transações e cores da marca Racha

Revision ID: d2b3c4d5e6f7
Revises: c1a2b3c4d5e6
Create Date: 2026-12-10 09:00:00

"""
from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "d2b3c4d5e6f7"
down_revision: Union[str, None] = "c1a2b3c4d5e6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("transacoes", sa.Column("client_id", postgresql.UUID(as_uuid=True)))
    op.create_unique_constraint("transacoes_client_id_key", "transacoes", ["client_id"])
    op.execute("UPDATE lar_membros SET cor = '#c5f05a' WHERE cor = '#4f46e5'")
    op.execute("UPDATE lar_membros SET cor = '#ff8c69' WHERE cor = '#fb923c'")


def downgrade() -> None:
    op.execute("UPDATE lar_membros SET cor = '#4f46e5' WHERE cor = '#c5f05a'")
    op.execute("UPDATE lar_membros SET cor = '#fb923c' WHERE cor = '#ff8c69'")
    op.drop_constraint("transacoes_client_id_key", "transacoes", type_="unique")
    op.drop_column("transacoes", "client_id")
