import hashlib
import re
import secrets
import uuid
from datetime import UTC, date, datetime

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response, status
from pydantic import BaseModel, Field, HttpUrl
from sqlalchemy.orm import Session

from app.api.deps import get_current_usuario, get_db
from app.core.config import settings
from app.crud.escopo import Escopo, escopo_de
from app.crud.fatura import fatura_do_mes
from app.crud.painel import itens_a_pagar
from app.models.cartao import Cartao
from app.models.notificacao import InscricaoPush, Lembrete
from app.models.usuario import Usuario
from app.notificacoes import ical
from app.notificacoes.despachante import despachar
from app.notificacoes.servico import enviar_webpush, preferencias_de
from app.services.datas import competencia_de, somar_meses
from app.services.recorrencias import gerar_meses

router = APIRouter(prefix="/notificacoes", tags=["Notificações"])
calendario_router = APIRouter(prefix="/calendario", tags=["Calendário"])

MESES_NO_CALENDARIO = 3


# ---------- schemas ----------

class Chaves(BaseModel):
    p256dh: str = Field(min_length=20, max_length=200)
    auth: str = Field(min_length=8, max_length=100)


class Inscricao(BaseModel):
    endpoint: HttpUrl
    keys: Chaves


class Cancelamento(BaseModel):
    endpoint: HttpUrl


class Preferencias(BaseModel):
    contas: bool
    dias_antes: int = Field(ge=0, le=7)
    faturas: bool
    acerto: bool
    hora: int = Field(ge=0, le=23)

    model_config = {"from_attributes": True}


class Configuracao(BaseModel):
    push_ativo: bool
    chave_publica: str | None
    aparelhos: int


class LembreteResponse(BaseModel):
    titulo: str
    corpo: str
    status: str
    agendado_para: datetime
    enviado_em: datetime | None
    tentativas: int

    model_config = {"from_attributes": True}


class LinkCalendario(BaseModel):
    url: str
    webcal: str


# ---------- push ----------

def _apelido(user_agent: str | None) -> str:
    ua = user_agent or ""
    so = next((n for chave, n in (("Android", "Android"), ("iPhone", "iPhone"), ("iPad", "iPad"), ("Windows", "Windows"), ("Mac OS", "Mac"), ("Linux", "Linux")) if chave in ua), "")
    nav = next((n for chave, n in (("Edg/", "Edge"), ("Firefox/", "Firefox"), ("Chrome/", "Chrome"), ("Safari/", "Safari")) if chave in ua), "Navegador")
    return f"{nav} · {so}".strip(" ·")[:60]


@router.get("/config", response_model=Configuracao)
def config(db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_usuario)):
    aparelhos = db.query(InscricaoPush).filter_by(usuario_id=usuario.id, ativa=True).count()
    return Configuracao(push_ativo=settings.push_ativo, chave_publica=settings.vapid_public_key, aparelhos=aparelhos)


@router.post("/inscricoes", status_code=status.HTTP_201_CREATED)
def inscrever(
    dados: Inscricao,
    user_agent: str | None = Header(None),
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_usuario),
):
    if not settings.push_ativo:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Notificações não configuradas neste servidor")
    endpoint = str(dados.endpoint)
    inscricao = db.query(InscricaoPush).filter_by(endpoint=endpoint).first()
    if inscricao is None:
        inscricao = InscricaoPush(endpoint=endpoint)
        db.add(inscricao)
    # Upsert pelo endpoint: o mesmo navegador com outra conta logada passa a ser dela.
    inscricao.usuario_id = usuario.id
    inscricao.p256dh, inscricao.auth = dados.keys.p256dh, dados.keys.auth
    inscricao.aparelho, inscricao.ativa, inscricao.falhas_seguidas = _apelido(user_agent), True, 0
    preferencias_de(db, usuario.id)
    db.commit()
    return {"aparelho": inscricao.aparelho}


@router.delete("/inscricoes", status_code=status.HTTP_204_NO_CONTENT)
def cancelar(dados: Cancelamento, db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_usuario)):
    db.query(InscricaoPush).filter_by(endpoint=str(dados.endpoint), usuario_id=usuario.id).delete()
    db.commit()


@router.get("/preferencias", response_model=Preferencias)
def ler_preferencias(db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_usuario)):
    pref = preferencias_de(db, usuario.id)
    db.commit()
    return pref


