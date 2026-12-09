from collections import OrderedDict
from datetime import date, timedelta
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import competencia_obrigatoria, get_current_usuario, get_db, get_escopo
from app.crud.carregar import Lancamento, da_casa, lancamentos, pessoais_de, renda_do_mes, visiveis
from app.crud.escopo import Escopo
from app.crud.fatura import fatura_do_mes
from app.models.acerto import Acerto
from app.models.cartao import Cartao
from app.models.categoria import Categoria
from app.models.enums import PapelCategoria, TipoTransacao
from app.models.lar import Lar
from app.models.recorrencia import Recorrencia
from app.models.transacao import Transacao
from app.models.usuario import Usuario
from app.schemas.painel import (
    AcertoPendente,
    ContasAPagar,
    Destaque,
    DiaConta,
    Divisao,
    ItemConta,
    ItemMoradia,
    LinhaDivisao,
    MembroDivisao,
    Moradia,
    PontoReserva,
    Reserva,
    SaldoPrevisto,
)
from app.schemas.transacao import status_da_conta
from app.services.datas import competencia_de, somar_meses
from app.services.dinheiro import ZERO, centavos, percentual
from app.services.divisao import AcertoFeito, ItemCasa, ResultadoDivisao, calcular_divisao, fracao_de
from app.services.moradia import REFERENCIA, calcular_moradia
from app.services.previsao import calcular_saldo_previsto
from app.services.recorrencias import gerar_meses

router = APIRouter(tags=["Painel"])

DIAS_DE_ALERTA = 3
DESPESA = Transacao.tipo == TipoTransacao.DESPESA


# ---------- Contas a pagar ----------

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


# ---------- Divisão da casa ----------

def _despesas_da_casa(db: Session, escopo: Escopo, comp: date) -> list[Lancamento]:
    if escopo.lar_id is None:
        return []
    return lancamentos(db, da_casa(escopo) & DESPESA, [comp])


def _rendas(db: Session, escopo: Escopo, comp: date) -> dict[int, Decimal]:
    return {m: renda_do_mes(db, m, comp) for m in escopo.membros}


def _divisao(db: Session, escopo: Escopo, comp: date) -> tuple[ResultadoDivisao, list[Lancamento], Lar]:
    lar = db.get(Lar, escopo.lar_id)
    itens = _despesas_da_casa(db, escopo, comp)
    acertos = [
        AcertoFeito(a.de_usuario, a.para_usuario, a.valor)
        for a in db.query(Acerto).filter(Acerto.lar_id == escopo.lar_id, Acerto.competencia == comp)
    ]
    resultado = calcular_divisao(
        [ItemCasa(l.id, l.descricao, l.valor, l.pago_por) for l in itens],
        list(escopo.membros), lar.regra_divisao, _rendas(db, escopo, comp), acertos,
    )
    return resultado, itens, lar


def _exigir_lar(escopo: Escopo) -> None:
    if escopo.lar_id is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Você ainda não faz parte de uma casa")


def _resposta_divisao(resultado: ResultadoDivisao, itens: list[Lancamento], lar: Lar, escopo: Escopo) -> Divisao:
    membros = [
        MembroDivisao(
            usuario_id=m.usuario_id, nome=m.usuario.nome, cor=m.cor, eu=m.usuario_id == escopo.usuario_id,
            pago=resultado.pago[m.usuario_id], pct_pago=resultado.pct_pago[m.usuario_id],
            parte_justa=resultado.parte_justa[m.usuario_id],
        )
        for m in lar.membros
    ]
    membros.sort(key=lambda m: not m.eu)  # quem está vendo vem primeiro
    pendente = None
    if resultado.pendente:
        de, para, valor = resultado.pendente
        pendente = AcertoPendente(de_usuario=de, para_usuario=para, valor=valor)
    return Divisao(
        regra=lar.regra_divisao, total=resultado.total, membros=membros,
        linhas=[LinhaDivisao(id=l.id, descricao=l.descricao, valor=l.valor, pago_por=l.pago_por) for l in itens],
        pendente=pendente, acertado=resultado.acertado,
    )


@router.get("/divisao", response_model=Divisao)
def divisao(
    competencia: date = Depends(competencia_obrigatoria),
    db: Session = Depends(get_db),
    escopo: Escopo = Depends(get_escopo),
):
    _exigir_lar(escopo)
    gerar_meses(db, escopo, [competencia])
    return _resposta_divisao(*_divisao(db, escopo, competencia), escopo)


@router.post("/acertos", response_model=Divisao)
def registrar_acerto(
    competencia: date = Depends(competencia_obrigatoria),
    db: Session = Depends(get_db),
    escopo: Escopo = Depends(get_escopo),
):
    _exigir_lar(escopo)
    gerar_meses(db, escopo, [competencia])
    resultado, _, _ = _divisao(db, escopo, competencia)
    if resultado.pendente:
        de, para, valor = resultado.pendente
        db.add(Acerto(lar_id=escopo.lar_id, competencia=competencia, de_usuario=de, para_usuario=para, valor=valor))
        db.commit()
    return _resposta_divisao(*_divisao(db, escopo, competencia), escopo)


# ---------- Saldo previsto ----------

def _minha_parte_da_casa(db: Session, escopo: Escopo, comp: date) -> Decimal:
    if escopo.lar_id is None:
        return ZERO
    resultado, _, _ = _divisao(db, escopo, comp)
    return resultado.parte_justa[escopo.usuario_id]


