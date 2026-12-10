from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from app.models import Cartao, Categoria, Lar, LarMembro, Recorrencia, Transacao, Usuario
from app.models.enums import PapelCategoria, TipoTransacao


def test_schema_completo(db):
    u = Usuario(nome="Ana", email="ana@s.dev", senha_hash="x")
    lar = Lar(nome="Nossa casa")
    db.add_all([u, lar])
    db.flush()
    db.add(LarMembro(lar_id=lar.id, usuario_id=u.id, cor="#4f46e5"))
    cat = Categoria(
        nome="Aluguel", tipo=TipoTransacao.DESPESA, usuario_id=u.id, lar_id=lar.id,
        papel=PapelCategoria.MORADIA, icone="key",
    )
    cartao = Cartao(
        nome="Principal", cor="#1b1d23", limite=Decimal("10000"), dia_fechamento=25, dia_vencimento=5, usuario_id=u.id
    )
    db.add_all([cat, cartao])
    db.flush()
    rec = Recorrencia(
        descricao="Aluguel", valor_previsto=Decimal("4800"), tipo=TipoTransacao.DESPESA, categoria_id=cat.id,
        dia_vencimento=5, inicio=date(2026, 1, 1), usuario_id=u.id, lar_id=lar.id, pago_por=u.id,
    )
    db.add(rec)
    db.flush()
    comum = dict(
        tipo=TipoTransacao.DESPESA, descricao="Aluguel", valor=Decimal("4800"), data=date(2026, 12, 5),
        categoria_id=cat.id, usuario_id=u.id, lar_id=lar.id, competencia=date(2026, 12, 1), recorrencia_id=rec.id,
    )
    db.add(Transacao(**comum, vencimento=date(2026, 12, 5)))
    db.flush()
    db.refresh(u)
    assert u.orcamento_dia_a_dia == Decimal("0")
    db.add(Transacao(**comum))
    with pytest.raises(IntegrityError):
        db.flush()
