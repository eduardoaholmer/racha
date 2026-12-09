from datetime import date
from decimal import Decimal

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_senha
from app.db.session import SessionLocal
from app.models import Categoria, TipoTransacao, Transacao, Usuario

EMAIL_DEMO = "demo@example.com"
SENHA_DEMO = "ControleDemo2026!"


def criar_demonstracao(db: Session, hoje: date) -> bool:
    usuario_id = db.execute(
        insert(Usuario)
        .values(nome="Conta de demonstração", email=EMAIL_DEMO, senha_hash=hash_senha(SENHA_DEMO))
        .on_conflict_do_nothing(index_elements=[Usuario.email])
        .returning(Usuario.id)
    ).scalar_one_or_none()
    if usuario_id is None:
        return False

    registros = (
        ("Salário", TipoTransacao.RECEITA, "Salário do mês", "4500.00"),
        ("Moradia", TipoTransacao.DESPESA, "Aluguel mensal", "1450.00"),
        ("Alimentação", TipoTransacao.DESPESA, "Compras de mercado", "320.50"),
        ("Transporte", TipoTransacao.DESPESA, "Passe mensal", "180.00"),
    )
    for nome, tipo, descricao, valor in registros:
        categoria = Categoria(nome=nome, tipo=tipo, usuario_id=usuario_id)
        db.add(
            Transacao(
                descricao=descricao,
                tipo=tipo,
                valor=Decimal(valor),
                data=hoje,
                usuario_id=usuario_id,
                categoria=categoria,
            )
        )
    return True


if __name__ == "__main__" and settings.demo_enabled:
    with SessionLocal.begin() as db:
        criada = criar_demonstracao(db, date.today())
    print("Conta de demonstração criada." if criada else "Conta de demonstração já existe.")
