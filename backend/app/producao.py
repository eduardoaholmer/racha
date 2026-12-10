"""Entrada de produção: um processo, uma origem. API em /api e o PWA compilado em /.

Mesma origem elimina CORS e deixa o service worker controlar as chamadas da API sem exceções.
Em desenvolvimento continua `app.main:app` (API na raiz, Vite servindo o front com hot reload).
"""
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.gzip import GZipMiddleware
from starlette.staticfiles import StaticFiles

from app.core.config import settings
from app.main import app as api
from app.worker import em_segundo_plano

ESTATICOS = Path(os.environ.get("ESTATICOS_DIR", "/app/static"))
SEM_CACHE = {"sw.js", "index.html", "manifest.webmanifest", "registerSW.js"}

# O token de sessão fica no localStorage (o service worker e a fila offline precisam dele), então a defesa
# principal contra XSS é não deixar script de fora rodar: só scripts da própria origem, sem inline nem eval.
# style-src-attr 'unsafe-inline' cobre os style={{...}} do React; não executa código.
CSP = "; ".join([
    "default-src 'self'", "script-src 'self'", "style-src 'self'", "style-src-attr 'unsafe-inline'",
    "img-src 'self' data: blob:", "font-src 'self'", "connect-src 'self'", "worker-src 'self'",
    "manifest-src 'self'", "frame-ancestors 'none'", "base-uri 'self'", "form-action 'self'", "object-src 'none'",
])


class Spa(StaticFiles):
    """Arquivo existente → ele; rota do React (/transacoes, /pergunte…) → index.html."""

    async def get_response(self, path, scope):
        try:
            resposta = await super().get_response(path, scope)
        except StarletteHTTPException as e:
            if e.status_code != 404:
                raise
            path, resposta = "index.html", await super().get_response("index.html", scope)
        nome = Path(path).name
        resposta.headers["Content-Security-Policy"] = CSP
        if nome in SEM_CACHE or path in ("", "."):
            resposta.headers["Cache-Control"] = "no-cache"  # nova versão do SW/HTML chega no próximo acesso
        elif path.startswith("assets/"):
            resposta.headers["Cache-Control"] = "public, max-age=31536000, immutable"  # nomes com hash
        return resposta


@asynccontextmanager
async def ciclo_de_vida(_app: FastAPI):
    if settings.worker_embutido:
        em_segundo_plano()
    yield


app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=ciclo_de_vida)
# Sem proxy na frente comprimindo, o bundle ia cru (~3x maior). Respostas da API não refletem entrada
# do usuário junto com segredos, então o risco de BREACH não se aplica aqui.
app.add_middleware(GZipMiddleware, minimum_size=1024)
app.mount("/api", api)
app.mount("/", Spa(directory=ESTATICOS, html=True, check_dir=False), name="spa")
