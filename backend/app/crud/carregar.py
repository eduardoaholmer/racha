"""Carrega lançamentos de um mês em dataclasses simples, que os serviços de cálculo consomem."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from sqlalchemy import and_, func, or_
from sqlalchemy.orm import Session

from app.crud.escopo import Escopo
from app.models.categoria import Categoria
from app.models.enums import PapelCategoria, TipoTransacao
from app.models.transacao import Transacao
from app.services.dinheiro import ZERO


@dataclass(frozen=True)
class Lancamento:
    id: int
    tipo: TipoTransacao
    descricao: str
    valor: Decimal
    usuario_id: int
    lar_id: int | None
    pago_por: int
    vencimento: date | None
    pago_em: date | None
    cartao_id: int | None
    recorrencia_id: int | None
    papel: PapelCategoria
    icone: str | None
    categoria: str

    @property
    def da_casa(self) -> bool:
        return self.lar_id is not None


def _para_lancamento(t: Transacao, c: Categoria) -> Lancamento:
    return Lancamento(
        id=t.id, tipo=t.tipo, descricao=t.descricao, valor=t.valor, usuario_id=t.usuario_id, lar_id=t.lar_id,
        pago_por=t.pago_por or t.usuario_id, vencimento=t.vencimento, pago_em=t.pago_em, cartao_id=t.cartao_id,
        recorrencia_id=t.recorrencia_id, papel=c.papel, icone=c.icone, categoria=c.nome,
    )


def lancamentos(db: Session, condicao, competencias: list[date]) -> list[Lancamento]:
    linhas = (
        db.query(Transacao, Categoria)
        .join(Categoria, Categoria.id == Transacao.categoria_id)
        .filter(condicao, Transacao.pulada.is_(False), Transacao.competencia.in_(competencias))
        .order_by(Transacao.vencimento.nulls_last(), Transacao.valor.desc(), Transacao.id)
        .all()
    )
    return [_para_lancamento(t, c) for t, c in linhas]


def pessoais_de(usuario_id: int):
    return and_(Transacao.usuario_id == usuario_id, Transacao.lar_id.is_(None))


def da_casa(escopo: Escopo):
    return Transacao.lar_id == escopo.lar_id if escopo.lar_id else Transacao.id.is_(None)


def visiveis(escopo: Escopo):
    return or_(pessoais_de(escopo.usuario_id), da_casa(escopo))


def renda_do_mes(db: Session, usuario_id: int, comp: date) -> Decimal:
    total = db.query(func.sum(Transacao.valor)).filter(
        pessoais_de(usuario_id),
        Transacao.tipo == TipoTransacao.RECEITA,
        Transacao.competencia == comp,
        Transacao.pulada.is_(False),
    ).scalar()
    return total or ZERO
