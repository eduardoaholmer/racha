from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import (
    assistente,
    auth,
    automacoes,
    cartao,
    categoria,
    dashboard,
    importacao,
    lar,
    notificacoes,
    painel,
    recorrencia,
    transacao,
)
from app.core.config import settings

app = FastAPI(title="Sistema de Controle Financeiro API")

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


@app.get("/")
def health_check() -> dict[str, str]:
    return {"status": "ok"}
