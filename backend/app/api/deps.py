from collections.abc import Generator
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Query
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.security import decodificar_access_token
from app.db.session import SessionLocal
from app.models.usuario import Usuario
from app.repositories.usuario import get_usuario_by_id
from app.services.erros import CredenciaisInvalidas, ValidacaoInvalida

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")


def get_db() -> Generator[Session, None, None]:
    with SessionLocal() as db:
        yield db


Sessao = Annotated[Session, Depends(get_db)]


def get_current_usuario(token: Annotated[str, Depends(oauth2_scheme)], db: Sessao) -> Usuario:
    usuario_id = decodificar_access_token(token)
    if usuario_id is not None:
        usuario = get_usuario_by_id(db, usuario_id)
        if usuario is not None:
            return usuario
    raise CredenciaisInvalidas("Não foi possível validar as credenciais")


UsuarioAtual = Annotated[Usuario, Depends(get_current_usuario)]


@dataclass(frozen=True)
class Periodo:
    ano: int | None
    mes: int | None


def obter_periodo(
    ano: Annotated[int | None, Query(ge=1, le=9999)] = None,
    mes: Annotated[int | None, Query(ge=1, le=12)] = None,
) -> Periodo:
    if (ano is None) != (mes is None):
        raise ValidacaoInvalida("Informe o ano e o mês juntos.")
    return Periodo(ano, mes)


PeriodoFiltro = Annotated[Periodo, Depends(obter_periodo)]
