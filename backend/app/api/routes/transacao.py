from typing import Annotated

from fastapi import APIRouter, Path, Query, status

from app.api.deps import PeriodoFiltro, Sessao, UsuarioAtual
from app.models.enums import TipoTransacao
from app.models.transacao import Transacao
from app.schemas.transacao import TransacaoCreate, TransacaoResponse, TransacaoUpdate
from app.services import transacao

router = APIRouter(prefix="/transacoes", tags=["Transações"])
TransacaoId = Annotated[int, Path(gt=0, le=2_147_483_647)]


@router.post("/", response_model=TransacaoResponse, status_code=status.HTTP_201_CREATED)
def criar(dados: TransacaoCreate, db: Sessao, usuario: UsuarioAtual) -> Transacao:
    return transacao.criar(db, usuario.id, dados)


@router.get("/", response_model=list[TransacaoResponse])
def listar(
    db: Sessao,
    usuario: UsuarioAtual,
    periodo: PeriodoFiltro,
    tipo: TipoTransacao | None = None,
    categoria_id: Annotated[int | None, Query(gt=0, le=2_147_483_647)] = None,
) -> list[Transacao]:
    return transacao.listar(db, usuario.id, tipo, categoria_id, periodo.ano, periodo.mes)


@router.get("/{transacao_id}", response_model=TransacaoResponse)
def obter(transacao_id: TransacaoId, db: Sessao, usuario: UsuarioAtual) -> Transacao:
    return transacao.obter(db, transacao_id, usuario.id)


@router.put("/{transacao_id}", response_model=TransacaoResponse)
def atualizar(
    transacao_id: TransacaoId, dados: TransacaoUpdate, db: Sessao, usuario: UsuarioAtual
) -> Transacao:
    return transacao.atualizar(db, transacao_id, usuario.id, dados)


@router.delete("/{transacao_id}", status_code=status.HTTP_204_NO_CONTENT)
def excluir(transacao_id: TransacaoId, db: Sessao, usuario: UsuarioAtual) -> None:
    transacao.excluir(db, transacao_id, usuario.id)
