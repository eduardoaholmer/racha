"""Envio dos lembretes vencidos: trava de linha, revalidação, retentativa com backoff."""
import json
import logging
from collections import Counter
from collections.abc import Callable
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.models.cartao import FaturaPaga
from app.models.notificacao import InscricaoPush, Lembrete
from app.models.transacao import Transacao

log = logging.getLogger("racha.notificacoes")

BACKOFF = (timedelta(minutes=1), timedelta(minutes=5), timedelta(minutes=30))
MAX_TENTATIVAS = 4
INSCRICAO_MORTA = (404, 410)  # o serviço de push diz que o aparelho cancelou a inscrição


class ErroEnvio(Exception):
    def __init__(self, status: int | None, mensagem: str):
        super().__init__(mensagem)
        self.status = status


Enviar = Callable[[InscricaoPush, str], None]  # (inscrição, payload JSON) → lança ErroEnvio se falhar


def ainda_valido(db: Session, lembrete: Lembrete) -> bool:
    """O motivo do aviso ainda existe? Conta paga ou fatura quitada depois do planejamento cancelam o envio."""
    if lembrete.ref_tipo == "conta":
        t = db.get(Transacao, lembrete.ref_id)
        return t is not None and t.pago_em is None and not t.pulada
    if lembrete.ref_tipo == "fatura":
        paga = db.query(FaturaPaga).filter_by(cartao_id=lembrete.ref_id, competencia=lembrete.ref_data).first()
        return paga is None
    return True


def payload(lembrete: Lembrete) -> str:
    return json.dumps({"titulo": lembrete.titulo, "corpo": lembrete.corpo, "url": lembrete.url, "tag": lembrete.chave})


def despachar(db: Session, agora: datetime, enviar: Enviar, limite: int = 100, ids: list[int] | None = None) -> Counter:
    """Processa até `limite` lembretes vencidos. `SKIP LOCKED` deixa dois workers rodarem sem enviar em dobro."""
    consulta = db.query(Lembrete).filter(
        Lembrete.status == "pendente",
        Lembrete.agendado_para <= agora,
        (Lembrete.proxima_tentativa.is_(None)) | (Lembrete.proxima_tentativa <= agora),
    )
    if ids is not None:
        consulta = consulta.filter(Lembrete.id.in_(ids))
    lote = consulta.order_by(Lembrete.agendado_para).limit(limite).with_for_update(skip_locked=True).all()
    resultado: Counter = Counter()
    for lembrete in lote:
        resultado[_processar(db, lembrete, agora, enviar)] += 1
    db.commit()
    if lote:
        log.info("lembretes despachados", extra={"resultado": dict(resultado)})
    return resultado


def _processar(db: Session, lembrete: Lembrete, agora: datetime, enviar: Enviar) -> str:
    if not ainda_valido(db, lembrete):
        lembrete.status = "cancelado"
        return "cancelado"
    inscricoes = db.query(InscricaoPush).filter_by(usuario_id=lembrete.usuario_id, ativa=True).all()
    if not inscricoes:
        lembrete.status = "sem_destino"
        return "sem_destino"
    corpo = payload(lembrete)
    algum_sucesso = falha_transitoria = False
    for inscricao in inscricoes:
        try:
            enviar(inscricao, corpo)
            inscricao.ultimo_sucesso, inscricao.falhas_seguidas = agora, 0
            algum_sucesso = True
        except ErroEnvio as erro:
            if erro.status in INSCRICAO_MORTA:
                inscricao.ativa = False
            else:
                inscricao.falhas_seguidas += 1
                falha_transitoria = True
                lembrete.ultimo_erro = f"{erro.status or 'rede'}: {str(erro)[:200]}"
    if algum_sucesso:
        lembrete.status, lembrete.enviado_em = "enviado", agora
        return "enviado"
    if not falha_transitoria:  # todos os aparelhos cancelaram a inscrição
        lembrete.status = "sem_destino"
        return "sem_destino"
    lembrete.tentativas += 1
    if lembrete.tentativas >= MAX_TENTATIVAS:
        lembrete.status = "falhou"
        return "falhou"
    lembrete.proxima_tentativa = agora + BACKOFF[min(lembrete.tentativas, len(BACKOFF)) - 1]
    return "reagendado"
