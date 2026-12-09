import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.crud.escopo import lar_id_de
from app.models.convite import Convite
from app.models.lar import COR_PRIMEIRO_MEMBRO, COR_SEGUNDO_MEMBRO, MAX_MEMBROS, Lar, LarMembro

ALFABETO_CODIGO = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # sem 0/O e 1/I, fáceis de confundir ao ditar
TAMANHO_CODIGO = 8
VALIDADE_CONVITE = timedelta(days=7)


def get_lar_do_usuario(db: Session, usuario_id: int) -> Lar | None:
    lar_id = lar_id_de(db, usuario_id)
    return db.get(Lar, lar_id) if lar_id else None


def obter_ou_criar_lar(db: Session, usuario_id: int) -> Lar:
    lar = get_lar_do_usuario(db, usuario_id)
    if lar is not None:
        return lar
    lar = Lar(nome="Nossa casa")
    db.add(lar)
    db.flush()
    db.add(LarMembro(lar_id=lar.id, usuario_id=usuario_id, cor=COR_PRIMEIRO_MEMBRO))
    db.flush()
    return lar


def _gerar_codigo() -> str:
    return "".join(secrets.choice(ALFABETO_CODIGO) for _ in range(TAMANHO_CODIGO))


def criar_convite(db: Session, lar: Lar, usuario_id: int) -> Convite:
    convite = Convite(
        lar_id=lar.id,
        codigo=_gerar_codigo(),
        criado_por=usuario_id,
        expira_em=datetime.now(timezone.utc) + VALIDADE_CONVITE,
    )
    db.add(convite)
    db.commit()
    db.refresh(convite)
    return convite


def get_convite(db: Session, codigo: str) -> Convite | None:
    return db.query(Convite).filter(Convite.codigo == codigo.strip().upper()).first()


def motivo_invalido(db: Session, convite: Convite, usuario_id: int) -> str | None:
    if convite.usado_em is not None:
        return "Este convite já foi usado"
    if convite.expira_em <= datetime.now(timezone.utc):
        return "Este convite expirou. Peça um novo"
    if lar_id_de(db, usuario_id) is not None:
        return "Você já faz parte de uma casa"
    if len(convite.lar.membros) >= MAX_MEMBROS:
        return "Essa casa já está completa"
    return None


def aceitar_convite(db: Session, convite: Convite, usuario_id: int) -> Lar:
    lar = convite.lar
    cor = COR_SEGUNDO_MEMBRO if lar.membros else COR_PRIMEIRO_MEMBRO
    db.add(LarMembro(lar_id=lar.id, usuario_id=usuario_id, cor=cor))
    convite.usado_em = datetime.now(timezone.utc)
    convite.usado_por = usuario_id
    db.commit()
    db.refresh(lar)
    return lar