@router.put("/preferencias", response_model=Preferencias)
def salvar_preferencias(dados: Preferencias, db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_usuario)):
    pref = preferencias_de(db, usuario.id)
    for campo, valor in dados.model_dump().items():
        setattr(pref, campo, valor)
    # Lembretes ainda não enviados foram planejados com as preferências antigas: replaneja.
    db.query(Lembrete).filter(Lembrete.usuario_id == usuario.id, Lembrete.status == "pendente", Lembrete.ref_tipo != "teste").delete()
    db.commit()
    return pref


@router.post("/teste")
def testar(db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_usuario)):
    agora = datetime.now(UTC)
    lembrete = Lembrete(
        usuario_id=usuario.id, chave=f"teste:{uuid.uuid4()}", titulo="Racha: notificações ativas",
        corpo="É assim que você vai saber das contas vencendo.", url="/", ref_tipo="teste", agendado_para=agora,
    )
    db.add(lembrete)
    db.commit()
    resultado = despachar(db, agora, enviar_webpush, ids=[lembrete.id])
    return {"resultado": dict(resultado)}


@router.get("/historico", response_model=list[LembreteResponse])
def historico(db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_usuario)):
    return (
        db.query(Lembrete).filter(Lembrete.usuario_id == usuario.id, Lembrete.status != "pendente")
        .order_by(Lembrete.agendado_para.desc()).limit(20).all()
    )


# ---------- calendário ----------

def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


@calendario_router.post("/link", response_model=LinkCalendario, status_code=status.HTTP_201_CREATED)
def gerar_link(request: Request, db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_usuario)):
    """Gera (ou troca) o link privado. O token só aparece agora; o banco guarda o SHA-256."""
    token = secrets.token_urlsafe(32)
    usuario.calendario_token_hash = _hash(token)
    db.commit()
    url = str(request.url_for("feed", token=token))
    return LinkCalendario(url=url, webcal=re.sub(r"^https?://", "webcal://", url))


@calendario_router.delete("/link", status_code=status.HTTP_204_NO_CONTENT)
def revogar_link(db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_usuario)):
    usuario.calendario_token_hash = None
    db.commit()


@calendario_router.get("/link")
def estado_link(usuario: Usuario = Depends(get_current_usuario)):
    return {"ativo": usuario.calendario_token_hash is not None}


def eventos_do_usuario(db: Session, escopo: Escopo, hoje: date) -> list[ical.Evento]:
    meses = [somar_meses(competencia_de(hoje), i) for i in range(MESES_NO_CALENDARIO)]
    gerar_meses(db, escopo, meses)
    eventos = []
    for comp in meses:
        for item in itens_a_pagar(db, escopo, comp, hoje):
            if item.tipo == "transacao":
                eventos.append(ical.Evento(
                    uid=f"conta-{item.id}", dia=item.vencimento,
                    titulo=f"Vence: {item.descricao} ({ical_valor(item.valor)})",
                    descricao="Conta a pagar no Racha" + (" · da casa" if item.da_casa else ""),
                    url=f"{settings.url_publica.rstrip('/')}/contas-do-mes?mes={comp:%Y-%m}",
                ))
        for cartao in db.query(Cartao).filter(Cartao.usuario_id == escopo.usuario_id):
            f = fatura_do_mes(db, cartao, comp, hoje)
            if f.valor > 0:
                eventos.append(ical.Evento(
                    uid=f"fatura-{cartao.id}-{comp:%Y%m}", dia=f.vencimento,
                    titulo=f"Fatura {cartao.nome} ({ical_valor(f.valor)})",
                    descricao=f"Fecha em {f.fechamento:%d/%m}", url=f"{settings.url_publica.rstrip('/')}/cartoes?mes={comp:%Y-%m}",
                ))
    return eventos


def ical_valor(valor) -> str:
    inteiro, dec = f"{abs(valor):,.2f}".split(".")
    return f"R$ {inteiro.replace(',', '.')},{dec}"


@calendario_router.get("/{token}.ics")
def feed(token: str, db: Session = Depends(get_db)):
    """Público por desenho (a agenda não faz login): o token é a credencial. 404 igual para inexistente e revogado."""
    usuario = db.query(Usuario).filter(Usuario.calendario_token_hash == _hash(token)).first() if len(token) <= 64 else None
    if usuario is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Calendário não encontrado")
    conteudo = ical.gerar("Racha — contas", eventos_do_usuario(db, escopo_de(db, usuario.id), date.today()))
    return Response(
        content=conteudo, media_type="text/calendar; charset=utf-8",
        headers={"Cache-Control": "private, max-age=900", "X-Robots-Tag": "noindex", "Content-Disposition": 'inline; filename="racha.ics"'},
    )

