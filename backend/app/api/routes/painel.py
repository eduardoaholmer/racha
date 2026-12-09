from collections import OrderedDict
from datetime import date, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import competencia_obrigatoria, get_db, get_escopo
from app.crud.carregar import Lancamento, da_casa, lancamentos, pessoais_de
from app.crud.escopo import Escopo
from app.crud.fatura import fatura_do_mes
from app.models.cartao import Cartao
from app.models.enums import TipoTransacao
from app.models.transacao import Transacao
from app.schemas.painel import ContasAPagar, DiaConta, ItemConta
from app.schemas.transacao import status_da_conta
from app.services.datas import competencia_de, somar_meses
from app.services.dinheiro import ZERO
from app.services.recorrencias import gerar_meses

router = APIRouter(tags=["Painel"])

DIAS_DE_ALERTA = 3


def _eu_pago(lanc: Lancamento, escopo: Escopo) -> bool:
    return lanc.usuario_id == escopo.usuario_id if not lanc.da_casa else lanc.pago_por == escopo.usuario_id


def itens_a_pagar(db: Session, escopo: Escopo, comp: date, hoje: date) -> list[ItemConta]:
    """Contas que eu pago: pessoais com vencimento, da casa com pago_por = eu, e faturas dos meus cartões."""
    condicao = (Transacao.tipo == TipoTransacao.DESPESA) & Transacao.vencimento.isnot(None) & Transacao.cartao_id.is_(None)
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
        status = "pago" if fatura.status == "paga" else status_da_conta(None, fatura.vencimento, hoje)
        itens.append(ItemConta(
            tipo="fatura", id=cartao.id, cartao_id=cartao.id, descricao=f"Fatura {cartao.nome}", valor=fatura.valor,
            vencimento=fatura.vencimento, status=status, da_casa=cartao.lar_id is not None,
        ))
    return sorted(itens, key=lambda i: (i.vencimento, -i.valor))


@router.get("/contas-a-pagar", response_model=ContasAPagar)
def contas_a_pagar(
    competencia: date = Depends(competencia_obrigatoria),
    db: Session = Depends(get_db),
    escopo: Escopo = Depends(get_escopo),
):
    gerar_meses(db, escopo, [competencia])
    itens = itens_a_pagar(db, escopo, competencia, date.today())
    abertos = [i for i in itens if i.status != "pago"]
    dias: OrderedDict[int, DiaConta] = OrderedDict()
    for i in itens:
        dia = dias.setdefault(i.vencimento.day, DiaConta(dia=i.vencimento.day, quantidade=0, total=ZERO))
        dia.quantidade += 1
        dia.total += i.valor
    return ContasAPagar(
        total=sum((i.valor for i in itens), ZERO),
        em_aberto=sum((i.valor for i in abertos), ZERO),
        pagas=len(itens) - len(abertos),
        quantidade=len(itens),
        proxima=min((i.vencimento for i in abertos), default=None),
        dias=sorted(dias.values(), key=lambda d: d.dia),
        itens=itens,
    )


@router.get("/contas-a-pagar/alertas", response_model=list[ItemConta])
def alertas(db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    hoje = date.today()
    atual = competencia_de(hoje)
    meses = [somar_meses(atual, -1), atual, somar_meses(atual, 1)]
    gerar_meses(db, escopo, meses)
    limite = hoje + timedelta(days=DIAS_DE_ALERTA)
    itens = [i for comp in meses for i in itens_a_pagar(db, escopo, comp, hoje)]
    return [i for i in itens if i.status != "pago" and i.vencimento <= limite]
