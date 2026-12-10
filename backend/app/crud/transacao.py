import uuid
from datetime import date

from sqlalchemy.orm import Session, joinedload

from app.core.tipos import obrigatorio
from app.crud.escopo import Escopo, filtro_visivel
from app.importacao.normalizacao import chave_estabelecimento, normalizar_descricao
from app.models.cartao import Cartao
from app.models.categoria import Categoria
from app.models.enums import TipoTransacao
from app.models.transacao import Transacao
from app.schemas.transacao import TransacaoCreate, TransacaoUpdate
from app.services.datas import competencia_da_compra, competencia_de, dia_no_mes, somar_meses
from app.services.dinheiro import dividir_em_parcelas


def visiveis(db: Session, escopo: Escopo):
    return db.query(Transacao).filter(filtro_visivel(Transacao, escopo), Transacao.pulada.is_(False))


def get_transacao(db: Session, transacao_id: int, escopo: Escopo) -> Transacao | None:
    return (
        visiveis(db, escopo)
        .options(joinedload(Transacao.categoria))
        .filter(Transacao.id == transacao_id)
        .first()
    )


def listar_transacoes(
    db: Session,
    escopo: Escopo,
    tipo: TipoTransacao | None = None,
    categoria_id: int | None = None,
    competencia: date | None = None,
    cartao_id: int | None = None,
) -> list[Transacao]:
    query = visiveis(db, escopo).options(joinedload(Transacao.categoria))
    if tipo is not None:
        query = query.filter(Transacao.tipo == tipo)
    if categoria_id is not None:
        query = query.filter(Transacao.categoria_id == categoria_id)
    if competencia is not None:
        query = query.filter(Transacao.competencia == competencia)
    if cartao_id is not None:
        query = query.filter(Transacao.cartao_id == cartao_id)
    return query.order_by(Transacao.data.desc(), Transacao.id.desc()).all()


def _aplicar_campos(
    transacao: Transacao,
    dados: TransacaoCreate,
    escopo: Escopo,
    categoria: Categoria,
    cartao: Cartao | None,
) -> None:
    transacao.descricao = dados.descricao
    transacao.estabelecimento = chave_estabelecimento(normalizar_descricao(dados.descricao))[:80]
    transacao.valor = dados.valor
    transacao.data = dados.data
    transacao.categoria_id = categoria.id
    transacao.tipo = categoria.tipo
    transacao.lar_id = escopo.lar_id if dados.da_casa else None
    transacao.cartao_id = cartao.id if cartao else None
    if cartao is not None:
        # Compra no cartão: entra na fatura, quem paga é o titular.
        transacao.competencia = competencia_da_compra(dados.data, cartao.dia_fechamento)
        transacao.vencimento = None
        transacao.pago_em = dados.data
        transacao.pago_por = cartao.usuario_id
        return
    transacao.competencia = competencia_de(dados.data)
    transacao.pago_por = dados.pago_por or transacao.pago_por or escopo.usuario_id
    transacao.vencimento = dados.vencimento
    if dados.vencimento is None:
        transacao.pago_em = dados.data
    elif transacao.id is None:
        transacao.pago_em = None  # conta nova com vencimento nasce em aberto; numa edição o status é mantido


def criar_transacao(
    db: Session, escopo: Escopo, dados: TransacaoCreate, categoria: Categoria, cartao: Cartao | None
) -> Transacao:
    if dados.parcelas == 1:
        transacao = Transacao(usuario_id=escopo.usuario_id, client_id=dados.client_id)
        _aplicar_campos(transacao, dados, escopo, categoria, cartao)
        db.add(transacao)
        db.commit()
        db.refresh(transacao)
        return transacao

    grupo = uuid.uuid4()
    valores = dividir_em_parcelas(dados.valor, dados.parcelas)
    primeira: Transacao | None = None
    for i, valor in enumerate(valores):
        mes = somar_meses(competencia_de(dados.data), i)
        parcela = dados.model_copy(update={"valor": valor, "data": dia_no_mes(mes, dados.data.day)})
        transacao = Transacao(
            usuario_id=escopo.usuario_id,
            parcela_grupo=grupo,
            parcela_num=i + 1,
            parcela_total=dados.parcelas,
            client_id=dados.client_id if i == 0 else None,
        )
        _aplicar_campos(transacao, parcela, escopo, categoria, cartao)
        db.add(transacao)
        primeira = primeira or transacao
    db.commit()
    primeira = obrigatorio(primeira, "primeira parcela")
    db.refresh(primeira)
    return primeira


def get_por_client_id(db: Session, client_id) -> Transacao | None:
    """Sem filtro de escopo de propósito: quem chama decide se o dono confere."""
    return db.query(Transacao).options(joinedload(Transacao.categoria)).filter(Transacao.client_id == client_id).first()


def atualizar_transacao(
    db: Session, transacao: Transacao, dados: TransacaoUpdate, escopo: Escopo, categoria: Categoria, cartao: Cartao | None
) -> Transacao:
    _aplicar_campos(transacao, dados, escopo, categoria, cartao)
    db.commit()
    db.refresh(transacao)
    return transacao


def deletar_transacao(db: Session, transacao: Transacao) -> None:
    if transacao.recorrencia_id is not None:
        # Lançamento gerado por conta fixa: some deste mês sem ser recriado.
        transacao.pulada = True
    else:
        db.delete(transacao)
    db.commit()


def marcar_pagamento(db: Session, transacao: Transacao, pago_em: date | None) -> Transacao:
    transacao.pago_em = pago_em
    db.commit()
    db.refresh(transacao)
    return transacao
