"""Middlewares transversais: ID de requisição, log estruturado, erros centralizados, cabeçalhos e limite de taxa."""
import logging
import time
import uuid
from collections import defaultdict, deque

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

log = logging.getLogger("racha.http")

# Rotas caras ou alvo de abuso: (prefixo, método) → (requisições, janela em segundos) por IP.
LIMITES: dict[tuple[str, str], tuple[int, int]] = {
    ("/auth/login", "POST"): (10, 60),
    ("/auth/register", "POST"): (5, 60),
    ("/lar/convites", "POST"): (10, 60),
    ("/importacoes", "POST"): (20, 60),
    ("/assistente", "POST"): (60, 60),
    ("/calendario/", "GET"): (60, 60),
}


class LimiteDeTaxa:
    """Janela deslizante em memória, por IP e rota.

    Suficiente para uma instância. Com várias réplicas, o estado precisa ir para um armazenamento
    compartilhado (Redis, com INCR + EXPIRE); a interface `permitir` continuaria a mesma.
    """

    def __init__(self):
        self.eventos: dict[tuple[str, str], deque] = defaultdict(deque)

    def permitir(self, chave: tuple[str, str], limite: int, janela: int, agora: float) -> tuple[bool, int]:
        fila = self.eventos[chave]
        while fila and fila[0] <= agora - janela:
            fila.popleft()
        if len(fila) >= limite:
            return False, int(fila[0] + janela - agora) + 1
        fila.append(agora)
        return True, 0

    def limpar(self) -> None:
        self.eventos.clear()


limitador = LimiteDeTaxa()


def _ip(request: Request) -> str:
    # Atrás de proxy confiável (uvicorn --proxy-headers --forwarded-allow-ips), client.host já é o IP real.
    return request.client.host if request.client else "desconhecido"


class Transversal(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        requisicao_id = request.headers.get("X-Request-ID", "")[:64] or uuid.uuid4().hex[:16]
        caminho, metodo = request.url.path, request.method
        for (prefixo, m), (limite, janela) in LIMITES.items():
            if metodo == m and caminho.startswith(prefixo):
                ok, espera = limitador.permitir((_ip(request), prefixo), limite, janela, time.monotonic())
                if not ok:
                    return JSONResponse(
                        {"detail": "Muitas tentativas. Aguarde um pouco e tente de novo."},
                        status_code=429, headers={"Retry-After": str(espera), "X-Request-ID": requisicao_id},
                    )
                break
        inicio = time.perf_counter()
        try:
            resposta = await call_next(request)
        except Exception:
            # Erro inesperado: o cliente recebe só o ID; o log tem a pilha, nunca o corpo da requisição.
            log.exception("erro nao tratado", extra={"requisicao_id": requisicao_id, "metodo": metodo, "rota": _rota(request)})
            return JSONResponse(
                {"detail": "Erro interno. Se persistir, informe o código.", "codigo": requisicao_id},
                status_code=500, headers={"X-Request-ID": requisicao_id},
            )
        duracao = round((time.perf_counter() - inicio) * 1000)
        resposta.headers["X-Request-ID"] = requisicao_id
        for nome, valor in CABECALHOS_SEGURANCA.items():
            resposta.headers.setdefault(nome, valor)
        if caminho not in ("/saude", "/pronto"):
            log.info("requisicao", extra={"requisicao_id": requisicao_id, "metodo": metodo, "rota": _rota(request),
                                          "codigo": resposta.status_code, "duracao_ms": duracao})
        return resposta


def _rota(request: Request) -> str:
    """O molde da rota (/transacoes/{transacao_id}), não a URL real: sem ids nem query string no log."""
    rota = request.scope.get("route")
    return getattr(rota, "path", request.url.path.split("?")[0])


CABECALHOS_SEGURANCA = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=()",
    "Cross-Origin-Opener-Policy": "same-origin",
}


def instalar(app: FastAPI) -> None:
    app.add_middleware(Transversal)
