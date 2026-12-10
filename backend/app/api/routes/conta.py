"""Privacidade: exportar os próprios dados e apagar a conta (LGPD art. 18: acesso, portabilidade e eliminação)."""
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import inspect, select, update
from sqlalchemy.orm import Session

from app.api.deps import get_current_usuario, get_db, get_escopo
from app.core.config import settings
from app.core.security import verificar_senha
from app.crud.escopo import Escopo, filtro_visivel
from app.models.acerto import Acerto
from app.models.automacao import Orcamento, RegraAutomacao
from app.models.cartao import Cartao
from app.models.categoria import Categoria
from app.models.importacao import Importacao, ImportacaoItem
from app.models.lar import Lar
from app.models.notificacao import Lembrete, PreferenciaNotificacao
from app.models.recorrencia import Recorrencia
from app.models.transacao import Transacao
from app.models.usuario import Usuario

router = APIRouter(prefix="/conta", tags=["Privacidade"])

# Itens que podem ser pessoais ou da casa (têm usuario_id e lar_id): mesmas regras de visibilidade do app.
COMPARTILHAVEIS: dict[str, Any] = {
    "categorias": Categoria, "transacoes": Transacao, "contas_fixas": Recorrencia, "cartoes": Cartao,
    "regras": RegraAutomacao, "orcamentos": Orcamento, "importacoes": Importacao,
}
NUNCA_EXPORTAR = {"senha_hash", "calendario_token_hash"}


def _valor(v):
    if isinstance(v, Decimal):
        return str(v)
    if isinstance(v, date | datetime):
        return v.isoformat()
    if isinstance(v, Enum):
        return v.value
    return v


def _linha(obj) -> dict:
    return {c.key: _valor(getattr(obj, c.key)) for c in inspect(obj).mapper.column_attrs if c.key not in NUNCA_EXPORTAR}


@router.get("/exportar")
def exportar(db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo), usuario: Usuario = Depends(get_current_usuario)):
    """Tudo o que a pessoa vê no app, em JSON legível por máquina. Sem segredos (hash de senha, tokens, chaves de push)."""
    dados: dict = {"gerado_em": datetime.now().isoformat(timespec="seconds"), "usuario": _linha(usuario)}
    for nome, model in COMPARTILHAVEIS.items():
        dados[nome] = [_linha(o) for o in db.scalars(select(model).where(filtro_visivel(model, escopo)).order_by(model.id))]
    ids_lotes = [lote["id"] for lote in dados["importacoes"]]
    dados["itens_importados"] = [_linha(o) for o in db.scalars(select(ImportacaoItem).where(ImportacaoItem.importacao_id.in_(ids_lotes)))]
    if escopo.lar_id:
        dados["casa"] = _linha(db.get(Lar, escopo.lar_id))
        dados["acertos"] = [_linha(o) for o in db.scalars(select(Acerto).where(Acerto.lar_id == escopo.lar_id))]
    pref = db.get(PreferenciaNotificacao, usuario.id)
    dados["preferencias_notificacao"] = _linha(pref) if pref else None
    dados["lembretes"] = [_linha(o) for o in db.scalars(select(Lembrete).where(Lembrete.usuario_id == usuario.id))]
    return JSONResponse(dados, headers={"Content-Disposition": f'attachment; filename="racha-dados-{date.today()}.json"'})


class ConfirmarExclusao(BaseModel):
    senha: str = Field(min_length=1, max_length=128)


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def apagar_conta(
    dados: ConfirmarExclusao, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo),
    usuario: Usuario = Depends(get_current_usuario),
) -> None:
    """Apaga a conta e os dados pessoais. Exige a senha de novo (um token roubado não basta).

    Itens DA CASA lançados por esta pessoa passam para quem fica: são histórico do casal, e apagá-los
    mudaria as contas e a divisão da outra pessoa. Sem ninguém na casa, a casa inteira é apagada.
    """
    if not verificar_senha(dados.senha, usuario.senha_hash):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Senha incorreta")
    if settings.demo and usuario.email.endswith("@demo.dev"):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "A conta de demonstração não pode ser apagada")
    fica = escopo.parceiro_id
    if escopo.lar_id and fica:
        for model in COMPARTILHAVEIS.values():
            db.execute(update(model).where(model.lar_id == escopo.lar_id, model.usuario_id == usuario.id).values(usuario_id=fica))
    db.delete(usuario)  # o resto sai por ON DELETE CASCADE / SET NULL
    db.flush()
    if escopo.lar_id and not fica:
        db.delete(db.get(Lar, escopo.lar_id))
    db.commit()
