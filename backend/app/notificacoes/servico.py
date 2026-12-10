"""Liga planejador e despachante ao banco e ao Web Push."""
from datetime import date, datetime

from pywebpush import WebPushException, webpush
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.tipos import obrigatorio
from app.crud.escopo import escopo_de
from app.crud.fatura import fatura_do_mes
from app.crud.painel import divisao_do_mes, itens_a_pagar
from app.models.cartao import Cartao
from app.models.notificacao import InscricaoPush, Lembrete, PreferenciaNotificacao
from app.models.usuario import Usuario
from app.notificacoes.despachante import ErroEnvio
from app.notificacoes.planejador import (
    AcertoParaAvisar,
    ContaParaAvisar,
    FaturaParaAvisar,
    LembretePlanejado,
    Preferencias,
    planejar,
)
from app.services.datas import competencia_de, fechamento_da_fatura, somar_meses
from app.services.recorrencias import gerar_meses


def preferencias_de(db: Session, usuario_id: int) -> PreferenciaNotificacao:
    pref = db.get(PreferenciaNotificacao, usuario_id)
    if pref is None:
        pref = PreferenciaNotificacao(usuario_id=usuario_id, contas=True, dias_antes=3, faturas=True, acerto=True, hora=9)
        db.add(pref)
        db.flush()
    return pref


def estado_para_avisar(db: Session, usuario_id: int, hoje: date):
    """Contas que eu pago e faturas dos meus cartões (mês atual e seguinte) + acerto do mês passado."""
    escopo = escopo_de(db, usuario_id)
    atual = competencia_de(hoje)
    meses = [atual, somar_meses(atual, 1)]
    gerar_meses(db, escopo, meses)
    contas = [
        ContaParaAvisar(i.id, i.descricao, i.valor, i.vencimento)
        for comp in meses for i in itens_a_pagar(db, escopo, comp, hoje)
        if i.tipo == "transacao" and i.status != "pago"
    ]
    faturas = []
    for cartao in db.query(Cartao).filter(Cartao.usuario_id == usuario_id):
        for comp in meses:
            f = fatura_do_mes(db, cartao, comp, hoje)
            if f.status != "paga" and f.valor > 0:
                faturas.append(FaturaParaAvisar(cartao.id, cartao.nome, comp, f.valor, fechamento_da_fatura(comp, cartao.dia_fechamento), f.vencimento))
    acertos = []
    if escopo.lar_id and escopo.parceiro_id:
        anterior = somar_meses(atual, -1)
        resultado, _, _ = divisao_do_mes(db, escopo, anterior)
        if resultado.pendente:
            de, _para, valor = resultado.pendente
            outro = obrigatorio(db.get(Usuario, escopo.parceiro_id), "parceiro").nome.split()[0]
            acertos.append(AcertoParaAvisar(escopo.lar_id, anterior, valor, de == usuario_id, outro))
    return contas, faturas, acertos


def gravar_planejados(db: Session, usuario_id: int, planejados: list[LembretePlanejado]) -> int:
    if not planejados:
        return 0
    linhas = [{
        "usuario_id": usuario_id, "chave": p.chave, "titulo": p.titulo[:120], "corpo": p.corpo[:255], "url": p.url,
        "agendado_para": p.agendado_para, "ref_tipo": p.ref_tipo, "ref_id": p.ref_id, "ref_data": p.ref_data,
    } for p in planejados]
    resultado = db.execute(insert(Lembrete).values(linhas).on_conflict_do_nothing(constraint="uq_lembrete_usuario_chave"))
    return resultado.rowcount or 0


def planejar_usuario(db: Session, usuario_id: int, agora: datetime) -> int:
    pref = preferencias_de(db, usuario_id)
    prefs = Preferencias(pref.contas, pref.dias_antes, pref.faturas, pref.acerto, pref.hora)
    contas, faturas, acertos = estado_para_avisar(db, usuario_id, agora.date())
    novos = gravar_planejados(db, usuario_id, planejar(contas, faturas, acertos, prefs, agora))
    db.commit()
    return novos


def planejar_todos(db: Session, agora: datetime) -> int:
    """Só planeja para quem tem ao menos um aparelho inscrito: sem destino, não há o que avisar."""
    usuarios = [u for (u,) in db.query(InscricaoPush.usuario_id).filter(InscricaoPush.ativa.is_(True)).distinct()]
    return sum(planejar_usuario(db, u, agora) for u in usuarios)


def enviar_webpush(inscricao: InscricaoPush, corpo: str) -> None:
    if not settings.push_ativo:
        raise ErroEnvio(None, "push desligado: VAPID não configurado")
    try:
        webpush(
            subscription_info={"endpoint": inscricao.endpoint, "keys": {"p256dh": inscricao.p256dh, "auth": inscricao.auth}},
            data=corpo,
            vapid_private_key=settings.vapid_private_key,
            vapid_claims={"sub": settings.vapid_subject},
            ttl=24 * 60 * 60,
            timeout=10,
        )
    except WebPushException as e:
        status = e.response.status_code if e.response is not None else None
        raise ErroEnvio(status, "serviço de push recusou") from e