@router.get("/saldo-previsto", response_model=SaldoPrevisto)
def saldo_previsto(
    competencia: date = Depends(competencia_obrigatoria),
    db: Session = Depends(get_db),
    escopo: Escopo = Depends(get_escopo),
    usuario: Usuario = Depends(get_current_usuario),
):
    gerar_meses(db, escopo, [competencia])
    despesas = lancamentos(db, pessoais_de(escopo.usuario_id) & DESPESA, [competencia])
    contas = sum((l.valor for l in despesas if l.vencimento is not None or l.cartao_id is not None), ZERO)
    dia_a_dia = sum((l.valor for l in despesas if l.vencimento is None and l.cartao_id is None), ZERO)
    calc = calcular_saldo_previsto(
        renda_do_mes(db, escopo.usuario_id, competencia),
        _minha_parte_da_casa(db, escopo, competencia),
        contas,
        gasto_dia_a_dia=dia_a_dia,
        orcamento=usuario.orcamento_dia_a_dia,
    )
    return SaldoPrevisto(**calc.__dict__, tem_lar=escopo.lar_id is not None)


# ---------- Moradia ----------

@router.get("/moradia", response_model=Moradia)
def moradia(
    competencia: date = Depends(competencia_obrigatoria),
    base: Literal["pessoal", "casal"] = Query("pessoal"),
    db: Session = Depends(get_db),
    escopo: Escopo = Depends(get_escopo),
):
    gerar_meses(db, escopo, [competencia])
    da_casa_itens = [l for l in _despesas_da_casa(db, escopo, competencia) if l.papel == PapelCategoria.MORADIA]
    minhas = [
        l for l in lancamentos(db, pessoais_de(escopo.usuario_id) & DESPESA, [competencia])
        if l.papel == PapelCategoria.MORADIA
    ]
    rendas = _rendas(db, escopo, competencia)
    if base == "casal":
        renda = sum(rendas.values(), ZERO)
        itens = [(l.descricao, l.icone, l.valor) for l in da_casa_itens + minhas]
    else:
        renda = rendas[escopo.usuario_id]
        fracao = Decimal("1")
        if escopo.lar_id is not None:
            regra = db.get(Lar, escopo.lar_id).regra_divisao
            fracao = fracao_de(escopo.usuario_id, list(escopo.membros), regra, rendas)
        itens = [(l.descricao, l.icone, centavos(l.valor * fracao)) for l in da_casa_itens]
        itens += [(l.descricao, l.icone, l.valor) for l in minhas]
    calc = calcular_moradia(itens, renda)
    return Moradia(
        base=base, valor=calc.valor, renda=calc.renda, pct=calc.pct, faixa=calc.faixa, referencia=REFERENCIA,
        itens=[ItemMoradia(descricao=d, icone=i, valor=v) for d, i, v in calc.itens],
    )


# ---------- Reserva ----------

@router.get("/reserva", response_model=Reserva)
def reserva(db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    linhas = (
        db.query(Transacao.competencia, Transacao.lar_id, Transacao.tipo, func.sum(Transacao.valor))
        .join(Categoria, Categoria.id == Transacao.categoria_id)
        .filter(
            visiveis(escopo),
            Categoria.papel == PapelCategoria.RESERVA,
            Transacao.pago_em.isnot(None),
            Transacao.pulada.is_(False),
        )
        .group_by(Transacao.competencia, Transacao.lar_id, Transacao.tipo)
        .all()
    )
    casa = pessoal = ZERO
    por_mes: dict[date, Decimal] = {}
    for comp, lar_id, tipo, valor in linhas:
        movimento = valor if tipo == TipoTransacao.DESPESA else -valor  # despesa = aporte, receita = resgate
        if lar_id is None:
            pessoal += movimento
        else:
            casa += movimento
        por_mes[comp] = por_mes.get(comp, ZERO) + movimento
    serie, acumulado = [], ZERO
    for comp in sorted(por_mes):
        acumulado += por_mes[comp]
        serie.append(PontoReserva(competencia=comp, acumulado=centavos(acumulado)))
    total = casa + pessoal
    meta = db.get(Lar, escopo.lar_id).meta_reserva if escopo.lar_id else None
    return Reserva(
        casa=centavos(casa), pessoal=centavos(pessoal), total=centavos(total), meta=meta,
        pct_meta=percentual(total, meta) if meta else None, serie=serie,
    )


# ---------- Destaques ----------

@router.get("/destaques", response_model=list[Destaque])
def destaques(
    competencia: date = Depends(competencia_obrigatoria),
    db: Session = Depends(get_db),
    escopo: Escopo = Depends(get_escopo),
):
    gerar_meses(db, escopo, [competencia])
    linhas = (
        db.query(Transacao, Recorrencia, Categoria)
        .join(Recorrencia, Recorrencia.id == Transacao.recorrencia_id)
        .join(Categoria, Categoria.id == Transacao.categoria_id)
        .filter(
            visiveis(escopo), Transacao.competencia == competencia, Transacao.pulada.is_(False),
            Recorrencia.destaque.is_(True),
        )
        .order_by(Transacao.vencimento.nulls_last(), Transacao.id)
        .all()
    )
    return [
        Destaque(
            id=t.id, descricao=t.descricao, valor=t.valor, estimado=r.estimado, vencimento=t.vencimento,
            status=status_da_conta(t.pago_em, t.vencimento), categoria=c.nome, icone=c.icone,
        )
        for t, r, c in linhas
    ]
