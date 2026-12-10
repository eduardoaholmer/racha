from dataclasses import asdict

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_usuario, get_db, get_escopo
from app.assistente.assistente import SUGESTOES_INICIAIS, responder
from app.crud.escopo import Escopo
from app.models.usuario import Usuario

router = APIRouter(prefix="/assistente", tags=["Assistente"])


class Pergunta(BaseModel):
    pergunta: str = Field(min_length=1, max_length=300)
    contexto: dict | None = None  # devolvido pela resposta anterior; o servidor não guarda conversa
    intencao: str | None = Field(None, max_length=40)  # escolha num pedido de esclarecimento


@router.get("/sugestoes")
def sugestoes():
    return {"sugestoes": SUGESTOES_INICIAIS}


@router.post("")
def perguntar(dados: Pergunta, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo), usuario: Usuario = Depends(get_current_usuario)):
    return asdict(responder(db, usuario, escopo, dados.pergunta, dados.contexto, dados.intencao))
