"""recalcula a chave de estabelecimento com a mesma normalização do app

A migration anterior usou uma aproximação em SQL (primeira palavra em minúsculas), que diverge
da normalização em Python (sem acento, sem prefixos de extrato). Chaves divergentes impedem a
conciliação de duplicatas e a memória de categorização.

Revision ID: f4d5e6f7a8b9
Revises: e3c4d5e6f7a8
Create Date: 2026-12-10 15:00:00

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op
from app.importacao.normalizacao import chave_estabelecimento, normalizar_descricao

revision: str = "f4d5e6f7a8b9"
down_revision: Union[str, None] = "e3c4d5e6f7a8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conexao = op.get_bind()
    linhas = conexao.execute(sa.text("SELECT id, descricao FROM transacoes")).fetchall()
    for lote in range(0, len(linhas), 1000):
        valores = [{"id": i, "e": chave_estabelecimento(normalizar_descricao(d))[:80]} for i, d in linhas[lote : lote + 1000]]
        if valores:
            conexao.execute(sa.text("UPDATE transacoes SET estabelecimento = :e WHERE id = :id"), valores)


def downgrade() -> None:
    pass  # recálculo de dado derivado: nada a desfazer
