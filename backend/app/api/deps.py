from collections.abc import Generator
from datetime import date

from fastapi import Depends, HTTPException, Query, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.security import decodificar_access_token
from app.crud.escopo import Escopo, escopo_de
from app.crud.usuario import get_usuario_by_id
from app.db.session import SessionLocal
from app.models.usuario import Usuario
from app.services.datas import parse_mes

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_usuario(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> Usuario:
    credenciais_invalidas = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Não foi possível validar as credenciais",
        headers={"WWW-Authenticate": "Bearer"},
    )

    usuario_id = decodificar_access_token(token)
    if usuario_id is None:
        raise credenciais_invalidas

    usuario = get_usuario_by_id(db, usuario_id)
    if usuario is None:
        raise credenciais_invalidas

    return usuario


def get_escopo(usuario: Usuario = Depends(get_current_usuario), db: Session = Depends(get_db)) -> Escopo:
    return escopo_de(db, usuario.id)


def _parse_ou_422(mes: str) -> date:
    try:
        return parse_mes(mes)
    except ValueError as erro:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(erro)) from erro


def competencia_opcional(mes: str | None = Query(None, description="AAAA-MM")) -> date | None:
    return None if mes is None else _parse_ou_422(mes)


def competencia_obrigatoria(mes: str = Query(..., description="AAAA-MM")) -> date:
    return _parse_ou_422(mes)
