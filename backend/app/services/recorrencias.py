"""Contas fixas: geração sob demanda dos lançamentos de um mês.

Não há agendador. Sempre que alguém lê um mês, os lançamentos que faltam são criados.
A chave única (recorrencia_id, competencia) torna a geração idempotente, mesmo com
os dois membros abrindo o mesmo mês ao mesmo tempo.
"""
from datetime import date

from sqlalchemy import and_, or_, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.crud.escopo import Escopo
from app.models.cartao import Cartao
from app.models.recorrencia import Recorrencia
from app.models.transacao import Transacao
from app.importacao.normalizacao import chave_estabelecimento, normalizar_descricao
from app.services.datas import dia_no_mes, ultimo_dia


def vigente(inicio: date, fim: date | None, comp: date) -> bool:
    return inicio <= ultimo_dia(comp) and (fim is None or fim >= comp)


def recorrencias_do_escopo(db: Session, escopo: Escopo):
    """Recorrências pessoais de todos os membros (para a renda do casal) e as da casa."""
    pessoais = and_(Recorrencia.usuario_id.in_(escopo.membros), Recorrencia.lar_id.is_(None))
    condicao = pessoais if escopo.lar_id is None else or_(pessoais, Recorrencia.lar_id == escopo.lar_id)
    return db.query(Recorrencia).filter(condicao)


def lancamento_do_mes(rec: Recorrencia, comp: date, cartao: Cartao | None) -> dict:
    data = dia_no_mes(comp, rec.dia_vencimento)
    linha = {
        "tipo": rec.tipo,
        "descricao": rec.descricao,
        "estabelecimento": chave_estabelecimento(normalizar_descricao(rec.descricao))[:80],
        "valor": rec.valor_previsto,
        "data": data,
        "categoria_id": rec.categoria_id,
        "usuario_id": rec.usuario_id,
        "lar_id": rec.lar_id,
        "pago_por": rec.pago_por or rec.usuario_id,
        "competencia": comp,
        "recorrencia_id": rec.id,
        "vencimento": data,
        "pago_em": None,
        "cartao_id": None,
        "pulada": False,
    }
    if cartao is not None:
        # Assinatura no cartão: entra na fatura do mês, não é conta a pagar.
        linha.update(cartao_id=cartao.id, vencimento=None, pago_em=data, pago_por=cartao.usuario_id)
    return linha


def gerar_mes(db: Session, escopo: Escopo, comp: date) -> None:
    linhas = []
    for rec in recorrencias_do_escopo(db, escopo).filter(Recorrencia.ativa.is_(True)):
        if not vigente(rec.inicio, rec.fim, comp):
            continue
        cartao = db.get(Cartao, rec.cartao_id) if rec.cartao_id else None
        linhas.append(lancamento_do_mes(rec, comp, cartao))
    if not linhas:
        return
    db.execute(
        insert(Transacao)
        .values(linhas)
        .on_conflict_do_nothing(
            index_elements=["recorrencia_id", "competencia"],
            index_where=text("recorrencia_id IS NOT NULL"),
        )
    )
    db.commit()


def gerar_meses(db: Session, escopo: Escopo, competencias: list[date]) -> None:
    for comp in competencias:
        gerar_mes(db, escopo, comp)
