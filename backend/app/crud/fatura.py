from collections.abc import Mapping
from datetime import date

from sqlalchemy.orm import Session, joinedload

from app.core.tipos import obrigatorio
from app.models.cartao import Cartao, FaturaPaga
from app.models.transacao import Transacao
from app.models.usuario import Usuario
from app.schemas.cartao import CartaoComFaturas, CartaoResponse, FaturaResumo
from app.services.datas import fechamento_da_fatura, somar_meses, vencimento_da_fatura
from app.services.dinheiro import ZERO, centavos
from app.services.faturas import Compra, limite_livre, status_fatura, totais_por_competencia

MESES_PROJETADOS = 3


def compras_do_cartao(db: Session, cartao_id: int) -> list[Compra]:
    linhas = db.query(Transacao.competencia, Transacao.valor).filter(
        Transacao.cartao_id == cartao_id, Transacao.pulada.is_(False)
    )
    return [Compra(cartao_id, comp, valor) for comp, valor in linhas]


def compras_da_fatura(db: Session, cartao_id: int, comp: date) -> list[Transacao]:
    """A fatura é do cartão inteiro: lista todas as compras nele, pessoais ou da casa."""
    return (
        db.query(Transacao)
        .options(joinedload(Transacao.categoria))
        .filter(Transacao.cartao_id == cartao_id, Transacao.competencia == comp, Transacao.pulada.is_(False))
        .order_by(Transacao.data.desc(), Transacao.id.desc())
        .all()
    )


def pagamentos_do_cartao(db: Session, cartao_id: int) -> dict[date, FaturaPaga]:
    return {f.competencia: f for f in db.query(FaturaPaga).filter(FaturaPaga.cartao_id == cartao_id)}


def resumo_fatura(cartao: Cartao, comp: date, totais: Mapping[date, object], pagas: set[date], hoje: date) -> FaturaResumo:
    return FaturaResumo(
        competencia=comp,
        valor=centavos(totais.get(comp, ZERO)),
        status=status_fatura(hoje, comp, cartao.dia_fechamento, comp in pagas),
        fechamento=fechamento_da_fatura(comp, cartao.dia_fechamento),
        vencimento=vencimento_da_fatura(comp, cartao.dia_fechamento, cartao.dia_vencimento),
    )


def fatura_do_mes(db: Session, cartao: Cartao, comp: date, hoje: date) -> FaturaResumo:
    totais = totais_por_competencia(compras_do_cartao(db, cartao.id))
    return resumo_fatura(cartao, comp, totais, set(pagamentos_do_cartao(db, cartao.id)), hoje)


def resumo_do_cartao(db: Session, cartao: Cartao, comp: date, hoje: date) -> CartaoComFaturas:
    compras = compras_do_cartao(db, cartao.id)
    totais = totais_por_competencia(compras)
    pagas = set(pagamentos_do_cartao(db, cartao.id))
    proximas = [resumo_fatura(cartao, somar_meses(comp, i), totais, pagas, hoje) for i in range(MESES_PROJETADOS)]
    return CartaoComFaturas(
        **CartaoResponse.model_validate(cartao).model_dump(exclude={"da_casa"}),
        titular=obrigatorio(db.get(Usuario, cartao.usuario_id), "titular").nome,
        limite_livre=limite_livre(cartao.limite, compras, pagas),
        fatura=proximas[0],
        proximas=proximas,
    )


def pagar_fatura(db: Session, cartao: Cartao, comp: date, hoje: date) -> None:
    if db.query(FaturaPaga).filter_by(cartao_id=cartao.id, competencia=comp).first() is None:
        valor = fatura_do_mes(db, cartao, comp, hoje).valor
        db.add(FaturaPaga(cartao_id=cartao.id, competencia=comp, valor=valor, pago_em=hoje))
        db.commit()


def desfazer_pagamento(db: Session, cartao: Cartao, comp: date) -> None:
    db.query(FaturaPaga).filter_by(cartao_id=cartao.id, competencia=comp).delete()
    db.commit()
