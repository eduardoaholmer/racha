from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.categoria import Categoria
from app.models.enums import TipoTransacao
from app.models.transacao import Transacao
from app.repositories import categoria as categorias
from app.repositories import transacao as transacoes
from app.schemas.transacao import TransacaoCreate, TransacaoUpdate
from app.services.erros import CategoriaInvalida, NaoEncontrado


def listar(
    db: Session,
    usuario_id: int,
    tipo: TipoTransacao | None,
    categoria_id: int | None,
    ano: int | None,
    mes: int | None,
) -> list[Transacao]:
    return transacoes.listar_transacoes(db, usuario_id, tipo, categoria_id, ano, mes)


def obter(db: Session, transacao_id: int, usuario_id: int) -> Transacao:
    transacao = transacoes.get_transacao(db, transacao_id, usuario_id)
    if transacao is None:
        raise NaoEncontrado("Transação não encontrada")
    return transacao


def criar(db: Session, usuario_id: int, dados: TransacaoCreate) -> Transacao:
    categoria = _obter_categoria(db, dados.categoria_id, usuario_id)
    transacao = transacoes.criar_transacao(db, usuario_id, dados, categoria.tipo)
    return _salvar(db, transacao)


def atualizar(
    db: Session, transacao_id: int, usuario_id: int, dados: TransacaoUpdate
) -> Transacao:
    transacao = obter(db, transacao_id, usuario_id)
    categoria = _obter_categoria(db, dados.categoria_id, usuario_id)
    transacoes.atualizar_transacao(transacao, dados, categoria.tipo)
    return _salvar(db, transacao)


def excluir(db: Session, transacao_id: int, usuario_id: int) -> None:
    transacoes.deletar_transacao(db, obter(db, transacao_id, usuario_id))
    db.commit()


def _obter_categoria(db: Session, categoria_id: int, usuario_id: int) -> Categoria:
    categoria = categorias.get_categoria(db, categoria_id, usuario_id)
    if categoria is None:
        raise CategoriaInvalida("Categoria inválida")
    return categoria


def _salvar(db: Session, transacao: Transacao) -> Transacao:
    try:
        db.commit()
    except IntegrityError as erro:
        db.rollback()
        constraint = getattr(getattr(erro.orig, "diag", None), "constraint_name", None)
        if constraint == "transacoes_categoria_id_fkey":
            raise CategoriaInvalida("Categoria inválida") from erro
        raise
    db.refresh(transacao)
    return transacao
