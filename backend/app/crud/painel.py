"""Consultas do painel reaproveitadas pelas rotas e pelo worker de lembretes (sem depender da camada HTTP)."""
from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.tipos import obrigatorio
from app.crud.carregar import Lancamento, da_casa, lancamentos, pessoais_de, renda_do_mes
from app.crud.escopo import Escopo
from app.crud.fatura import fatura_do_mes
from app.models.acerto import Acerto
from app.models.cartao import Cartao
from app.models.enums import TipoTransacao
from app.models.lar import Lar
from app.models.transacao import Transacao
from app.schemas.painel import ItemConta
from app.schemas.transacao import status_da_conta
from app.services.dinheiro import ZERO
from app.services.divisao import AcertoFeito, ItemCasa, ResultadoDivisao, calcular_divisao
from app.services.previsao import SaldoPrevistoCalculado, calcular_saldo_previsto

DESPESA = Transacao.tipo == TipoTransacao.DESPESA


def _eu_pago(lanc: Lancamento, escopo: Escopo) -> bool:
    return lanc.usuario_id == escopo.usuario_id if not lanc.da_casa else lanc.pago_por == escopo.usuario_id


def itens_a_pagar(db: Session, escopo: Escopo, comp: date, hoje: date) -> list[ItemConta]:
    """Contas que eu pago: pessoais com vencimento, da casa com pago_por = eu, e faturas dos meus cartões."""
    condicao = DESPESA & Transacao.vencimento.isnot(None) & Transacao.cartao_id.is_(None)
    condicao &= pessoais_de(escopo.usuario_id) | da_casa(escopo)
    itens = [
        ItemConta(
            tipo="transacao", id=l.id, cartao_id=None, descricao=l.descricao, valor=l.valor, vencimento=l.vencimento,
            status=status_da_conta(l.pago_em, l.vencimento, hoje), da_casa=l.da_casa,
        )
        for l in lancamentos(db, condicao, [comp])
        if _eu_pago(l, escopo)
    ]
    for cartao in db.query(Cartao).filter(Cartao.usuario_id == escopo.usuario_id).order_by(Cartao.id):
        fatura = fatura_do_mes(db, cartao, comp, hoje)
        if fatura.valor == ZERO:
            continue
        situacao = "pago" if fatura.status == "paga" else status_da_conta(None, fatura.vencimento, hoje)
        itens.append(ItemConta(
            tipo="fatura", id=cartao.id, cartao_id=cartao.id, descricao=f"Fatura {cartao.nome}", valor=fatura.valor,
            vencimento=fatura.vencimento, status=situacao, da_casa=cartao.lar_id is not None,
        ))
    return sorted(itens, key=lambda i: (i.vencimento, -i.valor))


def despesas_da_casa(db: Session, escopo: Escopo, comp: date) -> list[Lancamento]:
    if escopo.lar_id is None:
        return []
    return lancamentos(db, da_casa(escopo) & DESPESA, [comp])


def rendas_do_mes(db: Session, escopo: Escopo, comp: date) -> dict[int, Decimal]:
    return {m: renda_do_mes(db, m, comp) for m in escopo.membros}


def divisao_do_mes(db: Session, escopo: Escopo, comp: date) -> tuple[ResultadoDivisao, list[Lancamento], Lar]:
    lar = obrigatorio(db.get(Lar, escopo.lar_id), "casa")
    itens = despesas_da_casa(db, escopo, comp)
    acertos = [
        AcertoFeito(a.de_usuario, a.para_usuario, a.valor)
        for a in db.query(Acerto).filter(Acerto.lar_id == escopo.lar_id, Acerto.competencia == comp)
    ]
    resultado = calcular_divisao(
        [ItemCasa(l.id, l.descricao, l.valor, l.pago_por) for l in itens],
        list(escopo.membros), lar.regra_divisao, rendas_do_mes(db, escopo, comp), acertos,
    )
    return resultado, itens, lar


def minha_parte_da_casa(db: Session, escopo: Escopo, comp: date) -> Decimal:
    if escopo.lar_id is None:
        return ZERO
    resultado, _, _ = divisao_do_mes(db, escopo, comp)
    return resultado.parte_justa[escopo.usuario_id]


def saldo_previsto_do_mes(db: Session, escopo: Escopo, orcamento_dia_a_dia: Decimal, comp: date) -> SaldoPrevistoCalculado:
    despesas = lancamentos(db, pessoais_de(escopo.usuario_id) & DESPESA, [comp])
    contas = sum((l.valor for l in despesas if l.vencimento is not None or l.cartao_id is not None), ZERO)
    dia_a_dia = sum((l.valor for l in despesas if l.vencimento is None and l.cartao_id is None), ZERO)
    return calcular_saldo_previsto(
        renda_do_mes(db, escopo.usuario_id, comp),
        minha_parte_da_casa(db, escopo, comp),
        contas,
        gasto_dia_a_dia=dia_a_dia,
        orcamento=orcamento_dia_a_dia,
    )
