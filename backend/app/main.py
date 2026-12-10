from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.api.routes import (
    assistente,
    auth,
    automacoes,
    cartao,
    categoria,
    conta,
    dashboard,
    importacao,
    lar,
    notificacoes,
    painel,
    recorrencia,
    transacao,
)
from app.core import middleware
from app.core.config import settings
from app.core.logs import configurar_logs

configurar_logs()
# Documentação interativa: em produção, só na demo pública (o portfólio mostra a API de propósito).
_docs = settings.ambiente != "producao" or settings.demo
app = FastAPI(
    title="Racha API", version="1.0.0",
    docs_url="/docs" if _docs else None, redoc_url=None, openapi_url="/openapi.json" if _docs else None,
)
middleware.instalar(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.lista_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(categoria.router)
app.include_router(transacao.router)
app.include_router(dashboard.router)
app.include_router(lar.router)
app.include_router(recorrencia.router)
app.include_router(cartao.router)
app.include_router(cartao.faturas_router)
app.include_router(painel.router)
app.include_router(importacao.router)
app.include_router(notificacoes.router)
app.include_router(notificacoes.calendario_router)
app.include_router(automacoes.router)
app.include_router(assistente.router)
app.include_router(conta.router)


@app.get("/saude", tags=["Operação"])
def saude() -> dict[str, str]:
    """Liveness: o processo responde. Não toca no banco (reiniciar não resolve banco fora)."""
    return {"status": "ok"}


@app.get("/pronto", tags=["Operação"])
def pronto(db: Session = Depends(get_db)):
    """Readiness: banco acessível e migrações em dia. Usado pelo healthcheck do container."""
    try:
        tem_tabela = db.execute(text("SELECT to_regclass('alembic_version') IS NOT NULL")).scalar()
        versao = db.execute(text("SELECT version_num FROM alembic_version")).scalar() if tem_tabela else None
    except SQLAlchemyError:
        return JSONResponse({"status": "indisponivel", "banco": "erro"}, status_code=503)
    return {"status": "ok", "banco": "ok", "migracao": versao, "push": settings.push_ativo}


@app.get("/", include_in_schema=False)
def raiz() -> dict[str, str]:
    return {"status": "ok", "docs": "/docs"}
