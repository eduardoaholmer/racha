"""Worker de lembretes: planeja e despacha em laço. Uso: python -m app.worker

Um laço simples basta nesta escala (dezenas de usuários, um ciclo por minuto). As funções
de cada passo são testáveis isoladamente; trocar por Celery/RQ não mudaria a lógica, só
quem chama. Encerra limpo em SIGTERM (docker stop).
"""
import logging
import signal
import threading
import time
from datetime import UTC, datetime

from app.automacoes.servico import verificar_orcamentos
from app.core.logs import configurar_logs
from app.db.session import SessionLocal
from app.notificacoes.despachante import despachar
from app.notificacoes.servico import enviar_webpush, planejar_todos

INTERVALO_S = 60
log = logging.getLogger("racha.worker")
_rodando = True


def _parar(*_):
    global _rodando
    _rodando = False


def ciclo() -> None:
    agora = datetime.now(UTC)
    with SessionLocal() as db:
        novos = planejar_todos(db, agora) + verificar_orcamentos(db, agora)
        resultado = despachar(db, agora, enviar_webpush)
    log.info("ciclo concluido", extra={"planejados": novos, "despachados": dict(resultado)})


def em_segundo_plano() -> threading.Thread:
    """Para hospedagem com um único processo (WORKER_EMBUTIDO=true). Seguro mesmo com o worker separado
    também rodando: planejar é idempotente (UNIQUE + ON CONFLICT) e despachar usa FOR UPDATE SKIP LOCKED."""

    def laco() -> None:
        log.info("worker embutido iniciado", extra={"intervalo_s": INTERVALO_S})
        while _rodando:
            try:
                ciclo()
            except Exception:
                log.exception("ciclo falhou")
            time.sleep(INTERVALO_S)

    thread = threading.Thread(target=laco, name="racha-worker", daemon=True)
    thread.start()
    return thread


def main() -> None:
    configurar_logs()
    signal.signal(signal.SIGTERM, _parar)
    signal.signal(signal.SIGINT, _parar)
    log.info("worker iniciado", extra={"intervalo_s": INTERVALO_S})
    while _rodando:
        try:
            ciclo()
        except Exception:  # um ciclo com erro não derruba o worker; o próximo tenta de novo
            log.exception("ciclo falhou")
        for _ in range(INTERVALO_S):
            if not _rodando:
                break
            time.sleep(1)
    log.info("worker encerrado")


if __name__ == "__main__":
    main()
