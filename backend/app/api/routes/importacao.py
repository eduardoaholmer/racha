from datetime import date, timedelta

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_db, get_escopo
from app.crud.cartao import get_cartao
from app.crud.categoria import get_categoria
from app.crud.escopo import Escopo, filtro_visivel
from app.importacao.assinaturas import Ocorrencia, detectar_assinaturas
from app.importacao.parsers import LIMITE_BYTES, ArquivoInvalido
from app.importacao.pipeline import ErroImportacao, confirmar_item, descartar_item, desfazer, importar
from app.models.enums import TipoTransacao
from app.models.importacao import Importacao, ImportacaoItem
from app.models.transacao import Transacao
from app.schemas.importacao import (
    AssinaturaResponse,
    Assinaturas,
    ConfirmarItem,
    ImportacaoDetalhe,
    ImportacaoItemResponse,
    ImportacaoResumo,
)
from app.services.dinheiro import ZERO

router = APIRouter(tags=["Importação"])
EXTENSOES = (".ofx", ".csv", ".txt")


def _erro(detalhe: str, codigo: int = status.HTTP_400_BAD_REQUEST) -> HTTPException:
    return HTTPException(status_code=codigo, detail=detalhe)


def _lote_ou_404(db: Session, lote_id: int, escopo: Escopo) -> Importacao:
    # Lote é de quem importou: o extrato bruto pode ter gastos pessoais.
    lote = db.query(Importacao).filter_by(id=lote_id, usuario_id=escopo.usuario_id).first()
    if lote is None:
        raise _erro("Importação não encontrada", status.HTTP_404_NOT_FOUND)
    return lote


def _item_ou_404(db: Session, item_id: int, escopo: Escopo) -> ImportacaoItem:
    item = (
        db.query(ImportacaoItem)
        .join(Importacao)
        .filter(ImportacaoItem.id == item_id, Importacao.usuario_id == escopo.usuario_id)
        .first()
    )
    if item is None:
        raise _erro("Item não encontrado", status.HTTP_404_NOT_FOUND)
    return item


@router.post("/importacoes", response_model=ImportacaoResumo, status_code=status.HTTP_201_CREATED)
async def enviar(
    arquivo: UploadFile = File(...),
    cartao_id: int | None = Form(None),
    db: Session = Depends(get_db),
    escopo: Escopo = Depends(get_escopo),
):
    nome = arquivo.filename or "extrato"
    if not nome.lower().endswith(EXTENSOES):
        raise _erro("Envie um arquivo .ofx ou .csv")
    conteudo = await arquivo.read(LIMITE_BYTES + 1)
    if len(conteudo) > LIMITE_BYTES:
        raise _erro("Arquivo maior que 2 MB", status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)
    cartao = None
    if cartao_id is not None:
        cartao = get_cartao(db, cartao_id, escopo)
        if cartao is None:
            raise _erro("Cartão inválido")
    try:
        lote, ja_existia = importar(db, escopo, nome, conteudo, cartao)
    except (ArquivoInvalido, ErroImportacao) as e:
        db.rollback()
        raise _erro(str(e)) from e
    resposta = ImportacaoResumo.model_validate(lote)
    resposta.ja_existia = ja_existia
    return resposta


@router.get("/importacoes", response_model=list[ImportacaoResumo])
def listar(db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    return db.query(Importacao).filter_by(usuario_id=escopo.usuario_id).order_by(Importacao.created_at.desc()).limit(50).all()


@router.get("/importacoes/revisao", response_model=list[ImportacaoItemResponse])
def pendentes(db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    return (
        db.query(ImportacaoItem)
        .join(Importacao)
        .options(joinedload(ImportacaoItem.categoria_sugerida))
        .filter(Importacao.usuario_id == escopo.usuario_id, ImportacaoItem.status == "revisar")
        .order_by(ImportacaoItem.data.desc(), ImportacaoItem.id)
        .all()
    )


@router.get("/importacoes/{lote_id}", response_model=ImportacaoDetalhe)
def detalhe(lote_id: int, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    return _lote_ou_404(db, lote_id, escopo)


@router.delete("/importacoes/{lote_id}", status_code=status.HTTP_204_NO_CONTENT)
def desfazer_lote(lote_id: int, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    desfazer(db, _lote_ou_404(db, lote_id, escopo))


@router.post("/importacoes/itens/{item_id}/confirmar", response_model=ImportacaoItemResponse)
def confirmar(item_id: int, dados: ConfirmarItem, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    item = _item_ou_404(db, item_id, escopo)
    if item.status != "revisar":
        raise _erro("Este item já foi resolvido", status.HTTP_409_CONFLICT)
    categoria = get_categoria(db, dados.categoria_id, escopo)
    if categoria is None:
        raise _erro("Categoria inválida")
    esperado = TipoTransacao.DESPESA if item.valor < 0 else TipoTransacao.RECEITA
    if categoria.tipo != esperado:
        raise _erro("Saída precisa de categoria de despesa; entrada, de receita")
    if dados.da_casa and escopo.lar_id is None:
        raise _erro("Você ainda não faz parte de uma casa compartilhada")
    return confirmar_item(db, escopo, item, categoria, dados.da_casa)


@router.post("/importacoes/itens/{item_id}/ignorar", response_model=ImportacaoItemResponse)
def ignorar(item_id: int, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    item = _item_ou_404(db, item_id, escopo)
    if item.status != "revisar":
        raise _erro("Este item já foi resolvido", status.HTTP_409_CONFLICT)
    return descartar_item(db, item)


@router.get("/assinaturas", response_model=Assinaturas)
def assinaturas(db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    hoje = date.today()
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
    achadas = detectar_assinaturas([Ocorrencia(e, d, dt, v) for e, d, dt, v in linhas], hoje)
    ativas = [a for a in achadas if a.ativa]
    return Assinaturas(
        total_mensal=sum((a.valor_mensal for a in ativas), ZERO),
        ativas=len(ativas),
        itens=[AssinaturaResponse(**a.__dict__) for a in achadas],
    )
