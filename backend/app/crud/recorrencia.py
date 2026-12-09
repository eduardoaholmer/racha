from datetime import date

from sqlalchemy.orm import Session, joinedload

from app.crud.escopo import Escopo, filtro_visivel
from app.models.categoria import Categoria
from app.models.enums import TipoTransacao
from app.models.recorrencia import Recorrencia
from app.models.transacao import Transacao
from app.schemas.recorrencia import RecorrenciaCreate
from app.services.datas import competencia_de, dia_no_mes


def get_recorrencia(db: Session, rec_id: int, escopo: Escopo) -> Recorrencia | None:
    return db.query(Recorrencia).filter(Recorrencia.id == rec_id, filtro_visivel(Recorrencia, escopo)).first()


def listar_recorrencias(db: Session, escopo: Escopo, tipo: TipoTransacao | None = None) -> list[Recorrencia]:
    query = db.query(Recorrencia).options(joinedload(Recorrencia.categoria)).filter(filtro_visivel(Recorrencia, escopo))
    if tipo is not None:
        query = query.filter(Recorrencia.tipo == tipo)
    return query.order_by(Recorrencia.dia_vencimento, Recorrencia.descricao).all()


def _aplicar(rec: Recorrencia, dados: RecorrenciaCreate, escopo: Escopo, categoria: Categoria) -> None:
    rec.descricao = dados.descricao
    rec.valor_previsto = dados.valor_previsto
    rec.tipo = categoria.tipo
    rec.categoria_id = categoria.id
    rec.dia_vencimento = dados.dia_vencimento
    rec.inicio = dados.inicio
    rec.fim = dados.fim
    rec.lar_id = escopo.lar_id if dados.da_casa else None
    rec.pago_por = dados.pago_por
    rec.cartao_id = dados.cartao_id
    rec.estimado = dados.estimado
    rec.destaque = dados.destaque
    rec.ativa = dados.ativa


def criar_recorrencia(db: Session, escopo: Escopo, dados: RecorrenciaCreate, categoria: Categoria) -> Recorrencia:
    rec = Recorrencia(usuario_id=escopo.usuario_id)
    _aplicar(rec, dados, escopo, categoria)
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


def _em_aberto_a_partir_de_agora(db: Session, rec: Recorrencia, hoje: date):
    """Lançamentos já gerados deste mês em diante que ainda não foram pagos."""
    return db.query(Transacao).filter(
        Transacao.recorrencia_id == rec.id,
        Transacao.competencia >= competencia_de(hoje),
        Transacao.pago_em.is_(None),
        Transacao.pulada.is_(False),
    )


def atualizar_recorrencia(
    db: Session, rec: Recorrencia, dados: RecorrenciaCreate, escopo: Escopo, categoria: Categoria, hoje: date
) -> Recorrencia:
    valor_antigo = rec.valor_previsto
    _aplicar(rec, dados, escopo, categoria)
    # Leva a mudança para os meses já gerados e em aberto; um valor ajustado à mão naquele mês é preservado.
    for t in _em_aberto_a_partir_de_agora(db, rec, hoje):
        if t.valor == valor_antigo:
            t.valor = rec.valor_previsto
        t.descricao = rec.descricao
        t.categoria_id = rec.categoria_id
        t.tipo = rec.tipo
        t.lar_id = rec.lar_id
        t.pago_por = rec.pago_por or rec.usuario_id
        if t.vencimento is not None:
            t.vencimento = t.data = dia_no_mes(t.competencia, rec.dia_vencimento)
    db.commit()
    db.refresh(rec)
    return rec


def deletar_recorrencia(db: Session, rec: Recorrencia, hoje: date) -> None:
    """Remove a conta fixa e os lançamentos dela ainda não pagos deste mês em diante; o histórico fica."""
    _em_aberto_a_partir_de_agora(db, rec, hoje).delete(synchronize_session=False)
    db.delete(rec)
    db.commit()
