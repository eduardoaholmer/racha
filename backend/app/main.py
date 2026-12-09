from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.api.errors import registrar_handlers
from app.api.routes import auth, categoria, dashboard, transacao
from app.core.config import settings
from app.models.usuario import Usuario

app = FastAPI(title="Sistema de Controle Financeiro API")
registrar_handlers(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origens_permitidas,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(auth.router)
app.include_router(categoria.router)
app.include_router(transacao.router)
app.include_router(dashboard.router)


@app.get("/")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/ready")
def readiness(db: Annotated[Session, Depends(get_db)]) -> dict[str, str]:
    try:
        db.execute(select(Usuario.id).limit(1))
    except SQLAlchemyError:
        raise HTTPException(503, "Banco de dados indisponível.") from None
    return {"status": "ready"}
