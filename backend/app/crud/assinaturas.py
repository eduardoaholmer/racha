from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.crud.escopo import Escopo, filtro_visivel
from app.importacao.assinaturas import Assinatura, Ocorrencia, detectar_assinaturas
from app.models.enums import TipoTransacao
from app.models.transacao import Transacao


def assinaturas_do_escopo(db: Session, escopo: Escopo, hoje: date) -> list[Assinatura]:
    linhas = (
        db.query(Transacao.estabelecimento, Transacao.descricao, Transacao.data, Transacao.valor)
        .filter(
            filtro_visivel(Transacao, escopo), Transacao.tipo == TipoTransacao.DESPESA, Transacao.pulada.is_(False),
            Transacao.recorrencia_id.is_(None),  # contas fixas cadastradas já são conhecidas
            Transacao.parcela_num.is_(None),  # parcelas mensais de valor igual não são assinatura
            Transacao.estabelecimento.isnot(None), Transacao.data >= hoje - timedelta(days=400), Transacao.data <= hoje,
        )
        .all()
    )
    return detectar_assinaturas([Ocorrencia(e, d, dt, v) for e, d, dt, v in linhas], hoje)
